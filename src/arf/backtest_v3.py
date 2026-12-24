"""v3 walk-forward backtest (SPEC_v3, frozen 2026-12-24).

`uv run python -m arf.backtest_v3 run [--cutoffs ...] [--variant main|nodebt|nogap]` — one file per cutoff in
`output/v3/backtest/<variant>/` (resumable). `summary` evaluates §8 and writes `summary.json`.

Per cutoff c (point in time throughout):
- frames: `v3data.frames_v3_at(c)` (gap-filled facts, D&A imputation); origins as v2 (latest frame, period end ≥
  c − 15 months); origin event tokens extended to (period_end − 1y, c] (§3) and origin stress status from them;
- model: v3 SEC checkpoint (`pretrain_v3`) fine-tuned on v3 FY/H1 chains; 500 paths under regime-weighted macro
  scenarios (§5.1); stress via engine v2 with EBITDA fill (§2.3) and rate pass-through (§5.2);
- intercept-only walk-forward calibration (§6);
- scorecard refit with the debt-maturity features (§7);
- same-path ablations: no pass-through, no EBITDA fill; re-sampled ablations: uniform scenarios, no post-period
  event tokens (§11). Variants `nodebt` (v2 SEC checkpoints, no debt tokens) and `nogap` (v2 frames: no gap fill or
  imputation) are separate runs.
Evaluation labels (§3): onset windows start at the cutoff (`origin_labels`).
"""
from __future__ import annotations

import argparse
import json
import time
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import torch

from . import backtest_v2 as B2
from . import benchmarks, metrics
from . import engine_v2 as E
from . import features as F_
from . import labels_v2 as L
from . import pipeline as P
from . import pretrain_v3
from . import train as T
from .halfyear import frames_v2_at
from .sample import sample_paths
from .schema import EVENT_TYPES, FIN_GROUPS
from .v3data import frames_v3_at

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "output/v3/backtest"
CUTOFFS = B2.CUTOFFS
N_PATHS, HORIZON, SEED = 500, 2, 0
SCORECARD_FEATURES = benchmarks.SCORECARD_FEATURES + ("st_debt_share", "st_debt_liquidity")
REGIME_SERIES = ("gdp_growth", "unemployment", "policy_rate", "gov_10y", "cpi_inflation", "commodity_aud", "audusd")
GEN_FEATURES = B2.GEN_FEATURES


# ---- data ----------------------------------------------------------------------------------------------------------
def frames_at(cutoff, variant: str = "main") -> pd.DataFrame:
    return (frames_v2_at if variant == "nogap" else frames_v3_at)(cutoff, ROOT / "data")


@lru_cache(maxsize=2)
def final_frames(variant: str = "main") -> pd.DataFrame:
    f = frames_at(None, variant).sort_values(["company", "seq"]).reset_index(drop=True)
    prev = f.set_index(["company", "seq"]).reindex(list(zip(f["company"], f["seq"] - 2))).reset_index(drop=True)
    f["breach"] = B2.breach_fn(f, prev).to_numpy()
    return f


def extend_events(orig: pd.DataFrame, events: pd.DataFrame, cutoff: pd.Timestamp) -> pd.DataFrame:
    """Origin event flags over (period_end − 1y, cutoff] (§3)."""
    o = orig.copy()
    ev = events[pd.to_datetime(events["date"]) <= cutoff].assign(date=lambda x: pd.to_datetime(x["date"]))
    by = {c: g for c, g in ev.groupby("company")}
    for i, (co, e) in enumerate(zip(o["company"], pd.to_datetime(o["period_end"]))):
        g = by.get(co)
        if g is None:
            continue
        for t in g.loc[g["date"] > e - pd.DateOffset(years=1), "event_type"].unique():
            if t in EVENT_TYPES:
                o.iat[i, o.columns.get_loc(f"ev_{t}")] = 1.0
    return o


def origin_labels(orig: pd.DataFrame, cutoff: pd.Timestamp, final: pd.DataFrame, events: pd.DataFrame,
                  cases: pd.DataFrame | None, horizons=(1, 2)) -> pd.DataFrame:
    """§3 labels per origin: fundamental onset = a later final frame with period end in (e, e + h] in stress; event
    onset = a distress event (or verified case) in (cutoff, e + h]; complete as v2."""
    ev = events.assign(date=pd.to_datetime(events["date"]))
    ev_by = {c: g for c, g in ev.groupby("company")}
    case_by = {} if cases is None else {c: pd.to_datetime(g["event_date"]) for c, g in cases.groupby("company")}
    fr_by = {c: g for c, g in final.assign(period_end=pd.to_datetime(final["period_end"])).groupby("company")}
    out = pd.DataFrame(index=orig.index)
    for h in horizons:
        rows = []
        for co, grp, e in zip(orig["company"], orig["group"], pd.to_datetime(orig["period_end"])):
            end = e + pd.DateOffset(years=h)
            g = fr_by.get(co, final.iloc[0:0])
            fund = bool(g.loc[(g["period_end"] > e) & (g["period_end"] <= end), "breach"].any())
            done = bool((g["period_end"] >= end - pd.Timedelta(days=31)).any())
            evt = sev = False
            eg = ev_by.get(co)
            if eg is not None:
                w = eg.loc[(eg["date"] > cutoff) & (eg["date"] <= end), "event_type"]
                sev = bool(w.eq("administration").any())
                evt = sev or (bool(w.isin(("covenant", "going_concern")).any()) and grp not in FIN_GROUPS)
            d = case_by.get(co)
            if d is not None and ((d > cutoff) & (d <= end)).any():
                sev = evt = True
            rows.append((fund or evt, sev, done or evt))
        out[f"onset_{h}y"], out[f"severe_{h}y"], out[f"complete_{h}y"] = map(list, zip(*rows))
    return out


# ---- macro ---------------------------------------------------------------------------------------------------------
def macro_paths(series: list[str], cutoff, n: int, horizon: int, seed: int, weighted: bool = True):
    """Scenario arrays per country (n, horizon, n_series) and AU policy-rate change vs origin (n, horizon), with
    anchors chosen once (joint across countries): regime-weighted (§5.1) or uniform."""
    macro = F_.load_macro(ROOT / "data")
    m = macro[macro["available_date"] <= pd.Timestamp(cutoff)]
    wide = {c: g.pivot_table(index="period_end", columns="series", values="value", aggfunc="last").sort_index()
            for c, g in m.groupby("country")}
    au = wide["AU"]
    months = au.index
    eligible = [i for i in range(len(months)) if i + 12 * horizon < len(months)]
    rng = np.random.default_rng(seed)
    if weighted:
        x = au.reindex(columns=list(REGIME_SERIES)).ffill()
        mu, sd = x.iloc[eligible].mean(), x.iloc[eligible].std().replace(0, 1)
        z = ((x - mu) / sd).fillna(0.0)
        cur = z.iloc[-1].to_numpy()
        d = np.sqrt(((z.iloc[eligible].to_numpy() - cur) ** 2).sum(axis=1))
        h = np.median(d)
        k = np.exp(-d ** 2 / (2 * h ** 2))
        w = 0.8 * k / k.sum() + 0.2 / len(eligible)
        pick = rng.choice(eligible, size=n, replace=True, p=w / w.sum())
    else:
        pick = rng.choice(eligible, size=n, replace=True)
    dates = months[pick]
    out = {}
    for c, wd in wide.items():
        wd = wd.reindex(columns=series)
        idx = [[wd.index.get_indexer([dt + pd.offsets.MonthEnd(12 * k)], method="nearest")[0]
                for k in range(1, horizon + 1)] for dt in dates]
        out[c] = np.stack([wd.iloc[ix].to_numpy(float) for ix in idx])
    pr = au["policy_rate"]
    delta = np.stack([[pr.iloc[au.index.get_indexer([dt + pd.offsets.MonthEnd(12 * k)], method="nearest")[0]]
                       for k in range(1, horizon + 1)] for dt in dates]) - pr.iloc[-1]
    return out, delta, dates


# ---- model ---------------------------------------------------------------------------------------------------------
def finetune(cutoff: pd.Timestamp, variant: str) -> Path:
    out = P.MODELS / f"finetune_v3{'' if variant == 'main' else '_' + variant}_{cutoff.date()}"
    if any(out.glob("*.pt")):
        return out
    parent = P.pretrain_ckpt(cutoff) if variant == "nodebt" else pretrain_v3.ckpt(cutoff)
    while not (Path(parent) / "tokenizer.json").exists():  # checkpoint still being pretrained
        time.sleep(60)
    args = SimpleNamespace(cmd="finetune_v2" if variant == "nogap" else "finetune_v3", cutoff=str(cutoff.date()),
                           out=str(out), epochs=30, batch=32, lr=1e-4, warmup=20, patience=4, max_steps=None,
                           max_companies=None, device=None, seed=SEED, no_amp=False, synthetic=False,
                           **{"from": str(parent)})
    T.run(args)
    return out


def _sample(model, tok, frames_c, orig, mp):
    chains = orig["company"] + "|" + orig["period"]
    h = frames_c.assign(company=frames_c["company"] + "|" + frames_c["period"])
    h = h[h["company"].isin(set(chains))].copy()
    # origin rows carry the (possibly extended) origin event flags
    ev_cols = [f"ev_{t}" for t in EVENT_TYPES]
    o = orig.assign(company=chains).set_index(["company", "seq"])[ev_cols]
    key = pd.MultiIndex.from_arrays([h["company"], h["seq"]])
    hit = key.isin(o.index)
    h.loc[hit, ev_cols] = o.reindex(key[hit]).to_numpy()
    h = F_.attach_macro(h, F_.load_macro(ROOT / "data"), orig["cutoff"].iloc[0], tok.macro_series)
    paths = sample_paths(model, tok, h, mp, N_PATHS, HORIZON, seed=SEED, half=True)
    paths["company"] = paths["company"].str.split("|").str[0]
    return paths


def path_diagnostics(paths: pd.DataFrame, scen: pd.DataFrame | None = None) -> pd.DataFrame:
    """§10 per company from step-1 paths: model-implied DOL, cover elasticity, predicted spreads and (with `scen`,
    the AU step-1 scenario values per path) revenue-growth betas to commodity prices, AUD/USD and GDP growth."""
    p0 = paths[paths["step"] == 0].drop_duplicates("company").set_index("company")
    p1 = paths[paths["step"] == 1]
    rows = {}
    for co, g in p1.groupby("company"):
        m0 = p0.at[co, "ebit_margin"]
        g_rev = np.expm1(g["rev_growth"].to_numpy(float))
        r = dict(spread_rev=float(np.nanquantile(g["rev_growth"], .75) - np.nanquantile(g["rev_growth"], .25))
                 if g["rev_growth"].notna().sum() > 10 else np.nan,
                 spread_margin=float(np.nanquantile(g["ebitda_margin"], .75) - np.nanquantile(g["ebitda_margin"], .25))
                 if g["ebitda_margin"].notna().sum() > 10 else np.nan, dol_model=np.nan, cover_elasticity=np.nan)
        if pd.notna(m0) and m0 > 0.02:
            g_ebit = g["ebit_margin"].to_numpy(float) * (1 + g_rev) / m0 - 1
            ok = ~np.isnan(g_rev) & ~np.isnan(g_ebit)
            if ok.sum() > 50 and np.std(g_rev[ok]) > 1e-4:
                r["dol_model"] = float(np.polyfit(g_rev[ok], np.clip(g_ebit[ok], -5, 5), 1)[0])
        c0 = p0.at[co, "interest_cover"]
        if pd.notna(m0) and m0 > 0 and pd.notna(c0) and 0 < c0 < E.v1.COVER_CAP:
            ebit_ratio = g["ebit_margin"].to_numpy(float) * (1 + g_rev) / m0
            cov = g["interest_cover"].to_numpy(float)
            ok = (ebit_ratio > 0) & (cov > 0) & (cov < E.v1.COVER_CAP)
            if ok.sum() > 50 and np.std(np.log(ebit_ratio[ok])) > 1e-4:
                r["cover_elasticity"] = float(np.polyfit(np.log(ebit_ratio[ok]), np.log(cov[ok] / c0), 1)[0])
        if scen is not None:
            s = scen.reindex(g["path"].to_numpy())
            y = g["rev_growth"].to_numpy(float)
            X = np.c_[np.ones(len(y)), s.to_numpy(float)]
            ok = ~np.isnan(y) & ~np.isnan(X).any(axis=1)
            if ok.sum() > 50:
                b = np.linalg.lstsq(X[ok], y[ok], rcond=None)[0]
                r.update({f"beta_{c}": float(v) for c, v in zip(scen.columns, b[1:])})
        rows[co] = r
    return pd.DataFrame.from_dict(rows, orient="index")


def _generative(paths, orig, cutoff, final):
    realised = final.set_index(["company", "seq"])
    seq0 = orig.set_index("company")["seq"]
    rows = []
    for (co, step), g in paths[paths["step"] >= 1].groupby(["company", "step"]):
        key = (co, int(seq0[co]) + 2 * int(step))
        if key not in realised.index:
            continue
        obs = realised.loc[key]
        for feat in GEN_FEATURES:
            s = g[feat].to_numpy(float)
            if pd.isna(obs[feat]) or np.isnan(s).all():
                continue
            rows.append(dict(cutoff=cutoff, company=co, step=int(step), feature=feat, observed=float(obs[feat]),
                             median=float(np.nanmedian(s)), crps=metrics.crps_samples(s, obs[feat]),
                             hit80=metrics.interval_hit(s, obs[feat], 0.8),
                             hit95=metrics.interval_hit(s, obs[feat], 0.95), pit=metrics.pit(s, obs[feat]),
                             spread=float(np.nanquantile(s, .75) - np.nanquantile(s, .25))))
    return pd.DataFrame(rows)


# ---- one cutoff ----------------------------------------------------------------------------------------------------
def run_cutoff(cutoff: pd.Timestamp, variant: str = "main", with_model: bool = True) -> pd.DataFrame:
    events = P.events_table()
    frames_c = frames_at(cutoff, variant)
    orig = B2.origins(frames_c, cutoff).assign(cutoff=cutoff)
    orig_ext = extend_events(orig, events, cutoff)
    prev = frames_c.set_index(["company", "seq"]).reindex(
        list(zip(orig["company"], orig["seq"] - 2))).reset_index(drop=True)
    out = orig[["company", "group", "covenant_class", "fiscal_year", "period", "seq", "period_end",
                "available_date", "cutoff"]].copy()
    out["breach_at_origin"] = E.breach(orig_ext, B2.covenants(), B2.defaults(), prev).to_numpy()
    out["breach_at_origin_v2rule"] = E.breach(orig, B2.covenants(), B2.defaults(), prev).to_numpy()
    out["ebitda_missing_v2"] = frames_v2_at(cutoff, ROOT / "data").set_index(["company", "seq"])[
        "ebitda_margin"].reindex(list(zip(orig["company"], orig["seq"]))).isna().to_numpy()
    for c in ("ebit_margin", "ebitda_margin", "interest_cover", "nd_ebitda", "gearing", "st_debt_share",
              "st_debt_liquidity", "cost_of_debt", "rev_growth"):
        out[f"o_{c}"] = orig[c].to_numpy()
    out["leverage_rank"] = benchmarks.leverage_rank(orig).to_numpy()
    out["altman_z2"] = benchmarks.altman_z2(orig).to_numpy()
    # point-in-time frame labels for scorecard training and the historical base rate
    cases = P.cases_table()
    pit = L.onsets(frames_c, B2.breach_fn, events[pd.to_datetime(events["date"]) <= cutoff],
                   None if cases is None else cases[pd.to_datetime(cases["event_date"]) <= cutoff])
    known = pit[pit["at_risk"] & pit["complete_2y"]]
    train = known[["company", "seq", "onset_2y"]].merge(frames_c, on=["company", "seq"])
    out["scorecard_2y"] = benchmarks.scorecard(train, train["onset_2y"], orig, SCORECARD_FEATURES).to_numpy()
    out["scorecard_v2_2y"] = benchmarks.scorecard(train, train["onset_2y"], orig).to_numpy()
    base = float(known["onset_2y"].mean()) if len(known) else np.nan
    out["hist_base_rate"] = base
    if with_model:
        model, tok, _ = T.load_checkpoint(finetune(cutoff, variant))
        mpw, dw, _ = macro_paths(tok.macro_series, cutoff, N_PATHS, HORIZON, SEED, weighted=True)
        mpu, du, _ = macro_paths(tok.macro_series, cutoff, N_PATHS, HORIZON, SEED, weighted=False)
        r0 = orig.set_index("company")["cost_of_debt"]
        st = orig.set_index("company")["st_debt_share"]
        cls, cov, dfl = B2.classes(), B2.covenants(), B2.defaults()
        at_risk = ~out["breach_at_origin"].to_numpy()

        def score(paths, delta, tag, fill=True, passthrough=True):
            pt = dict(r0=r0, st=st, delta=delta) if passthrough else None
            pr = E.path_breach_probability(paths, HORIZON, cls, cutoff, cov, dfl, fill_ebitda=fill, passthrough=pt)
            raw = out["company"].map(pr["p_breach_2y"]).to_numpy(float)
            out[f"raw_{tag}"] = raw
            out[f"p_{tag}"] = B2.calibrate(raw, at_risk, pd.DataFrame(columns=["cutoff", "p_raw", "onset_2y"]),
                                           base)[0]
            return pr

        paths = _sample(model, tok, frames_c, orig_ext.assign(cutoff=cutoff), mpw)
        pr = score(paths, dw, "main")
        out["raw_main_1y"] = out["company"].map(pr["p_breach_1y"]).to_numpy(float)
        for c in [c for c in pr.columns if c.startswith("p_rule_") or c.startswith("headroom")]:
            out[c] = out["company"].map(pr[c]).to_numpy(float)
        score(paths, dw, "nopass", passthrough=False)
        score(paths, dw, "nofill", fill=False)
        ix = [tok.macro_series.index(c) for c in ("commodity_aud", "audusd", "gdp_growth")]
        scen = pd.DataFrame(mpw["AU"][:, 0, ix], columns=["commodity_aud", "audusd", "gdp_growth"])
        diag = path_diagnostics(paths, scen)
        for c in diag.columns:
            out[c] = out["company"].map(diag[c]).to_numpy(float)
        _generative(paths, orig, cutoff, final_frames(variant)).to_parquet(
            OUT / variant / f"gen_{cutoff.date()}.parquet", index=False)
        if variant == "main":
            score(_sample(model, tok, frames_c, orig_ext.assign(cutoff=cutoff), mpu), du, "uniform")
            score(_sample(model, tok, frames_c, orig.assign(cutoff=cutoff), mpw), dw, "noevents")
        del model
        if torch.backends.mps.is_available():
            torch.mps.empty_cache()
    return out


def cmd_run(a):
    d = OUT / a.variant
    d.mkdir(parents=True, exist_ok=True)
    for c in [pd.Timestamp(x) for x in a.cutoffs] if a.cutoffs else CUTOFFS:
        f = d / f"cutoff_{c.date()}.parquet"
        if f.exists():
            continue
        out = run_cutoff(c, a.variant, not a.no_model)
        out.to_parquet(f, index=False)
        ar = ~out["breach_at_origin"]
        print(f"{c.date()} {a.variant} origins={len(out)} at_risk={int(ar.sum())} "
              f"raw={out.loc[ar, 'raw_main'].mean() if 'raw_main' in out else float('nan'):.3f} "
              f"base={out['hist_base_rate'].iloc[0]:.3f}", flush=True)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="arf.backtest_v3")
    ap.add_argument("cmd", choices=("run",))
    ap.add_argument("--cutoffs", nargs="*")
    ap.add_argument("--variant", default="main", choices=("main", "nodebt", "nogap"))
    ap.add_argument("--no-model", action="store_true")
    cmd_run(ap.parse_args(argv))


if __name__ == "__main__":
    main()
