"""Exploratory analyses of the v2 backtest (not pre-registered; reported as such). Writes
`output/v2/backtest/exploratory.json`.

1. Raw (uncalibrated) model vs scorecard: AUC difference with company-cluster bootstrap.
2. Post-burn-in: cutoffs where the logistic calibration layer was active (≥ 30 onsets known), model vs scorecard on
   Brier and AUC with bootstrap.
3. Within-cutoff ranking: AUC of within-cutoff percentiles (removes level differences across cutoffs).
4. v1 vs v2 model on the same origins and the same v2 labels: April cutoffs, FY origins scored by both.
5. Annual realised stress rate vs mean predicted (does any scorer track the cycle?).
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from . import backtest_v2 as B, metrics
from .exploratory import bootstrap_auc_diff

ROOT = Path(__file__).resolve().parents[2]


def _brier_boot(d: pd.DataFrame, a: str, b: str, n: int = 2000, seed: int = 0) -> dict:
    y = d["onset_2y"].astype(float).to_numpy()
    sa, sb = d[a].to_numpy(float), d[b].to_numpy(float)
    comp = d["company"].to_numpy()
    uniq = np.unique(comp)
    idx = {c: np.flatnonzero(comp == c) for c in uniq}
    rng = np.random.default_rng(seed)
    diffs = []
    for _ in range(n):
        k = np.concatenate([idx[c] for c in rng.choice(uniq, len(uniq))])
        diffs.append(np.mean((sa[k] - y[k]) ** 2) - np.mean((sb[k] - y[k]) ** 2))
    lo, hi = np.quantile(diffs, [0.025, 0.975])
    return dict(a=a, b=b, diff=round(float(np.mean((sa - y) ** 2) - np.mean((sb - y) ** 2)), 4),
                ci95=[round(float(lo), 4), round(float(hi), 4)])


def _clean(b: dict) -> dict:
    return {k: ([float(x) for x in v] if isinstance(v, list) else v) for k, v in b.items()}


def run() -> dict:
    d = pd.read_csv(B.OUT / "scores.csv", dtype={"company": str})
    d["at_risk"] = d["at_risk"].astype(bool)
    e = B.evaluable(d)
    y = e["onset_2y"].astype(bool).to_numpy()
    out = {"raw_vs_scorecard": _clean(bootstrap_auc_diff(e, "model_raw_2y", "scorecard_2y")),
           "brier_raw": metrics.brier(e["model_raw_2y"].to_numpy(float), y)}
    # 2. post-burn-in
    logi = d.groupby("cutoff")["cal_mode"].first()
    lc = logi[logi == "logistic"].index
    pb = e[e["cutoff"].isin(lc)].reset_index(drop=True)
    yp = pb["onset_2y"].astype(bool).to_numpy()
    bp = yp.mean()
    out["post_burn_in"] = dict(
        first_cutoff=str(min(lc))[:10], n=len(pb), onsets=int(yp.sum()), base_brier=float(bp * (1 - bp)),
        brier_model=metrics.brier(pb["model_p_2y"].to_numpy(float), yp),
        brier_scorecard=metrics.brier(pb["scorecard_2y"].to_numpy(float), yp),
        auc_model=metrics.auc(pb["model_p_2y"].to_numpy(float), yp),
        auc_raw=metrics.auc(pb["model_raw_2y"].to_numpy(float), yp),
        auc_scorecard=metrics.auc(pb["scorecard_2y"].to_numpy(float), yp),
        auc_boot=_clean(bootstrap_auc_diff(pb, "model_p_2y", "scorecard_2y")),
        brier_boot=_brier_boot(pb, "model_p_2y", "scorecard_2y"),
        mean_model=float(pb["model_p_2y"].mean()), mean_scorecard=float(pb["scorecard_2y"].mean()),
        rate=float(bp))
    # 3. within-cutoff percentiles
    w = e.assign(model_pct=e.groupby("cutoff")["model_raw_2y"].rank(pct=True),
                 scorecard_pct=e.groupby("cutoff")["scorecard_2y"].rank(pct=True))
    out["within_cutoff"] = _clean(bootstrap_auc_diff(w, "model_pct", "scorecard_pct"))
    # 4. v1 vs v2 on matched origins
    v1 = pd.read_csv(ROOT / "output/backtest/scores.csv", dtype={"company": str})
    v1["cutoff"] = pd.to_datetime(v1["cutoff"])
    m = e.assign(cutoff=pd.to_datetime(e["cutoff"])).merge(
        v1[["company", "fiscal_year", "cutoff", "model_p_breach_2y"]], on=["company", "fiscal_year", "cutoff"])
    m = m[m["period"].eq("FY")].dropna(subset=["model_p_breach_2y"]).reset_index(drop=True)
    ym = m["onset_2y"].astype(bool).to_numpy()
    out["v1_vs_v2"] = dict(n=len(m), onsets=int(ym.sum()),
                           auc_v1=metrics.auc(m["model_p_breach_2y"].to_numpy(float), ym),
                           auc_v2_raw=metrics.auc(m["model_raw_2y"].to_numpy(float), ym),
                           auc_v2=metrics.auc(m["model_p_2y"].to_numpy(float), ym),
                           auc_scorecard=metrics.auc(m["scorecard_2y"].to_numpy(float), ym),
                           brier_v1=metrics.brier(m["model_p_breach_2y"].to_numpy(float), ym),
                           brier_v2=metrics.brier(m["model_p_2y"].to_numpy(float), ym),
                           boot_v2raw_v1=_clean(bootstrap_auc_diff(m, "model_raw_2y", "model_p_breach_2y")))
    # 5. cycle
    t = e.assign(year=pd.to_datetime(e["cutoff"]).dt.year).groupby("year").agg(
        n=("onset_2y", "size"), actual=("onset_2y", "mean"), raw=("model_raw_2y", "mean"),
        model=("model_p_2y", "mean"), scorecard=("scorecard_2y", "mean"))
    out["cycle"] = t.round(4).reset_index().to_dict("records")
    out["cycle_corr"] = {c: round(float(t[c].corr(t["actual"])), 3) for c in ("raw", "model", "scorecard")}
    out["calibration_fits"] = (d.groupby("cutoff")[["cal_mode", "cal_a", "cal_b"]].first().round(3).reset_index()
                               .assign(cutoff=lambda x: x["cutoff"].astype(str).str[:10]).to_dict("records"))
    (B.OUT / "exploratory.json").write_text(json.dumps(out, indent=1, default=float))
    return out


if __name__ == "__main__":
    print(json.dumps(run(), indent=1, default=float))
