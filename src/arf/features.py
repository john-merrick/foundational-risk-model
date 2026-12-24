"""Company-year frames and SPEC §5.2 features from long-format facts (SPEC §4.2 columns).

One row per (company, fiscal_year). Inputs are the extracted facts (`data/asx/facts/*.csv`, `data/sec/facts.parquet`);
every feature is a documented formula of extracted values, otherwise NaN (never imputed from other companies).

Value selection (point-in-time): for each (company, fiscal_year, field) the `current` value from the report for that
year is used (earliest report_date if several). A field missing there is filled from the `comparative` column of the
next annual report only (report_date ≤ period_end + COMPARATIVE_WINDOW_DAYS; later restatements are not used); the
frame's `available_date` is then the latest report_date among all values
used. Callers who need the state of knowledge at a date `d` pass `facts_as_of(facts, d)` so later comparatives can
never enter (and frames keep their own report date). `fiscal_year`/`period_end` of a comparative row are those of the
period the value relates to.

Derived quantities (all in reporting-currency millions before ratioing; ratios are unit-free so no FX is needed):
- Statutory EBIT = reported `ebit`; else profit_before_tax + finance_costs − finance_income − share_of_associates
  (finance_income and share_of_associates count as nil when not presented; PBT and finance_costs required).
- EBIT = statutory EBIT + impairment_expense (nil when not presented): lender covenants measure earnings before
  non-cash impairments, so a write-down year is not read as an earnings collapse.
- EBITDA = EBIT + d_and_a.
- Borrowings = borrowings_current + borrowings_noncurrent (excl. leases; a missing side counts as nil when the other is
  presented; both missing → unknown). Net debt (bank basis) = borrowings − cash.
- Bank-basis EBITDA = EBITDA − lease_principal_paid − lease_interest for non-US reporters with post-AASB 16 / IFRS 16
  leases on balance sheet (right_of_use_assets > 0) and lease principal disclosed (lease_interest nil if not
  disclosed). US GAAP (ASC 842) keeps operating-lease cost inside operating expenses, so no adjustment for US filers.
- Net finance costs = finance_costs − finance_income (finance_income nil if not presented).
- Operating costs = revenue − EBITDA (cash operating cost base for cost shares).

Features (NaN when an input is missing or a denominator is not positive, unless stated):
  rev_growth       log(revenue_t / revenue_{t-1}), consecutive fiscal years, both > 0
  ebitda_margin    EBITDA / revenue
  ebit_margin      EBIT / revenue
  da_rev           d_and_a / revenue
  capex_rev        (capex_ppe + capex_intangibles) / revenue (one side may be absent = nil, not both)
  cfo_rev          cfo / revenue
  cash_conversion  cfo / EBITDA (EBITDA > 0)
  nd_ebitda        net debt / bank-basis EBITDA; NaN when (bank-basis) EBITDA ≤ 0
  interest_cover   EBIT / net finance costs; = COVER_CAP (100) when net finance costs ≤ 0; capped at COVER_CAP
  liab_assets      total_liabilities / total_assets
  equity_assets    total_equity / total_assets
  cash_assets      cash / total_assets
  lease_assets     (lease_liabilities_current + lease_liabilities_noncurrent) / total_assets
  gearing          net debt / total_assets
  div_rev          dividends_paid / revenue
  employee_share   employee_expense / operating costs
  materials_share  (materials_expense, else cost_of_sales) / operating costs
  intang_assets    intangibles / total_assets
  share_change     log(shares_on_issue_t / shares_on_issue_{t-1}), consecutive years
  roa              npat / total_assets
  rev_assets       revenue / total_assets
  nii_assets       net_interest_income / total_assets (banks)
  credit_imp_loans credit_impairment_expense / loans_advances (banks)
  loans_deposits   loans_advances / deposits (banks)
  st_debt_share    borrowings_current / borrowings (v3)
  st_debt_liquidity borrowings_current / (cash + max(cfo, 0)), capped at 10; 0 without current borrowings (v3)
Benchmark-only ratios (not tokenised): wc_assets (total_current_assets − total_current_liabilities)/total_assets,
re_assets retained_earnings/total_assets, ebit_assets EBIT/total_assets, equity_liab total_equity/total_liabilities.

Fields outside `arf.schema.fields_for(group)` are ignored for that company.
Header: `size_bucket` = quintile (0–4) of total_assets within (country, fiscal_year) over the frames supplied
(percentile rank, no FX: comparisons are within one country); −1 when total_assets is missing.
Events: `ev_<type>` = 1 if an event of that type was announced in (period_end − 1 year, period_end], else 0; NaN for
every frame when no event data is supplied (SEC pretraining).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .schema import EVENT_TYPES, FIELD_NAMES, fields_for

COVER_CAP = 100.0
COMPARATIVE_WINDOW_DAYS = 550  # next annual report (≈ 12 months + lodgement lag)
N_SIZE_BUCKETS = 5
META_COLUMNS = ("company", "country", "group", "fiscal_year", "period_end", "available_date", "size_bucket")
TOKEN_FEATURES = (
    "rev_growth", "ebitda_margin", "ebit_margin", "da_rev", "capex_rev", "cfo_rev", "cash_conversion", "nd_ebitda",
    "interest_cover", "liab_assets", "equity_assets", "cash_assets", "lease_assets", "gearing", "div_rev",
    "employee_share", "materials_share", "intang_assets", "share_change", "roa", "rev_assets", "nii_assets",
    "credit_imp_loans", "loans_deposits", "st_debt_share", "st_debt_liquidity",
)
EXTRA_FEATURES = ("wc_assets", "re_assets", "ebit_assets", "equity_liab")
FEATURES = TOKEN_FEATURES + EXTRA_FEATURES
EVENT_COLUMNS = tuple(f"ev_{e}" for e in EVENT_TYPES)
# Extraction check flags that make a fact unusable (value not found on the cited page, unit error, unparseable).
# Other flags (cmp_diff restated comparative, label, npat_pbt_tax, missing) keep the value.
DROP_CHECKS = ("prov", "x1000", "unparsed")


def facts_as_of(facts: pd.DataFrame, as_of) -> pd.DataFrame:
    """Facts public by `as_of` (report_date ≤ as_of)."""
    return facts[pd.to_datetime(facts["report_date"]) <= pd.Timestamp(as_of)]


def _pick(facts: pd.DataFrame) -> pd.DataFrame:
    """Chosen value per (company, fiscal_year, field): current first, else the next annual report's comparative."""
    f = facts.loc[facts["field"].isin(FIELD_NAMES) & facts["value"].notna(),
                  ["company", "fiscal_year", "period_end", "report_date", "basis", "field", "value"]].copy()
    f["value"] = f["value"].astype(float)
    f["report_date"] = pd.to_datetime(f["report_date"])
    f["period_end"] = pd.to_datetime(f["period_end"])
    f["fiscal_year"] = f["fiscal_year"].astype(int)
    f["_rank"] = np.where(f["basis"].eq("current"), 0, 1)
    nxt = f["report_date"] <= f["period_end"] + pd.Timedelta(days=COMPARATIVE_WINDOW_DAYS)
    f = f[f["_rank"].eq(0) | nxt].sort_values(["_rank", "report_date"], kind="stable")
    return f.drop_duplicates(["company", "fiscal_year", "field"], keep="first")


def _ratio(num: pd.Series, den: pd.Series) -> pd.Series:
    return (num / den).where(den > 0)


def _sum_parts(a: pd.Series, b: pd.Series) -> pd.Series:
    """a + b where a missing side is nil, NaN when both are missing."""
    return a.fillna(0.0).add(b.fillna(0.0)).where(a.notna() | b.notna())


def compute_features(w: pd.DataFrame, prev: pd.DataFrame, country: pd.Series) -> pd.DataFrame:
    """Features from a wide field table `w` (one row per frame), `prev` = previous fiscal year's wide row aligned on
    the same index (NaN where not consecutive), `country` per row. Pure function; formulas in the module docstring."""
    g = lambda c: w[c] if c in w else pd.Series(np.nan, index=w.index)  # noqa: E731
    p = lambda c: prev[c] if c in prev else pd.Series(np.nan, index=w.index)  # noqa: E731
    rev, ta = g("revenue"), g("total_assets")
    fin_inc = g("finance_income").fillna(0.0)
    assoc = g("share_of_associates").fillna(0.0)
    ebit = (g("ebit").combine_first(g("profit_before_tax") + g("finance_costs") - fin_inc - assoc)
            + g("impairment_expense").fillna(0.0))
    ebitda = ebit + g("d_and_a")
    borrowings = _sum_parts(g("borrowings_current"), g("borrowings_noncurrent"))
    net_debt = borrowings - g("cash")
    lease_adj = (country.ne("US") & (g("right_of_use_assets") > 0) & g("lease_principal_paid").notna())
    ebitda_bank = ebitda - (g("lease_principal_paid").fillna(0.0) + g("lease_interest").fillna(0.0)).where(lease_adj, 0.0)
    net_fin = g("finance_costs") - fin_inc
    op_costs = rev - ebitda
    out = pd.DataFrame(index=w.index)
    prev_rev = p("revenue")
    out["rev_growth"] = np.log((rev / prev_rev).where((rev > 0) & (prev_rev > 0)))
    out["ebitda_margin"] = _ratio(ebitda, rev)
    out["ebit_margin"] = _ratio(ebit, rev)
    out["da_rev"] = _ratio(g("d_and_a"), rev)
    out["capex_rev"] = _ratio(_sum_parts(g("capex_ppe"), g("capex_intangibles")), rev)
    out["cfo_rev"] = _ratio(g("cfo"), rev)
    out["cash_conversion"] = _ratio(g("cfo"), ebitda)
    out["nd_ebitda"] = _ratio(net_debt, ebitda_bank)
    cover = (ebit / net_fin.where(net_fin > 0)).where(~(net_fin <= 0), COVER_CAP)
    out["interest_cover"] = cover.clip(upper=COVER_CAP)
    out["liab_assets"] = _ratio(g("total_liabilities"), ta)
    out["equity_assets"] = _ratio(g("total_equity"), ta)
    out["cash_assets"] = _ratio(g("cash"), ta)
    out["lease_assets"] = _ratio(_sum_parts(g("lease_liabilities_current"), g("lease_liabilities_noncurrent")), ta)
    out["gearing"] = _ratio(net_debt, ta)
    out["div_rev"] = _ratio(g("dividends_paid"), rev)
    out["employee_share"] = _ratio(g("employee_expense"), op_costs)
    out["materials_share"] = _ratio(g("materials_expense").combine_first(g("cost_of_sales")), op_costs)
    out["intang_assets"] = _ratio(g("intangibles"), ta)
    sh, psh = g("shares_on_issue"), p("shares_on_issue")
    out["share_change"] = np.log((sh / psh).where((sh > 0) & (psh > 0)))
    out["roa"] = _ratio(g("npat"), ta)
    out["rev_assets"] = _ratio(rev, ta)
    out["nii_assets"] = _ratio(g("net_interest_income"), ta)
    out["credit_imp_loans"] = _ratio(g("credit_impairment_expense"), g("loans_advances"))
    out["loans_deposits"] = _ratio(g("loans_advances"), g("deposits"))
    out["wc_assets"] = _ratio(g("total_current_assets") - g("total_current_liabilities"), ta)
    out["re_assets"] = _ratio(g("retained_earnings"), ta)
    out["ebit_assets"] = _ratio(ebit, ta)
    out["equity_liab"] = _ratio(g("total_equity"), g("total_liabilities"))
    # v2 covenant ratios (SPEC_v2 §4; not tokenised). Cover ratios: EBITDA or EBIT over net finance costs, capped,
    # = COVER_CAP when net finance costs ≤ 0. Ex-fair-value: EBIT/EBITDA less net fair-value gains in profit.
    capped = lambda num: (num / net_fin.where(net_fin > 0)).where(~(net_fin <= 0), COVER_CAP).clip(upper=COVER_CAP)  # noqa: E731
    fv = g("fair_value_gain")
    out["ebitda_interest"] = capped(ebitda)
    out["ebit_interest_ex_fv"] = capped(ebit - fv).where(fv.notna())
    out["ebitda_interest_ex_fv"] = capped(ebitda - fv).where(fv.notna())
    out["gross_debt_ebitda"] = _ratio(borrowings, ebitda_bank)
    out["gross_debt_assets"] = _ratio(borrowings, ta)
    out["nd_nd_equity"] = _ratio(net_debt, net_debt + g("total_equity"))
    out["gross_debt_debt_equity"] = _ratio(borrowings, borrowings + g("total_equity"))
    out["has_net_debt"] = (net_debt > 0).astype(float).where(net_debt.notna())
    # v3 debt maturity (SPEC_v3 §4): share of borrowings due within a year, and that debt over liquidity.
    cur = g("borrowings_current")
    out["st_debt_share"] = _ratio(cur.fillna(0.0).where(borrowings.notna()), borrowings.where(borrowings > 0))
    liquidity = g("cash").fillna(0.0) + g("cfo").clip(lower=0).fillna(0.0)
    out["st_debt_liquidity"] = (cur / liquidity.where(liquidity > 0)).clip(upper=10.0).where(
        cur > 0, 0.0).where(cur.notna() | borrowings.notna())
    out["cost_of_debt"] = _ratio(net_fin, borrowings)  # v3 rate pass-through input (not tokenised)
    return out.replace([np.inf, -np.inf], np.nan)


def size_buckets(frames: pd.DataFrame, total_assets: pd.Series) -> pd.Series:
    """Quintile of total assets within (country, fiscal_year); −1 when missing."""
    pct = total_assets.groupby([frames["country"], frames["fiscal_year"]]).rank(pct=True)
    b = np.floor(pct * N_SIZE_BUCKETS - 1e-9).clip(0, N_SIZE_BUCKETS - 1)
    return b.fillna(-1).astype(int)


def event_flags(frames: pd.DataFrame, events: pd.DataFrame | None) -> pd.DataFrame:
    """`ev_<type>` per frame: event announced in (period_end − 1y, period_end]. NaN when `events` is None."""
    out = pd.DataFrame(np.nan if events is None else 0.0, index=frames.index, columns=list(EVENT_COLUMNS))
    if events is None or not len(events):
        return out
    ev = events.rename(columns={"ticker": "company"}) if "company" not in events else events
    ev = ev.assign(date=pd.to_datetime(ev["date"]))
    end = pd.to_datetime(frames["period_end"])
    start = end - pd.DateOffset(years=1)
    by_co = {c: grp for c, grp in ev.groupby("company")}
    for i, (co, s, e) in enumerate(zip(frames["company"], start, end)):
        grp = by_co.get(co)
        if grp is None:
            continue
        hit = grp.loc[(grp["date"] > s) & (grp["date"] <= e), "event_type"].unique()
        for t in hit:
            if t in EVENT_TYPES:
                out.iat[i, EVENT_TYPES.index(t)] = 1.0
    return out


def build_frames(facts: pd.DataFrame, groups=None, events: pd.DataFrame | None = None,
                 country: str | None = None) -> pd.DataFrame:
    """One row per (company, fiscal_year): META_COLUMNS + FEATURES + EVENT_COLUMNS.

    `facts`: SPEC §4.2 columns (`ticker` or `company` identifies the company). `groups`: mapping/Series company → sector
    group, or None to use a `group` column of `facts`. `events`: SPEC §4.3 rows (`ticker`/`company`, `date`,
    `event_type`) or None. `country`: 'AU' or 'US'; default 'US' when facts carry SEC columns (`sic`), else 'AU'.
    """
    facts = facts.rename(columns={"ticker": "company"}) if "company" not in facts else facts
    if country is None:
        country = "US" if "sic" in facts else "AU"
    if groups is None:
        groups = facts.drop_duplicates("company").set_index("company")["group"]
    groups = pd.Series(groups)
    chosen = _pick(facts)
    keys = ["company", "fiscal_year"]
    w = chosen.pivot(index=keys, columns="field", values="value")
    meta = chosen.groupby(keys).agg(period_end=("period_end", "max"), available_date=("report_date", "max"))
    w = w.join(meta).reset_index()
    w["group"] = w["company"].map(groups).fillna("nonfin")
    w["country"] = country
    for grp in w["group"].unique():  # drop fields that do not apply to the group
        allowed = {f.name for f in fields_for(grp)}
        drop = [c for c in FIELD_NAMES if c in w and c not in allowed]
        w.loc[w["group"].eq(grp), drop] = np.nan
    w = w.sort_values(keys).reset_index(drop=True)
    prev = w.groupby("company").shift(1)
    consecutive = (w["fiscal_year"] - prev["fiscal_year"]).eq(1)
    prev = prev.where(consecutive)
    feats = compute_features(w, prev, w["country"])
    out = w[["company", "country", "group", "fiscal_year", "period_end", "available_date"]].copy()
    out["size_bucket"] = size_buckets(out, w["total_assets"] if "total_assets" in w else pd.Series(np.nan, w.index))
    out = pd.concat([out, feats, event_flags(out, events)], axis=1)
    return out.reset_index(drop=True)


def drop_unreliable(facts: pd.DataFrame) -> pd.DataFrame:
    """Facts without a `DROP_CHECKS` flag in their `;`-separated `check` (flags may carry a `:detail` suffix)."""
    flags = facts["check"].fillna("").astype(str).str.split(";")
    bad = flags.map(lambda fl: any(f.strip().split(":")[0] in DROP_CHECKS for f in fl))
    return facts[~bad.to_numpy(bool)]


def load_asx_facts(root="data", dirs: tuple[str, ...] = ("facts",)) -> pd.DataFrame:
    """ASX fact CSVs from `data/asx/<dir>/` for each dir, concatenated, minus rows flagged unreliable
    (`DROP_CHECKS`)."""
    from pathlib import Path
    files = [f for d in dirs for f in sorted(Path(root, "asx", d).glob("*.csv"))]
    facts = pd.concat([pd.read_csv(f, dtype={"ticker": str, "doc_ids_id": str, "page": str, "check": str})
                       for f in files], ignore_index=True)
    return drop_unreliable(facts).reset_index(drop=True)


def load_asx_events(root="data") -> pd.DataFrame | None:
    from pathlib import Path
    files = sorted(Path(root, "asx", "events").glob("*.csv"))
    if not files:
        return None
    return pd.concat([pd.read_csv(f, dtype={"ticker": str, "code": str, "ids_id": str}) for f in files],
                     ignore_index=True)


def load_macro(root="data") -> pd.DataFrame | None:
    """`data/macro/annual.csv` (country, series, period_end, value, available_date) built by `arf.macro`, or None."""
    from pathlib import Path
    p = Path(root, "macro", "annual.csv")
    if not p.exists():
        return None
    m = pd.read_csv(p, parse_dates=["period_end", "available_date"])
    return m.dropna(subset=["value"])


def attach_macro(frames: pd.DataFrame, macro: pd.DataFrame | None, cutoff=None,
                 series: list[str] | None = None) -> pd.DataFrame:
    """Add `m_<series>` columns: the 12-month macro value for the frame's country over the 12 months to the month-end
    of its fiscal `period_end` (the conditions during that fiscal year). Values with available_date > `cutoff` are
    blanked (point-in-time training). `series` fixes the columns (default: all series in `macro`)."""
    out = frames.copy()
    if macro is None:
        for s in series or []:
            out[f"m_{s}"] = np.nan
        return out
    m = macro
    if cutoff is not None:
        m = m[m["available_date"] <= pd.Timestamp(cutoff)]
    names = series if series is not None else sorted(macro["series"].unique())
    m = m[m["series"].isin(names)]
    wide = m.pivot_table(index=["country", "period_end"], columns="series", values="value", aggfunc="last")
    wide = wide.reindex(columns=names)
    wide.columns = [f"m_{s}" for s in wide.columns]
    key = pd.MultiIndex.from_arrays([out["country"], pd.to_datetime(out["period_end"]) + pd.offsets.MonthEnd(0)])
    vals = wide.reindex(key)
    for c in wide.columns:
        out[c] = vals[c].to_numpy()
    return out


def macro_values_by_series(macro: pd.DataFrame | None, cutoff=None) -> dict[str, np.ndarray]:
    """All monthly 12-month values per series (both countries pooled) available by `cutoff`, for fitting macro bins."""
    if macro is None:
        return {}
    m = macro if cutoff is None else macro[macro["available_date"] <= pd.Timestamp(cutoff)]
    return {s: g["value"].to_numpy(float) for s, g in m.groupby("series")}
