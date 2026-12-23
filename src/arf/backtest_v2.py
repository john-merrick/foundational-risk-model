"""v2 walk-forward backtest (SPEC_v2 §6, §9).

`uv run python -m arf.backtest_v2 run [--cutoffs 2013-04-30 ...]` fine-tunes the model at each half-year cutoff,
scores every origin and writes one file per cutoff to `output/v2/backtest/` (resumable: finished cutoffs are skipped);
`uv run python -m arf.backtest_v2 summary` evaluates the §6 criteria into `output/v2/backtest/summary.json`.

At each cutoff c (all point in time):
- frames, covenants, events and cases as known at c; origins = each company's latest frame (FY or H1) with
  period_end ≥ c − 15 months; at risk = not in v2 stress on that frame;
- model: fine-tuned at c on FY/H1 annual chains (`arf.train` `finetune_v2`), 500 sampled 2-year paths from the
  origin's chain, stress by `engine_v2.path_breach_probability` → raw p₁, p₂;
- calibration layer on earlier cutoffs' raw scores with outcomes known at c (§9);
- scorecard refit on origins with 2-year outcomes known at c; leverage rank; Altman Z''.
Outcomes for evaluation come from the final v2 labels (`labels_v2.onsets` on all frames).
"""
from __future__ import annotations

import argparse
import json
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import torch
from scipy.optimize import brentq
from sklearn.linear_model import LogisticRegression

from . import benchmarks, metrics
from . import engine_v2 as E
from . import features as F_
from . import labels_v2 as L
from . import pipeline as P
from . import train as T
from .exploratory import bootstrap_auc_diff
from .halfyear import frames_v2_at
from .sample import sample_paths

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "output/v2/backtest"
CUTOFFS = tuple(pd.Timestamp(f"{y}-{md}") for y in range(2013, 2025) for md in ("04-30", "10-31"))
N_PATHS, HORIZON, SEED = 500, 2, 0
MAX_AGE = pd.DateOffset(months=15)
GEN_FEATURES = ("rev_growth", "ebitda_margin", "nd_ebitda")
CAL_MIN_ONSETS, CAL_MIN_CUTOFFS = 30, 3
P_FLOOR = 1.0 / (2 * N_PATHS)


# ---- inputs --------------------------------------------------------------------------------------------------------
@lru_cache(maxsize=1)
def covenants() -> pd.DataFrame:
    return E.load_covenants(ROOT)


@lru_cache(maxsize=1)
def defaults() -> pd.DataFrame:
    return E.load_defaults(ROOT)


@lru_cache(maxsize=1)
def classes() -> pd.Series:
    return pd.read_csv(ROOT / "data/universe/covenant_class.csv", dtype={"ticker": str}).set_index("ticker")[
        "covenant_class"]


def breach_fn(f: pd.DataFrame, prev: pd.DataFrame) -> pd.Series:
    return E.breach(f, covenants(), defaults(), prev)


def labels_at(frames: pd.DataFrame, cutoff=None) -> pd.DataFrame:
    """v2 onsets from `frames` with events and cases known at `cutoff` (all when None)."""
    ev, cases = P.events_table(), P.cases_table()
    if cutoff is not None:
        ev = ev[pd.to_datetime(ev["date"]) <= cutoff]
        cases = None if cases is None else cases[pd.to_datetime(cases["event_date"]) <= cutoff]
    return L.onsets(frames, breach_fn, ev, cases)


@lru_cache(maxsize=1)
def final_frames() -> pd.DataFrame:
    return frames_v2_at(None, ROOT / "data")


@lru_cache(maxsize=1)
def final_labels() -> pd.DataFrame:
    return labels_at(final_frames())


def origins(frames_c: pd.DataFrame, cutoff: pd.Timestamp) -> pd.DataFrame:
    f = frames_c[pd.to_datetime(frames_c["period_end"]) >= cutoff - MAX_AGE]
    return f.sort_values(["company", "seq"]).groupby("company").tail(1).reset_index(drop=True)


# ---- model ---------------------------------------------------------------------------------------------------------
def finetune_v2(cutoff: pd.Timestamp) -> Path:
    out = P.MODELS / f"finetune_v2_{cutoff.date()}"
    if any(out.glob("*.pt")):
        return out
    args = SimpleNamespace(cmd="finetune_v2", cutoff=str(cutoff.date()), out=str(out), epochs=30, batch=32, lr=1e-4,
                           warmup=20, patience=4, max_steps=None, max_companies=None, device=None, seed=SEED,
                           no_amp=False, synthetic=False, **{"from": str(P.pretrain_ckpt(cutoff))})
    T.run(args)
    return out


def score_model(cutoff: pd.Timestamp, frames_c: pd.DataFrame, orig: pd.DataFrame):
    """(probabilities by company, sampled paths with base company ids)."""
    model, tok, _ = T.load_checkpoint(finetune_v2(cutoff))
    chains = set(orig["company"] + "|" + orig["period"])
    h = frames_c.assign(company=frames_c["company"] + "|" + frames_c["period"])
    h = h[h["company"].isin(chains)]
    h = F_.attach_macro(h, F_.load_macro(ROOT / "data"), cutoff, tok.macro_series)
    mp = P.macro_paths(tok.macro_series, cutoff, N_PATHS, HORIZON, SEED)
    paths = sample_paths(model, tok, h, mp, N_PATHS, HORIZON, seed=SEED, half=True)
    del model
    if torch.backends.mps.is_available():
        torch.mps.empty_cache()
    paths["company"] = paths["company"].str.split("|").str[0]
    probs = E.path_breach_probability(paths, HORIZON, classes(), cutoff, covenants(), defaults())
    return probs, paths


def generative(paths: pd.DataFrame, orig: pd.DataFrame, cutoff: pd.Timestamp) -> pd.DataFrame:
    realised = final_frames().set_index(["company", "seq"])
    seq0 = orig.set_index("company")["seq"]
    rows = []
    for (co, step), g in paths[paths["step"] >= 1].groupby(["company", "step"]):
        key = (co, int(seq0[co]) + 2 * int(step))
        if key not in realised.index:
            continue
        obs = realised.loc[key]
        for feat in GEN_FEATURES:
            if pd.isna(obs[feat]):
                continue
            s = g[feat].to_numpy(float)
            rows.append(dict(cutoff=cutoff, company=co, step=int(step), feature=feat, observed=float(obs[feat]),
                             median=float(np.nanmedian(s)), crps=metrics.crps_samples(s, obs[feat]),
                             hit80=metrics.interval_hit(s, obs[feat], 0.8),
                             hit95=metrics.interval_hit(s, obs[feat], 0.95), pit=metrics.pit(s, obs[feat])))
    return pd.DataFrame(rows)


# ---- calibration ---------------------------------------------------------------------------------------------------
def _logit(p):
    p = np.clip(np.asarray(p, float), P_FLOOR, 1 - P_FLOOR)
    return np.log(p / (1 - p))


def calibrate(raw: np.ndarray, at_risk: np.ndarray, history: pd.DataFrame, base_rate: float) -> tuple[np.ndarray, dict]:
    """§9 calibration layer. `history`: earlier cutoffs' at-risk origins with `p_raw`, `onset_2y` known at the
    cutoff. Returns calibrated p₂ and the fit description."""
    x = _logit(raw)
    if (len(history) and history["onset_2y"].sum() >= CAL_MIN_ONSETS
            and history["cutoff"].nunique() >= CAL_MIN_CUTOFFS and history["onset_2y"].nunique() == 2):
        lr = LogisticRegression(C=1e6, max_iter=1000).fit(_logit(history["p_raw"]).reshape(-1, 1),
                                                           history["onset_2y"].astype(int))
        a, b = float(lr.intercept_[0]), float(lr.coef_[0, 0])
        return 1 / (1 + np.exp(-(a + b * x))), dict(mode="logistic", a=a, b=b, n=len(history),
                                                    onsets=int(history["onset_2y"].sum()))
    if np.isfinite(base_rate) and at_risk.any():
        xr = x[at_risk]
        a = brentq(lambda a: np.mean(1 / (1 + np.exp(-(a + xr)))) - base_rate, -20, 20)
        return 1 / (1 + np.exp(-(a + x))), dict(mode="intercept", a=float(a), b=1.0, base_rate=base_rate)
    return np.asarray(raw, float), dict(mode="raw")


# ---- one cutoff ----------------------------------------------------------------------------------------------------
def run_cutoff(cutoff: pd.Timestamp, with_model: bool = True) -> pd.DataFrame:
    frames_c = frames_v2_at(cutoff, ROOT / "data")
    orig = origins(frames_c, cutoff)
    prev = frames_c.set_index(["company", "seq"]).reindex(
        list(zip(orig["company"], orig["seq"] - 2))).reset_index(drop=True)
    out = orig[["company", "group", "covenant_class", "fiscal_year", "period", "seq", "period_end",
                "available_date"]].copy()
    out["cutoff"] = cutoff
    out["breach_at_origin"] = E.breach(orig, covenants(), defaults(), prev).to_numpy()
    out["leverage_rank"] = benchmarks.leverage_rank(orig).to_numpy()
    out["altman_z2"] = benchmarks.altman_z2(orig).to_numpy()
    # point-in-time labels: scorecard training, historical base rate, calibration history
    pit = labels_at(frames_c, cutoff)
    known = pit[pit["at_risk"] & pit["complete_2y"]]
    train = known[["company", "seq", "onset_2y"]].merge(frames_c, on=["company", "seq"])
    out["scorecard_2y"] = benchmarks.scorecard(train, train["onset_2y"], orig).to_numpy()
    out["hist_base_rate"] = float(known["onset_2y"].mean()) if len(known) else np.nan
    if with_model:
        probs, paths = score_model(cutoff, frames_c, orig)
        for c in ("p_breach_1y", "p_breach_2y"):
            out[f"model_raw_{c[-2:]}"] = out["company"].map(probs[c]).to_numpy()
        gen = generative(paths, orig, cutoff)
        gen.to_parquet(OUT / f"gen_{cutoff.date()}.parquet", index=False)
        hist = calibration_history(cutoff, pit)
        cal, info = calibrate(out["model_raw_2y"].to_numpy(float), ~out["breach_at_origin"].to_numpy(),
                              hist, out["hist_base_rate"].iloc[0])
        out["model_p_2y"] = cal
        out["cal_mode"] = info["mode"]
        out["cal_a"], out["cal_b"] = info.get("a", np.nan), info.get("b", np.nan)
    return out


def calibration_history(cutoff: pd.Timestamp, pit: pd.DataFrame) -> pd.DataFrame:
    """Earlier cutoffs' at-risk origins with raw scores and 2-year outcomes as known at `cutoff`."""
    prior = [pd.read_parquet(p) for p in sorted(OUT.glob("cutoff_*.parquet"))]
    prior = [d for d in prior if pd.Timestamp(d["cutoff"].iloc[0]) < cutoff and "model_raw_2y" in d]
    if not prior:
        return pd.DataFrame(columns=["cutoff", "p_raw", "onset_2y"])
    d = pd.concat(prior, ignore_index=True)
    d = d[~d["breach_at_origin"].astype(bool)]
    k = pit[pit["complete_2y"]][["company", "seq", "onset_2y"]]
    d = d.merge(k, on=["company", "seq"])
    return d.rename(columns={"model_raw_2y": "p_raw"})[["cutoff", "company", "p_raw", "onset_2y"]].dropna()


def cmd_run(args):
    OUT.mkdir(parents=True, exist_ok=True)
    cuts = [pd.Timestamp(c) for c in args.cutoffs] if args.cutoffs else CUTOFFS
    for c in cuts:
        f = OUT / f"cutoff_{c.date()}.parquet"
        if f.exists():
            continue
        out = run_cutoff(c, with_model=not args.no_model)
        out.to_parquet(f, index=False)
        ar = ~out["breach_at_origin"]
        print(f"{c.date()} origins={len(out)} at_risk={int(ar.sum())} "
              f"cal={out['cal_mode'].iloc[0] if 'cal_mode' in out else '-'} "
              f"mean_raw={out.loc[ar, 'model_raw_2y'].mean() if 'model_raw_2y' in out else float('nan'):.3f} "
              f"mean_cal={out.loc[ar, 'model_p_2y'].mean() if 'model_p_2y' in out else float('nan'):.3f} "
              f"hist_rate={out['hist_base_rate'].iloc[0]:.3f}", flush=True)


# ---- evaluation ----------------------------------------------------------------------------------------------------
SCORERS = {"model": "model_p_2y", "model_raw": "model_raw_2y", "scorecard": "scorecard_2y",
           "leverage_rank": "leverage_rank", "altman_z2": "altman_z2"}
PROBABILISTIC = ("model", "model_raw", "scorecard")


def scores() -> pd.DataFrame:
    d = pd.concat([pd.read_parquet(p) for p in sorted(OUT.glob("cutoff_*.parquet"))], ignore_index=True)
    lab = final_labels().set_index(["company", "seq"])
    key = list(zip(d["company"], d["seq"]))
    for c in ("onset_1y", "onset_2y", "severe_2y", "complete_1y", "complete_2y", "label_source_2y"):
        d[c] = lab[c].reindex(key).to_numpy()
    d["at_risk"] = ~d["breach_at_origin"].astype(bool) & pd.notna(lab["at_risk"].reindex(key).to_numpy())
    return d


def evaluable(d: pd.DataFrame) -> pd.DataFrame:
    return d[d["at_risk"] & d["complete_2y"].fillna(False).astype(bool)].reset_index(drop=True)


def metric_table(e: pd.DataFrame) -> list[dict]:
    y = e["onset_2y"].astype(bool).to_numpy()
    rows = []
    for name, col in SCORERS.items():
        if col not in e:
            continue
        s = e[col].to_numpy(float)
        ok = ~np.isnan(s)
        r = dict(scorer=name, n=int(ok.sum()), onsets=int(y[ok].sum()), auc=metrics.auc(s[ok], y[ok]),
                 auc_within_cutoff=metrics.auc_within(s[ok], y[ok], e["cutoff"].astype(str).to_numpy()[ok]),
                 top_decile_capture=metrics.top_decile_capture(s[ok], y[ok], e["cutoff"].astype(str).to_numpy()[ok]))
        if name in PROBABILISTIC:
            r.update(brier=metrics.brier(s[ok], y[ok]), mean_predicted=float(s[ok].mean()))
        rows.append(r)
    return rows


def severe_cases(d: pd.DataFrame) -> list[dict]:
    cases = P.cases_table()
    if cases is None:
        return []
    d = d.copy()
    ar = d[~d["breach_at_origin"].astype(bool)].copy()
    ar["rank_pct"] = ar.groupby("cutoff")["model_p_2y"].rank(ascending=False, pct=True)
    ar["rank"] = ar.groupby("cutoff")["model_p_2y"].rank(ascending=False, method="min")
    ar["n"] = ar.groupby("cutoff")["model_p_2y"].transform("count")
    out = []
    for c in cases.sort_values("event_date").groupby("company").head(1).itertuples(index=False):
        ev = pd.Timestamp(c.event_date)
        g = d[(d["company"] == c.company) & (pd.to_datetime(d["cutoff"]) < ev)].sort_values("cutoff")
        if g.empty:
            out.append(dict(company=c.company, event_date=str(ev.date()), event_type=c.event_type, scored=False))
            continue
        last = g.iloc[-1]
        row = dict(company=c.company, event_date=str(ev.date()), event_type=c.event_type, scored=True,
                   cutoff=str(pd.Timestamp(last["cutoff"]).date()), period=last["period"],
                   in_stress=bool(last["breach_at_origin"]), p2y=float(last["model_p_2y"]),
                   covenant_class=last["covenant_class"])
        if not row["in_stress"]:
            r = ar[(ar["cutoff"] == last["cutoff"]) & (ar["company"] == c.company)].iloc[0]
            row.update(rank=int(r["rank"]), n=int(r["n"]), rank_pct=float(r["rank_pct"]), top_fifth=bool(r["rank_pct"] <= 0.2))
        out.append(row)
    return out


def summary() -> dict:
    d = scores()
    d.to_csv(OUT / "scores.csv", index=False)
    e = evaluable(d)
    y = e["onset_2y"].astype(bool).to_numpy()
    base = float(y.mean())
    table = metric_table(e)
    by = {r["scorer"]: r for r in table}
    boot = [bootstrap_auc_diff(e, "model_p_2y", b) for b in ("scorecard_2y", "leverage_rank", "altman_z2")]
    gen = pd.concat([pd.read_parquet(p) for p in sorted(OUT.glob("gen_*.parquet"))], ignore_index=True)
    gen.to_csv(OUT / "generative.csv", index=False)
    cov80, cov95 = float(gen["hit80"].mean()), float(gen["hit95"].mean())
    cases = severe_cases(d)
    eligible = [c for c in cases if c.get("scored") and not c["in_stress"]]
    top = sum(c["top_fifth"] for c in eligible)
    gate = json.loads((ROOT / "output/v2/gate_a.json").read_text())
    iu = gate["infra_utility"]
    crit = {
        "1_brier": dict(model=by["model"]["brier"], base=base * (1 - base), scorecard=by["scorecard"]["brier"],
                        passed=by["model"]["brier"] < min(base * (1 - base), by["scorecard"]["brier"])),
        "2_auc": dict(model=by["model"]["auc"], scorecard=by["scorecard"]["auc"], diff=boot[0]["diff"],
                      ci95=boot[0]["ci95"], passed=boot[0]["diff"] > 0 and boot[0]["ci95"][0] > 0),
        "3_intervals": dict(cov80=cov80, cov95=cov95, n=int(gen["hit80"].notna().sum()),
                            passed=abs(cov80 - 0.8) <= 0.05 and abs(cov95 - 0.95) <= 0.05),
        "4_severe": dict(eligible=len(eligible), top_fifth=int(top), passed=len(eligible) > 0 and top > len(eligible) / 2),
        "5_infra": dict(v1_share=iu["v1_share"], v2_share=iu["v2_share"], ratio=iu["ratio"], passed=iu["ratio"] <= 0.5),
    }
    out = dict(n_cutoffs=int(d["cutoff"].nunique()), n_origins=len(d), n_evaluable=len(e), onsets=int(y.sum()),
               base_rate=base, base_brier=base * (1 - base), metrics=table, bootstrap=boot, criteria=crit,
               passed=all(v["passed"] for v in crit.values()), cases=cases,
               by_period=_by(e, "period"), by_class=_by(e, "covenant_class"), by_year=_by_year(e),
               calibration=_calibration(e), cal_modes=d.groupby("cutoff")["cal_mode"].first().astype(str)
               .reset_index().assign(cutoff=lambda x: x["cutoff"].astype(str)).to_dict("records")
               if "cal_mode" in d else [],
               generative=gen.groupby(["feature", "step"]).agg(n=("crps", "size"), crps=("crps", "mean"),
                                                                 cov80=("hit80", "mean"), cov95=("hit95", "mean"))
               .round(4).reset_index().to_dict("records"))
    (OUT / "summary.json").write_text(json.dumps(out, indent=1, default=lambda v: v.item() if hasattr(v, "item") else str(v)))
    return out


def _by(e: pd.DataFrame, col: str) -> list[dict]:
    rows = []
    for k, g in e.groupby(col):
        y = g["onset_2y"].astype(bool).to_numpy()
        r = dict(key=str(k), n=len(g), onsets=int(y.sum()), rate=float(y.mean()), mean_model=float(g["model_p_2y"].mean()))
        if 0 < y.sum() < len(y):
            r.update(auc_model=metrics.auc(g["model_p_2y"].to_numpy(float), y),
                     auc_scorecard=metrics.auc(g["scorecard_2y"].to_numpy(float), y),
                     brier_model=metrics.brier(g["model_p_2y"].to_numpy(float), y),
                     brier_scorecard=metrics.brier(g["scorecard_2y"].to_numpy(float), y))
        rows.append(r)
    return rows


def _by_year(e: pd.DataFrame) -> list[dict]:
    return _by(e.assign(year=pd.to_datetime(e["cutoff"]).dt.year), "year")


def _calibration(e: pd.DataFrame, bins: int = 10) -> list[dict]:
    y = e["onset_2y"].astype(float)
    out = []
    for name, col in (("model", "model_p_2y"), ("model_raw", "model_raw_2y"), ("scorecard", "scorecard_2y")):
        q = pd.qcut(e[col].rank(method="first"), bins, labels=False)
        g = pd.DataFrame({"p": e[col], "y": y, "q": q}).groupby("q").agg(pred=("p", "mean"), obs=("y", "mean"), n=("y", "size"))
        out += [dict(scorer=name, bin=int(i), pred=float(r.pred), obs=float(r.obs), n=int(r.n)) for i, r in g.iterrows()]
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="arf.backtest_v2")
    ap.add_argument("cmd", choices=("run", "summary"))
    ap.add_argument("--cutoffs", nargs="*")
    ap.add_argument("--no-model", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "run":
        cmd_run(a)
    else:
        print(json.dumps({k: v for k, v in summary().items() if k in ("criteria", "metrics", "passed")}, indent=1,
                         default=float))


if __name__ == "__main__":
    main()
