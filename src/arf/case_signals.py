"""Missed-failure case study follow-up (exploratory, hypothesis-generating): do signals suggested by the missed cases
(Dick Smith, RCR Tomlinson, Billabong) predict v2 stress onsets across the whole backtest, beyond the model?

For every evaluable origin in `output/v2/backtest/scores.csv` (at risk, complete 2-year outcome), signals are computed
from frames, facts and events as known at the origin's cutoff:
- `ebitda_missing`: EBITDA (hence EBITDA-based covenant ratios) blank at the origin;
- `profit_no_cash`: return on assets > 0 but operating cash flow < 0;
- `post_period_event`: going-concern opinion, suspension, covenant breach/waiver, refinancing, capital raise or dividend
  suspension announced after the origin's period end and by the cutoff (known, but in no frame);
- `short_term_debt`: current borrowings ≥ 50% of borrowings, borrowings ≥ 5% of assets;
- `growth_thin_margin`: revenue growth > 30% with EBIT margin < 5%.
For each: prevalence, onset rate with/without, and the coefficient on the signal in a logistic regression of the onset on
logit(raw model p₂) + signal, with a company-cluster bootstrap 95% interval. Writes `output/v2/case_signals.json`.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from . import backtest_v2 as B
from . import features as F_
from . import metrics
from . import pipeline as P
from .halfyear import _wide, aligned_h1

SIGNALS = ("ebitda_missing", "profit_no_cash", "post_period_event", "short_term_debt", "growth_thin_margin")
POST_EVENTS = ("going_concern", "suspension", "covenant", "refinancing", "capital_raise", "dividend_suspension")
CASES = {"DSH": "2015-10-31", "RCR": "2018-10-31", "BBG": "2013-04-30", "TEN": "2017-04-30"}


def _debt_table() -> pd.DataFrame:
    """Current and total borrowings per (company, fiscal_year, period) from FY and H1 facts."""
    out = []
    for dirs, period in ((("facts",), "FY"), (("facts_h1",), "H1")):
        f = F_.load_asx_facts(B.ROOT / "data", dirs)
        if "period" in f:
            f = f[f["period"].fillna(period).eq(period)]
        w, _ = _wide(f)
        w = w.reindex(columns=["borrowings_current", "borrowings_noncurrent", "total_assets"])
        w["period"] = period
        out.append(w.reset_index())
    return pd.concat(out, ignore_index=True)


def compute(d: pd.DataFrame) -> pd.DataFrame:
    d = d.copy()
    ev = P.events_table().assign(date=lambda x: pd.to_datetime(x["date"]))
    ev = ev[ev["event_type"].isin(POST_EVENTS)]
    debt = _debt_table().set_index(["company", "fiscal_year", "period"])
    rows = []
    for cut, g in d.groupby("cutoff"):
        fc = B.frames_v2_at(pd.Timestamp(cut), B.ROOT / "data").set_index(["company", "seq"])
        o = fc.reindex(list(zip(g["company"], g["seq"])))
        evc = ev[ev["date"] <= pd.Timestamp(cut)]
        post = [bool(((evc["company"] == c) & (evc["date"] > pd.Timestamp(e))).any())
                for c, e in zip(g["company"], g["period_end"])]
        dt = debt.reindex(list(zip(g["company"], g["fiscal_year"], g["period"])))
        cur, nc = dt["borrowings_current"].to_numpy(float), dt["borrowings_noncurrent"].to_numpy(float)
        tot = np.nansum(np.c_[cur, nc], axis=1)
        tot[np.isnan(cur) & np.isnan(nc)] = np.nan
        rows.append(pd.DataFrame({
            "idx": g.index,
            "ebitda_missing": o["ebitda_margin"].isna().to_numpy(),
            "profit_no_cash": ((o["roa"] > 0) & (o["cfo_rev"] < 0)).to_numpy(),
            "post_period_event": post,
            "short_term_debt": (np.nan_to_num(cur) / np.where(tot > 0, tot, np.nan) >= 0.5)
                               & (tot / dt["total_assets"].to_numpy(float) >= 0.05),
            "growth_thin_margin": ((o["rev_growth"] > 0.3) & (o["ebit_margin"] < 0.05)).to_numpy(),
        }))
    s = pd.concat(rows).set_index("idx").reindex(d.index)
    return pd.concat([d, s.fillna(False).astype(bool)], axis=1)


def _logit(p):
    p = np.clip(np.asarray(p, float), B.P_FLOOR, 1 - B.P_FLOOR)
    return np.log(p / (1 - p))


def incremental(e: pd.DataFrame, sig: str, n_boot: int = 1000, seed: int = 0) -> dict:
    x = np.c_[_logit(e["model_raw_2y"]), e[sig].astype(float)]
    y = e["onset_2y"].astype(int).to_numpy()

    def coef(ix):
        return LogisticRegression(C=1e6, max_iter=1000).fit(x[ix], y[ix]).coef_[0, 1]
    comp = e["company"].to_numpy()
    uniq = np.unique(comp)
    idx = {c: np.flatnonzero(comp == c) for c in uniq}
    rng = np.random.default_rng(seed)
    allix = np.arange(len(e))
    boots = [coef(np.concatenate([idx[c] for c in rng.choice(uniq, len(uniq))])) for _ in range(n_boot)]
    lo, hi = np.quantile(boots, [0.025, 0.975])
    lr = LogisticRegression(C=1e6, max_iter=1000).fit(x, y)
    return dict(coef=round(float(coef(allix)), 3), odds_ratio=round(float(np.exp(coef(allix))), 2),
                ci95=[round(float(lo), 3), round(float(hi), 3)],
                auc_model=round(metrics.auc(x[:, 0], y.astype(bool)), 4),
                auc_with_signal=round(metrics.auc(lr.decision_function(x), y.astype(bool)), 4))


def run() -> dict:
    d = pd.read_csv(B.OUT / "scores.csv", dtype={"company": str})
    d["at_risk"] = d["at_risk"].astype(bool)
    d = compute(d)
    e = B.evaluable(d)
    out = {"n": len(e), "onsets": int(e["onset_2y"].sum()), "signals": {}}
    for sgn in SIGNALS:
        on = e[sgn]
        y = e["onset_2y"].astype(bool)
        out["signals"][sgn] = dict(prevalence=round(float(on.mean()), 4), n_on=int(on.sum()),
                                   rate_on=round(float(y[on].mean()), 4) if on.any() else None,
                                   rate_off=round(float(y[~on].mean()), 4),
                                   mean_model_on=round(float(e.loc[on, "model_raw_2y"].mean()), 4) if on.any() else None,
                                   mean_model_off=round(float(e.loc[~on, "model_raw_2y"].mean()), 4),
                                   **(incremental(e, sgn) if 10 <= on.sum() < len(e) - 10 else {}))
    cases = {}
    for co, cut in CASES.items():
        r = d[(d["company"] == co) & (pd.to_datetime(d["cutoff"]) == pd.Timestamp(cut))]
        cases[co] = {s: bool(r[s].iloc[0]) for s in SIGNALS} if len(r) else None
    out["cases"] = cases
    # combined: all five signals with the model
    x = np.c_[_logit(e["model_raw_2y"]), e[list(SIGNALS)].astype(float).to_numpy()]
    y = e["onset_2y"].astype(bool).to_numpy()
    lr = LogisticRegression(C=1e6, max_iter=1000).fit(x, y)
    out["combined_in_sample_auc"] = round(metrics.auc(lr.decision_function(x), y), 4)
    (B.ROOT / "output/v2/case_signals.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    print(json.dumps(run(), indent=1))
