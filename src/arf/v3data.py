"""v3 frames (SPEC_v3 §2): v2 frames plus gap-filled facts and point-in-time D&A imputation.

At a cutoff (all facts when None):
1. facts known at the cutoff from the original folders (`facts`, `facts_fv`; `facts_h1`) and the gap-fill folders
   (`facts_gap`; `facts_gap_h1`); gap rows are used only where the originals have no row for the same
   (ticker, fiscal_year, field, basis[, period]) — originals are never overwritten;
2. D&A imputation: a report (current basis) with revenue but no D&A value of any basis known at the cutoff gets
   D&A = revenue × the company's latest D&A/revenue ratio from an earlier-published report whose period ended
   ≤ 3 years before (FY and H1 reports pooled); the row is tagged `method = imputed_da`;
3. `halfyear.build_frames_v2` on the result.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from . import features as F
from .halfyear import build_frames_v2

ROOT = Path(__file__).resolve().parents[2]
IMPUTE_LOOKBACK = pd.DateOffset(years=3)
# gap-fill flags marking known mis-reads (interest paid as finance costs; PBT or segment EBIT as EBIT): excluded
GAP_DROP_CHECKS = ("cash_line", "ebit_label")


def _load(root: Path, dirs: tuple[str, ...]) -> pd.DataFrame:
    dirs = tuple(d for d in dirs if (root / "asx" / d).exists() and any((root / "asx" / d).glob("*.csv")))
    return F.load_asx_facts(root, dirs) if dirs else pd.DataFrame()


def merge_gap(orig: pd.DataFrame, gap: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    if gap.empty:
        return orig
    bad = gap["check"].fillna("").str.contains("|".join(GAP_DROP_CHECKS)) if "check" in gap else False
    gap = gap[gap["value"].notna() & ~bad]
    have = orig[orig["value"].notna()].set_index(keys).index
    return pd.concat([orig, gap[~gap.set_index(keys).index.isin(have)]], ignore_index=True)


def impute_da(fy: pd.DataFrame, h1: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Add imputed current-basis D&A rows to FY and H1 facts (see module docstring)."""
    tagged = [f.assign(pkind=p) for f, p in ((fy, "FY"), (h1, "H1")) if len(f)]
    allf = pd.concat(tagged, ignore_index=True)
    allf["report_date"] = pd.to_datetime(allf["report_date"])
    allf["period_end"] = pd.to_datetime(allf["period_end"])
    cur = allf[allf["basis"].eq("current") & allf["value"].notna()]
    keys = ["ticker", "pkind", "fiscal_year"]
    rep = cur.pivot_table(index=keys, columns="field", values="value", aggfunc="first")
    meta = cur.groupby(keys).agg(report_date=("report_date", "max"), period_end=("period_end", "max"))
    rep = rep.reindex(columns=["revenue", "d_and_a"]).join(meta)
    any_da = set(map(tuple, allf.loc[allf["field"].eq("d_and_a") & allf["value"].notna(), keys]
                     .drop_duplicates().to_numpy()))
    src = rep[(rep["d_and_a"].notna()) & (rep["revenue"] > 0)].assign(ratio=lambda x: x["d_and_a"] / x["revenue"])
    src_by = {t: g.sort_values("report_date") for t, g in src.reset_index().groupby("ticker")}
    need = rep[rep["revenue"].notna() & rep["d_and_a"].isna()].reset_index()
    rows = []
    for r in need.itertuples(index=False):
        if (r.ticker, r.pkind, r.fiscal_year) in any_da:
            continue
        s = src_by.get(r.ticker)
        if s is None:
            continue
        s = s[(s["report_date"] < r.report_date) & (s["period_end"] >= r.period_end - IMPUTE_LOOKBACK)]
        if s.empty:
            continue
        rows.append(dict(ticker=r.ticker, fiscal_year=r.fiscal_year, period_end=r.period_end,
                         report_date=r.report_date, basis="current", field="d_and_a",
                         value=float(r.revenue * s["ratio"].iloc[-1]), method="imputed_da", check="imputed",
                         pkind=r.pkind))
    imp = pd.DataFrame(rows)
    out = []
    for f, p in ((fy, "FY"), (h1, "H1")):
        add = imp[imp["pkind"].eq(p)].drop(columns="pkind") if len(imp) else imp
        if p == "H1" and len(add):
            add = add.assign(period="H1")
        out.append(pd.concat([f, add], ignore_index=True) if len(add) else f)
    return out[0], out[1]


def facts_v3(cutoff=None, root: Path = ROOT / "data") -> tuple[pd.DataFrame, pd.DataFrame]:
    fy = _load(root, ("facts", "facts_fv"))
    h1 = _load(root, ("facts_h1",))
    if "period" in h1:
        h1 = h1[h1["period"].fillna("H1").eq("H1")]
    gfy, gh1 = _load(root, ("facts_gap",)), _load(root, ("facts_gap_h1",))
    if "period" in gh1:
        gh1 = gh1[gh1["period"].fillna("H1").eq("H1")]
    if cutoff is not None:
        fy, h1, gfy, gh1 = (F.facts_as_of(x, cutoff) if len(x) else x for x in (fy, h1, gfy, gh1))
    keys = ["ticker", "fiscal_year", "field", "basis"]
    fy, h1 = merge_gap(fy, gfy, keys), merge_gap(h1, gh1, keys)
    return impute_da(fy, h1)


def frames_v3_at(cutoff=None, root: Path | str = ROOT / "data") -> pd.DataFrame:
    root = Path(root)
    fy, h1 = facts_v3(cutoff, root)
    uni = pd.read_csv(root / "universe/universe.csv", dtype={"ticker": str}).set_index("ticker")
    classes = pd.read_csv(root / "universe/covenant_class.csv", dtype={"ticker": str}).set_index("ticker")[
        "covenant_class"]
    ev = F.load_asx_events(root)
    if cutoff is not None:
        ev = None if ev is None else ev[pd.to_datetime(ev["date"]) <= pd.Timestamp(cutoff)]
    fr = build_frames_v2(fy, h1, uni["group"], classes, ev)
    if cutoff is not None:
        fr = fr[pd.to_datetime(fr["available_date"]) <= pd.Timestamp(cutoff)]
    return fr.reset_index(drop=True)
