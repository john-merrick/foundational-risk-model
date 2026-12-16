"""Walk-forward, point-in-time backtest (SPEC §7).

Origin year Y uses cutoff = 30 April of Y+1, by which June- and December-year-end companies have lodged their
fiscal-year-Y reports. At each cutoff every scorer sees only frames with `available_date` ≤ cutoff; each company's
origin frame is its latest such frame (dropped if older than fiscal year Y−1). Labels come from `arf.labels.onsets`
on the final frames; scoring frames come from `frames_at(cutoff)` (facts as known at the cutoff, so values later
back-filled from comparatives or restated cannot leak in).

Model scoring is injected (`model_fn`) so this module does not depend on how the model is trained:
`model_fn(cutoff, history_frames, origin_frames) -> (scores, samples)` where `scores` is indexed by company with
`p_breach_1y`, `p_breach_2y`, `dtd`, and `samples` is a long DataFrame (`company, path, step, <features>`) of
generated frames for the generative metrics (may be None).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Callable

import numpy as np
import pandas as pd

from . import benchmarks, engine, labels, metrics

ORIGINS = tuple(range(2012, 2024))
GEN_FEATURES = ("rev_growth", "ebitda_margin", "nd_ebitda")


def cutoff_for(year: int) -> pd.Timestamp:
    return pd.Timestamp(date(year + 1, 4, 30))


def origin_frames(frames: pd.DataFrame, cutoff: pd.Timestamp, year: int) -> pd.DataFrame:
    avail = frames[pd.to_datetime(frames["available_date"]) <= cutoff]
    latest = avail.sort_values(["company", "fiscal_year"]).groupby("company").tail(1)
    return latest[latest["fiscal_year"] >= year - 1].reset_index(drop=True)


@dataclass
class BacktestResult:
    scores: pd.DataFrame  # one row per (origin_year, company): scores + labels
    generative: pd.DataFrame  # one row per (origin_year, company, feature, step): CRPS, interval hits, PIT


def run(frames: pd.DataFrame, events: pd.DataFrame, cases: pd.DataFrame | None = None,
        model_fn: Callable | None = None, origins: tuple[int, ...] = ORIGINS, log=print,
        frames_at: Callable[[pd.Timestamp], pd.DataFrame] | None = None) -> BacktestResult:
    """`frames`: final frames (all facts, for labels and realised values). `frames_at(cutoff)`: frames as known at
    the cutoff (default: `frames` filtered by available_date)."""
    lab = labels.onsets(frames, events, cases)
    lab_key = lab.set_index(["company", "fiscal_year"])
    realised = frames.set_index(["company", "fiscal_year"])
    rows, gen_rows = [], []
    for year in origins:
        cutoff = cutoff_for(year)
        known = frames_at(cutoff) if frames_at else frames
        hist = known[pd.to_datetime(known["available_date"]) <= cutoff]
        orig = origin_frames(hist, cutoff, year)
        if orig.empty:
            continue
        prev = hist.set_index(["company", "fiscal_year"]).reindex(
            list(zip(orig["company"], orig["fiscal_year"] - 1))).reset_index(drop=True)
        out = orig[["company", "group", "fiscal_year"]].copy()
        out["origin_year"] = year
        out["cutoff"] = cutoff
        out["breach_at_origin"] = engine.breach(orig, prev).to_numpy()
        out["leverage_rank"] = benchmarks.leverage_rank(orig).to_numpy()
        out["altman_z2"] = benchmarks.altman_z2(orig).to_numpy() if "wc_assets" in orig else np.nan
        sl = benchmarks.structural_lite(hist, orig)
        out["structural_lite_2y"] = out["company"].map(sl.get("p_breach_2y", pd.Series(dtype=float)))
        # Scorecard: train on earlier origins whose 2-year outcome had been reported by the cutoff, with the
        # features as known at this cutoff.
        train = lab[(lab["fiscal_year"] <= year - 2) & lab["at_risk"] & lab["complete_2y"]]
        train = train[["company", "fiscal_year", "onset_2y"]].merge(hist, on=["company", "fiscal_year"])
        out["scorecard_2y"] = benchmarks.scorecard(train, train["onset_2y"], orig).to_numpy()
        if model_fn is not None:
            scores, samples = model_fn(cutoff, hist, orig)
            for c in ("p_breach_1y", "p_breach_2y", "dtd"):
                out[f"model_{c}"] = out["company"].map(scores[c]) if c in scores else np.nan
            if samples is not None:
                gen_rows.append(_generative(samples, orig, realised, year))
        key = list(zip(out["company"], out["fiscal_year"]))
        for col in ("onset_1y", "onset_2y", "severe_2y", "complete_1y", "complete_2y", "label_source_2y",
                    "available_date", "period_end"):
            out[col] = lab_key[col].reindex(key).to_numpy()
        # At risk = not in breach on the origin frame as known at the cutoff; labels must exist for the origin.
        out["at_risk"] = ~out["breach_at_origin"] & pd.notna(lab_key["at_risk"].reindex(key).to_numpy())
        rows.append(out)
        log(f"origin {year}: {len(out)} companies, at risk {int(out['at_risk'].sum())}, "
            f"2y onsets {int((out['onset_2y'] & out['at_risk']).sum())}")
    gen = pd.concat(gen_rows, ignore_index=True) if gen_rows else pd.DataFrame()
    return BacktestResult(pd.concat(rows, ignore_index=True), gen)


def _generative(samples: pd.DataFrame, orig: pd.DataFrame, realised: pd.DataFrame, year: int) -> pd.DataFrame:
    rows = []
    fy = orig.set_index("company")["fiscal_year"]
    for (co, step), g in samples[samples["step"] >= 1].groupby(["company", "step"]):
        key = (co, fy[co] + step)
        if key not in realised.index:
            continue
        obs = realised.loc[key]
        for feat in GEN_FEATURES:
            if feat not in g or feat not in obs or pd.isna(obs[feat]):
                continue
            s = g[feat].to_numpy(float)
            rows.append(dict(origin_year=year, company=co, step=step, feature=feat, observed=float(obs[feat]),
                             median=float(np.nanmedian(s)), crps=metrics.crps_samples(s, obs[feat]),
                             hit80=metrics.interval_hit(s, obs[feat], 0.8),
                             hit95=metrics.interval_hit(s, obs[feat], 0.95), pit=metrics.pit(s, obs[feat])))
    return pd.DataFrame(rows)


SCORE_COLUMNS = {"model": "model_p_breach_2y", "model_dtd": "model_dtd", "leverage_rank": "leverage_rank",
                 "scorecard": "scorecard_2y", "altman_z2": "altman_z2", "structural_lite": "structural_lite_2y"}
PROBABILISTIC = ("model", "scorecard", "structural_lite")


def summary(scores: pd.DataFrame, horizon: int = 2) -> pd.DataFrame:
    """SPEC §7 primary metrics for every scorer on the at-risk, complete origins."""
    d = scores[scores["at_risk"].astype(bool) & scores[f"complete_{horizon}y"].astype(bool)]
    y = d[f"onset_{horizon}y"].astype(bool).to_numpy()
    base = y.mean()
    rows = []
    for name, col in SCORE_COLUMNS.items():
        if col not in d or d[col].isna().all():
            continue
        s = d[col].to_numpy(float)
        if name == "model_dtd":
            s = -s  # lower distance = riskier
        ok = ~np.isnan(s)
        row = dict(scorer=name, n=int(ok.sum()), onsets=int(y[ok].sum()), auc=metrics.auc(s, y),
                   auc_within_origin=metrics.auc_within(s, y, d["origin_year"].to_numpy()),
                   top_decile_capture=metrics.top_decile_capture(s, y, d["origin_year"].to_numpy()))
        if name in PROBABILISTIC:
            row.update(brier=metrics.brier(s, y), mean_predicted=float(np.nanmean(s)))
        rows.append(row)
    out = pd.DataFrame(rows)
    out.attrs["base_rate"] = float(base)
    out.attrs["base_brier"] = float(base * (1 - base))
    return out
