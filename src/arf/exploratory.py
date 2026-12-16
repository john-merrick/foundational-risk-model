"""Exploratory analyses run after the pre-registered test (reported separately; they do not change pass/fail).

1. Company-cluster bootstrap of AUC differences (model − benchmark) on the at-risk, complete 2-year origins.
2. Walk-forward recalibration of the model's 2-year probability: at origin Y, fit a logistic map
   logit(p_adj) = a + b·logit(p) on origins ≤ Y−2 (whose 2-year outcomes were reported by the cutoff); first usable
   origin needs ≥ 3 earlier origins. Compared on the same origins against the raw model and the scorecard.
3. Severe-distress case paths: model probability and within-origin rank for each verified case in the origins
   before its event.
Outputs: `output/backtest/exploratory.json`.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from . import metrics

ROOT = Path(__file__).resolve().parents[2]
BT = ROOT / "output" / "backtest"
N_BOOT = 2000


def _logit(p):
    p = np.clip(np.asarray(p, float), 1e-4, 1 - 1e-4)
    return np.log(p / (1 - p))


def at_risk(scores: pd.DataFrame) -> pd.DataFrame:
    return scores[scores["at_risk"].astype(bool) & scores["complete_2y"].astype(bool)].reset_index(drop=True)


def bootstrap_auc_diff(d: pd.DataFrame, a: str, b: str, seed: int = 0) -> dict:
    """AUC(a) − AUC(b) on rows where both scores exist; 95% interval by resampling companies."""
    d = d.dropna(subset=[a, b])
    y = d["onset_2y"].astype(bool).to_numpy()
    sa, sb = d[a].to_numpy(float), d[b].to_numpy(float)
    point = metrics.auc(sa, y) - metrics.auc(sb, y)
    comp = d["company"].to_numpy()
    uniq = np.unique(comp)
    idx = {c: np.flatnonzero(comp == c) for c in uniq}
    rng = np.random.default_rng(seed)
    diffs = []
    for _ in range(N_BOOT):
        pick = np.concatenate([idx[c] for c in rng.choice(uniq, len(uniq), replace=True)])
        diffs.append(metrics.auc(sa[pick], y[pick]) - metrics.auc(sb[pick], y[pick]))
    lo, hi = np.nanquantile(diffs, [0.025, 0.975])
    return dict(a=a, b=b, n=len(d), diff=round(point, 3), ci95=[round(lo, 3), round(hi, 3)],
                share_positive=round(float(np.nanmean(np.array(diffs) > 0)), 3))


def recalibrated(d: pd.DataFrame) -> pd.Series:
    out = pd.Series(np.nan, index=d.index)
    years = sorted(d["origin_year"].unique())
    for y in years:
        train = d[d["origin_year"] <= y - 2].dropna(subset=["model_p_breach_2y"])
        if train["origin_year"].nunique() < 3 or train["onset_2y"].nunique() < 2:
            continue
        lr = LogisticRegression(max_iter=1000).fit(_logit(train["model_p_breach_2y"]).reshape(-1, 1),
                                                   train["onset_2y"].astype(int))
        cur = d["origin_year"].eq(y) & d["model_p_breach_2y"].notna()
        out[cur] = lr.predict_proba(_logit(d.loc[cur, "model_p_breach_2y"]).reshape(-1, 1))[:, 1]
    return out


def case_paths(scores: pd.DataFrame, cases: pd.DataFrame) -> list[dict]:
    s = scores.copy()
    s["rank"] = s.groupby("origin_year")["model_p_breach_2y"].rank(ascending=False, method="min")
    s["n"] = s.groupby("origin_year")["model_p_breach_2y"].transform("count")
    rows = []
    first = cases.sort_values("event_date").groupby("ticker").head(1)
    for c in first.itertuples(index=False):
        ev = pd.Timestamp(c.event_date)
        g = s[(s["company"].astype(str) == str(c.ticker)) & (pd.to_datetime(s["cutoff"]) < ev)]
        g = g.sort_values("origin_year").tail(3)
        rows.append(dict(ticker=str(c.ticker), name=c.name, event_date=str(ev.date()), event_type=c.event_type,
                         scored=[dict(origin=int(r.origin_year), p2y=None if pd.isna(r.model_p_breach_2y) else
                                      round(float(r.model_p_breach_2y), 3),
                                      rank=None if pd.isna(r["rank"]) else int(r["rank"]), n=int(r["n"]),
                                      in_breach=bool(r.breach_at_origin))
                                 for _, r in g.iterrows()]))
    return rows


def run() -> dict:
    scores = pd.read_csv(BT / "scores.csv", dtype={"company": str})
    d = at_risk(scores)
    boots = [bootstrap_auc_diff(d, "model_p_breach_2y", b) for b in
             ("scorecard_2y", "leverage_rank", "altman_z2", "structural_lite_2y")]
    d["model_recal_2y"] = recalibrated(d)
    m = d.dropna(subset=["model_recal_2y", "scorecard_2y"])
    y = m["onset_2y"].astype(bool).to_numpy()
    base = y.mean()
    recal = dict(origins=sorted(int(v) for v in m["origin_year"].unique()), n=len(m), onsets=int(y.sum()),
                 base_rate=round(base, 4), base_brier=round(base * (1 - base), 4),
                 brier_raw=round(metrics.brier(m["model_p_breach_2y"].to_numpy(), y), 4),
                 brier_recal=round(metrics.brier(m["model_recal_2y"].to_numpy(), y), 4),
                 brier_scorecard=round(metrics.brier(m["scorecard_2y"].to_numpy(), y), 4),
                 mean_raw=round(float(m["model_p_breach_2y"].mean()), 4),
                 mean_recal=round(float(m["model_recal_2y"].mean()), 4),
                 auc_raw=round(metrics.auc(m["model_p_breach_2y"].to_numpy(), y), 3))
    cases_p = ROOT / "data/universe/distress_cases.csv"
    cases = case_paths(scores, pd.read_csv(cases_p, dtype={"ticker": str})) if cases_p.exists() else []
    out = dict(bootstrap=boots, recalibration=recal, cases=cases)
    (BT / "exploratory.json").write_text(json.dumps(out, indent=1))
    d[["origin_year", "company", "model_recal_2y"]].to_csv(BT / "recalibrated.csv", index=False)
    return out


if __name__ == "__main__":
    print(json.dumps(run(), indent=1))
