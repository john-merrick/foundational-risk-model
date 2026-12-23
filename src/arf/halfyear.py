"""Half-yearly frames (SPEC_v2 §5): one frame per company per half-year end.

- FY frame (period ``FY``): as v1 — flows for the fiscal year, balances at the year end.
- H1 frame (period ``H1``): balances at the half-year end; flows on a trailing-twelve-month basis
  TTM = H1(t) + FY(t−1) − H1(t−1), computed only when all three values exist (no annualising). The frame's
  `available_date` is the latest report date among the values used, so nothing is used before it was published.
- Growth and share change compare with the frame one year earlier (same period type).

Inputs are long-format facts (SPEC §4.2 columns): FY facts (`data/asx/facts`, `data/asx/facts_fv`) and H1 facts
(`data/asx/facts_h1`, rows with `period == "H1"`). Output columns: v1 `build_frames` columns plus `period`,
`seq` (2·fiscal_year + 0 for H1 / 1 for FY) and `covenant_class`.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from . import features as F
from .schema import BY_NAME, FIELD_NAMES, fields_for

FLOW_FIELDS = tuple(f for f in FIELD_NAMES if BY_NAME[f].statement in ("income", "cashflow"))
BALANCE_FIELDS = tuple(f for f in FIELD_NAMES if f not in FLOW_FIELDS)
META = ["company", "country", "group", "covenant_class", "fiscal_year", "period", "seq", "period_end",
        "available_date"]


def _wide(facts: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(values, report dates) per (company, fiscal_year) × field from `features._pick`."""
    if facts.empty:
        idx = pd.MultiIndex.from_tuples([], names=["company", "fiscal_year"])
        return pd.DataFrame(index=idx), pd.DataFrame(index=idx)
    f = facts.rename(columns={"ticker": "company"}) if "company" not in facts else facts
    chosen = F._pick(f)
    keys = ["company", "fiscal_year"]
    vals = chosen.pivot(index=keys, columns="field", values="value")
    dates = chosen.pivot(index=keys, columns="field", values="report_date")
    vals["period_end"] = chosen.groupby(keys)["period_end"].max()
    return vals, dates


HALF_DAYS = (165, 200)  # a half-year ends ~6 months after the previous year end and before this one


def aligned_h1(h1_end: pd.Series, fy_end: pd.Series) -> pd.Series:
    """True where the H1 period end sits 165–200 days after FY(t−1)'s end and before FY(t)'s end (each check only
    where that FY exists). Drops quarterlies, mislabelled fiscal years and changes of balance date (SPEC_v2 §8)."""
    e = pd.to_datetime(h1_end)
    co, fy = e.index.get_level_values(0), e.index.get_level_values(1)
    end = pd.to_datetime(fy_end)
    this = end.reindex(pd.MultiIndex.from_arrays([co, fy])).to_numpy()
    prev = end.reindex(pd.MultiIndex.from_arrays([co, fy - 1])).to_numpy()
    lo, hi = HALF_DAYS
    after = (e.to_numpy() - prev) / np.timedelta64(1, "D")
    before = (this - e.to_numpy()) / np.timedelta64(1, "D")
    ok_after = np.isnan(after) | ((after >= lo) & (after <= hi))
    ok_before = np.isnan(before) | ((before >= lo) & (before <= hi))
    return pd.Series(ok_after & ok_before, index=e.index)


def build_frames_v2(fy_facts: pd.DataFrame, h1_facts: pd.DataFrame, groups: pd.Series, classes: pd.Series,
                    events: pd.DataFrame | None = None, country: str = "AU") -> pd.DataFrame:
    if "period" in h1_facts:
        h1_facts = h1_facts[h1_facts["period"].eq("H1")]
    fy, fy_d = _wide(fy_facts)
    h1, h1_d = _wide(h1_facts)
    fields = [c for c in FIELD_NAMES if c in fy.columns or c in h1.columns]
    fy = fy.reindex(columns=fields + ["period_end"])
    h1 = h1.reindex(columns=fields + ["period_end"])
    fy_d = fy_d.reindex(columns=fields)
    h1_d = h1_d.reindex(columns=fields)
    keep = aligned_h1(h1["period_end"], fy["period_end"])
    h1, h1_d = h1[keep], h1_d[keep]

    rows = []
    # FY frames
    w = fy[fields].copy()
    w["period_end"] = fy["period_end"]
    w["available_date"] = fy_d.max(axis=1)
    w["period"] = "FY"
    rows.append(w)
    # H1 frames
    if len(h1):
        prev_key = pd.MultiIndex.from_arrays([h1.index.get_level_values(0), h1.index.get_level_values(1) - 1])
        fy_prev, fy_prev_d = fy.reindex(prev_key)[fields], fy_d.reindex(prev_key)
        h1_prev, h1_prev_d = h1.reindex(prev_key)[fields], h1_d.reindex(prev_key)
        for t in (fy_prev, fy_prev_d, h1_prev, h1_prev_d):
            t.index = h1.index
        wh = pd.DataFrame(index=h1.index)
        flows = [c for c in fields if c in FLOW_FIELDS]
        bals = [c for c in fields if c not in FLOW_FIELDS]
        ttm = h1[flows] + fy_prev[flows] - h1_prev[flows]
        wh[flows] = ttm
        wh[bals] = h1[bals]
        used = pd.concat([h1_d[flows].where(ttm.notna()), fy_prev_d[flows].where(ttm.notna()),
                          h1_prev_d[flows].where(ttm.notna()), h1_d[bals]], axis=1)
        wh["available_date"] = used.max(axis=1)
        wh["period_end"] = h1["period_end"]
        wh["period"] = "H1"
        rows.append(wh)
    w = pd.concat(rows).reset_index()
    w = w[w["available_date"].notna()]
    w["seq"] = 2 * w["fiscal_year"].astype(int) + np.where(w["period"].eq("FY"), 1, 0)
    w["group"] = w["company"].map(groups).fillna("nonfin")
    w["covenant_class"] = w["company"].map(classes)
    w["country"] = country
    for grp in w["group"].unique():
        allowed = {f.name for f in fields_for(grp)}
        drop = [c for c in fields if c not in allowed]
        w.loc[w["group"].eq(grp), drop] = np.nan
    w = w.sort_values(["company", "seq"]).reset_index(drop=True)
    # previous frame one year earlier, same period type
    key = w.set_index(["company", "seq"])
    prev = key.reindex(list(zip(w["company"], w["seq"] - 2)))[fields].reset_index(drop=True)
    feats = F.compute_features(w, prev, w["country"])
    out = w[[c for c in META if c in w]].copy()
    out["size_bucket"] = F.size_buckets(out.assign(fiscal_year=out["seq"]), w["total_assets"])
    out = pd.concat([out, feats, F.event_flags(out, events)], axis=1)
    return out.reset_index(drop=True)


def frames_v2_at(cutoff=None, root: Path | str = "data") -> pd.DataFrame:
    """ASX v2 frames from facts as known at `cutoff` (all when None)."""
    root = Path(root)
    fy = F.load_asx_facts(root, ("facts", "facts_fv")) if (root / "asx/facts_fv").exists() else F.load_asx_facts(root)
    h1 = F.load_asx_facts(root, ("facts_h1",)) if (root / "asx/facts_h1").exists() and any(
        (root / "asx/facts_h1").glob("*.csv")) else fy.iloc[0:0]
    uni = pd.read_csv(root / "universe/universe.csv", dtype={"ticker": str}).set_index("ticker")
    cls_path = root / "universe/covenant_class.csv"
    classes = (pd.read_csv(cls_path, dtype={"ticker": str}).set_index("ticker")["covenant_class"]
               if cls_path.exists() else pd.Series(dtype=str))
    ev = F.load_asx_events(root)
    if cutoff is not None:
        fy, h1 = F.facts_as_of(fy, cutoff), F.facts_as_of(h1, cutoff)
        ev = None if ev is None else ev[pd.to_datetime(ev["date"]) <= pd.Timestamp(cutoff)]
    fr = build_frames_v2(fy, h1, uni["group"], classes, ev)
    if cutoff is not None:
        fr = fr[pd.to_datetime(fr["available_date"]) <= pd.Timestamp(cutoff)]
    return fr.reset_index(drop=True)
