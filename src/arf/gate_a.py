"""v2 phase A gate: what the new labels and half-year data change, before any v2 model exists.

1. Stress share of company-years by covenant class under v1 rules vs v2 rules (FY frames, same data) — the
   label side of SPEC_v2 §6 criterion 5, including whether every severe case in the infrastructure/utility classes
   is still labelled as stress before its event.
2. Covenant-test sources: share of v2 tests from company disclosures, class defaults and v1 generic thresholds.
3. The v1 model rescored against v2 labels: v1 walk-forward scores (FY origins) vs onsets recomputed with the v2
   engine on v2 frames (FY + H1), AUC and Brier, with the v1-label result alongside.
4. Half-year coverage: frames by period, and how many v2 origins exist.
Writes `output/v2/gate_a.json` and prints a summary.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from . import engine as v1, engine_v2 as E, halfyear as H, labels_v2 as L, metrics
from . import pipeline as P

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "output/v2"


def run() -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    fr = H.frames_v2_at(None, ROOT / "data")
    cov, dflt = E.load_covenants(ROOT), E.load_defaults(ROOT)
    events = P.events_table()
    cases = P.cases_table()
    fy = fr[fr["period"].eq("FY")].sort_values(["company", "seq"]).reset_index(drop=True)
    prev = fy.set_index(["company", "seq"]).reindex(list(zip(fy["company"], fy["seq"] - 2))).reset_index(drop=True)
    fy["v1"] = v1.breach(fy, prev).to_numpy()
    fy["v2"] = E.breach(fy, cov, dflt, prev).to_numpy()
    fund = lambda flags: flags[[c for c in flags if not c.startswith("ev_")]].any(axis=1).to_numpy()  # noqa: E731
    fy["v1_fund"] = fund(v1.rule_flags(fy, prev))
    fy["v2_fund"] = fund(E.rule_flags(fy, cov, dflt, prev))
    by_class = fy.groupby("covenant_class").agg(n=("v1", "size"), v1_share=("v1", "mean"), v2_share=("v2", "mean"))
    infra = fy["covenant_class"].isin(("infrastructure", "utility"))
    out = {"by_class": by_class.round(4).reset_index().to_dict("records"),
           "infra_utility": dict(n=int(infra.sum()), v1_share=float(fy.loc[infra, "v1"].mean()),
                                 v2_share=float(fy.loc[infra, "v2"].mean()))}
    out["infra_utility"]["ratio"] = out["infra_utility"]["v2_share"] / max(out["infra_utility"]["v1_share"], 1e-9)
    # severe cases in infra/utility: still labelled stress (any frame or event) before the event under v2?
    sev = []
    if cases is not None:
        cls = fr.drop_duplicates("company").set_index("company")["covenant_class"]
        for c in cases.sort_values("event_date").groupby("company").head(1).itertuples():
            if cls.get(c.company) not in ("infrastructure", "utility"):
                continue
            g = fy[(fy["company"] == c.company) & (pd.to_datetime(fy["period_end"]) < pd.Timestamp(c.event_date))]
            sev.append(dict(company=c.company, event_date=str(c.event_date),
                            v1_fundamental_before=bool(g["v1_fund"].any()),
                            v2_fundamental_before=bool(g["v2_fund"].any())))
    out["infra_severe_cases"] = sev
    t = E.tests_for(fy, cov, dflt)
    out["test_sources"] = t["source"].value_counts(normalize=True).round(4).to_dict()
    out["test_sources_by_class"] = (t.assign(cls=fy.loc[t["frame"], "covenant_class"].to_numpy())
                                    .groupby("cls")["source"].value_counts(normalize=True).round(3)
                                    .unstack(fill_value=0).reset_index().to_dict("records"))
    # v1 model vs v2 labels
    lab2 = L.onsets(fr, lambda f, p: E.breach(f, cov, dflt, p), events, cases)
    lab2 = lab2[lab2["period"].eq("FY")]
    s = pd.read_csv(ROOT / "output/backtest/scores.csv", dtype={"company": str})
    m = s.merge(lab2[["company", "fiscal_year", "at_risk", "onset_2y", "complete_2y"]], on=["company", "fiscal_year"],
                suffixes=("_v1", "_v2"))
    res = {}
    for tag in ("v1", "v2"):
        d = m[m[f"at_risk_{tag}"].astype(bool) & m[f"complete_2y_{tag}"].astype(bool)]
        y = d[f"onset_2y_{tag}"].astype(bool).to_numpy()
        res[tag] = dict(n=len(d), onsets=int(y.sum()), base_rate=float(y.mean()),
                        auc_model=metrics.auc(d["model_p_breach_2y"].to_numpy(float), y),
                        auc_scorecard=metrics.auc(d["scorecard_2y"].to_numpy(float), y),
                        auc_leverage=metrics.auc(d["leverage_rank"].to_numpy(float), y),
                        brier_model=metrics.brier(d["model_p_breach_2y"].to_numpy(float), y),
                        base_brier=float(y.mean() * (1 - y.mean())))
    out["v1_model_on_labels"] = res
    out["frames"] = fr.groupby("period").size().to_dict()
    out["h1_with_ttm_revenue"] = int((fr["period"].eq("H1") & fr["rev_assets"].notna()).sum())
    (OUT / "gate_a.json").write_text(json.dumps(out, indent=1, default=float))
    return out


if __name__ == "__main__":
    o = run()
    print(json.dumps({k: o[k] for k in ("by_class", "infra_utility", "test_sources", "v1_model_on_labels", "frames")},
                     indent=1, default=float))
