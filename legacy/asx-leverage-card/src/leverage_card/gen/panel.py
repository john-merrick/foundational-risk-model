"""Company panel for the generative model: half-year driver changes, origin state and macro alignment.

Targets (same half a year earlier, so seasonality cancels):
    g_rev    revenue, log change
    d_margin underlying EBIT margin, change in percentage points of revenue. Generating margin rather than cost
             growth keeps EBIT stable for thin-margin companies (a 1-point revenue/cost mismatch is 25% of a 4%
             margin); operating leverage is carried by the joint distribution of (g_rev, d_margin).
    g_input  reported input-cost line (fuel, raw materials); missing for companies without one
    g_vol    primary volume KPI (data/kpi_catalog.md)
    g_price  primary price / unit-revenue KPI
Changes spanning a structural break are dropped. Missing targets are masked in training.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from ..data import Company, load_company
from .macro import half_features, nominal_end

TARGETS = ["g_rev", "d_margin", "g_input", "g_vol", "g_price"]
STATE = ["ebit_margin", "input_share", "nd_ebitdaal", "capex_to_revenue", "lease_cash_to_revenue"]

# Primary KPIs: list of (kpi id, how). "level": log ratio of the level vs the same half a year earlier;
# "yoy_pct": company-reported year-on-year % growth -> log(1 + pct/100). Several ids under one key are summed
# in log space (e.g. transactions + items per basket = volume). First key with data wins per period.
KPI_MAP: dict[str, dict[str, list[list[tuple[str, str]]]]] = {
    "QAN": {"volume": [[("rpk_m", "level")]], "price": [[("yield_c_per_rpk", "level")], [("unit_revenue_c_per_ask", "level")]]},
    "FLT": {"volume": [[("ttv", "level")]], "price": [[("revenue_margin_pct", "level")]]},
    "ALD": {"volume": [[("sales_volume_total_bl", "level")], [("sales_volume_australia_bl", "level")]],
            "price": [[("lytton_refiner_margin_usd_bbl", "level")], [("fuels_infra_ebit_cpl", "level")]]},
    "BSL": {"volume": [[("despatch_total_kt", "level")], [("despatch_asp_kt", "level")]],
            "price": [[("asp_avg_selling_price", "level")], [("north_star_spread", "level")]]},
    "ORI": {"volume": [[("an_volume_kt", "level")], [("explosives_volume_kt", "level")]], "price": [[("revenue_per_tonne", "level")]]},
    "DOW": {"volume": [[("work_in_hand", "level")]], "price": []},
    "CWY": {"volume": [[("landfill_volume_t", "level")]], "price": []},
    "WES": {"volume": [[("bunnings_store_sales_growth_pct", "yoy_pct")]], "price": []},
    "WOW": {"volume": [[("aus_food_comp_transactions_pct", "yoy_pct"), ("aus_food_items_per_basket_pct", "yoy_pct")]],
            "price": [[("aus_food_avg_item_price_pct", "yoy_pct")]]},
    "JBH": {"volume": [[("jb_au_comp_sales_pct", "yoy_pct")]], "price": []},
    "TLS": {"volume": [[("mobile_postpaid_handheld_services_k", "level")]], "price": [[("mobile_postpaid_handheld_arpu", "level")]]},
    "SHL": {"volume": [[("organic_revenue_growth_pct", "yoy_pct")]], "price": []},
    "TWE": {"volume": [[("volume_m_9l_cases", "level")]], "price": [[("nsr_per_case", "level")]]},
}


def bucket_of(date) -> int:
    """Calendar half index: 2*year + (0 for Jan-Jun, 1 for Jul-Dec)."""
    d = nominal_end(date)
    return 2 * d.year + (1 if d.month > 6 else 0)


def bucket_label(b: int) -> str:
    return f"{b // 2}{'H2' if b % 2 else 'H1'}"


def load_kpis(data_dir: Path, ticker: str) -> pd.DataFrame:
    p = data_dir / f"{ticker}_kpis.csv"
    if not p.exists():
        return pd.DataFrame(columns=["fiscal_year", "period", "kpi", "value"])
    k = pd.read_csv(p)
    k["period"] = k["period"].str.strip().str.upper()
    k["value"] = pd.to_numeric(k["value"], errors="coerce")
    return k


def load_wc(data_dir: Path, ticker: str) -> pd.DataFrame | None:
    p = data_dir / f"{ticker}_wc.csv"
    if not p.exists():
        return None
    w = pd.read_csv(p)
    w["period"] = w["period"].str.strip().str.upper()
    return w


def _kpi_change(kp: pd.DataFrame, fy: int, half: str, spec: list[list[tuple[str, str]]]) -> float:
    for combo in spec:
        total, ok = 0.0, True
        for kpi, how in combo:
            cur = kp.get((fy, half, kpi))
            if how == "yoy_pct":
                if cur is None or not np.isfinite(cur) or cur <= -100:
                    ok = False
                    break
                total += np.log1p(cur / 100.0)
            else:
                prev = kp.get((fy - 1, half, kpi))
                if cur is None or prev is None or not (np.isfinite(cur) and np.isfinite(prev)) or cur <= 0 or prev <= 0:
                    ok = False
                    break
                total += np.log(cur / prev)
        if ok and combo:
            return float(total)
    return float("nan")


@dataclass(frozen=True)
class CompanyPanel:
    rows: pd.DataFrame  # one row per (ticker, half): targets, state, bucket, period_end
    tickers: list[str]
    sectors: list[str]
    companies: dict[str, Company]


def _short_sector(meta: dict) -> str:
    return str(meta.get("sector", "")).split(" (")[0].split(" - ")[0].split("/")[0].strip() or "Other"


def build_company_panel(data_dir: Path, tickers: list[str]) -> CompanyPanel:
    rows = []
    companies = {}
    for t in tickers:
        c = load_company(data_dir, t)
        companies[t] = c
        has_inputs_file = (data_dir / f"{t}_inputs.csv").exists()
        p = c.periods
        halves = p[p["period"].isin(["H1", "H2"])].copy()
        kp_df = load_kpis(data_dir, t)
        kp = {(int(r.fiscal_year), r.period, r.kpi): float(r.value) for r in kp_df.itertuples() if r.period in ("H1", "H2")}
        wc = load_wc(data_dir, t)
        wc_map = {}
        if wc is not None:
            for r in wc.itertuples():
                parts = [getattr(r, f, np.nan) for f in ("trade_receivables", "inventories", "trade_payables")]
                if all(pd.notna(x) for x in parts):
                    wc_map[(int(r.fiscal_year), r.period)] = float(parts[0]) + float(parts[1]) - float(parts[2])
        ttm = c.ttm.set_index("period_end")
        by_key = {(int(r.fiscal_year), r.period): r for r in halves.itertuples()}
        for r in halves.itertuples():
            fy, half = int(r.fiscal_year), r.period
            prev = by_key.get((fy - 1, half))
            inp = r.input_cost if has_inputs_file else 0.0
            other = r.revenue - r.ebit_underlying - (inp if pd.notna(inp) else np.nan)
            out = {"ticker": t, "fiscal_year": fy, "period": half, "period_end": r.period_end,
                   "bucket": bucket_of(r.period_end), "revenue": r.revenue, "ebit": r.ebit_underlying,
                   "input_cost": inp, "other_costs": other}
            for g in TARGETS:
                out[g] = np.nan
            if prev is not None:
                broken = bool(p[(p["period_end"] > prev.period_end) & (p["period_end"] <= r.period_end)]["structural_break"].max() == 1)
                if not broken:
                    p_inp = prev.input_cost if has_inputs_file else 0.0
                    if r.revenue > 0 and prev.revenue > 0:
                        out["g_rev"] = np.log(r.revenue / prev.revenue)
                        out["d_margin"] = r.ebit_underlying / r.revenue - prev.ebit_underlying / prev.revenue
                    if has_inputs_file and pd.notna(inp) and pd.notna(p_inp) and inp > 0 and p_inp > 0:
                        out["g_input"] = np.log(inp / p_inp)
                    spec = KPI_MAP.get(t, {})
                    out["g_vol"] = _kpi_change(kp, fy, half, spec.get("volume", []))
                    out["g_price"] = _kpi_change(kp, fy, half, spec.get("price", []))
            tt = ttm.loc[r.period_end] if r.period_end in ttm.index else None
            if tt is not None:
                rev = tt["revenue"]
                out["ebit_margin"] = tt["ebit_underlying"] / rev
                out["input_share"] = (tt["input_cost"] / rev) if has_inputs_file and pd.notna(tt["input_cost"]) else 0.0
                nd = tt["nd_ebitdaal"]
                out["nd_ebitdaal"] = float(np.clip(nd, -2.0, 6.0)) if pd.notna(nd) else (6.0 if tt["ebitdaal"] <= 0 else np.nan)
                out["capex_to_revenue"] = tt["capex"] / rev
                out["lease_cash_to_revenue"] = tt["lease_cash"] / rev
                w = wc_map.get((fy, half))
                out["wc_to_revenue"] = w / rev if w is not None else np.nan
            rows.append(out)
    df = pd.DataFrame(rows).sort_values(["ticker", "period_end"]).reset_index(drop=True)
    sectors = sorted({_short_sector(companies[t].meta) for t in tickers})
    df["sector"] = df["ticker"].map({t: _short_sector(companies[t].meta) for t in tickers})
    return CompanyPanel(rows=df, tickers=list(tickers), sectors=sectors, companies=companies)


def attach_macro(panel: CompanyPanel, quarterly: pd.DataFrame, transforms: dict[str, str]) -> pd.DataFrame:
    """Macro half features for each row's own half (`m_*`)."""
    feats = pd.DataFrame([half_features(quarterly, transforms, pe) for pe in panel.rows["period_end"]],
                         index=panel.rows.index)
    feats.columns = [f"m_{c}" for c in feats.columns]
    return pd.concat([panel.rows, feats], axis=1)

