"""Point-in-time diagnostics for the structural risk score.

At each origin half B (scored `report_lag_days` after B ends) every company is viewed as it stood after its last
report in B, the market series and the macro panel (scenario weights, stress quarters) are cut to what was
published by then, and the score is computed (`model.score_company`). Between results the score is recomputed
at each month-end with the market and macro data published by then (company figures unchanged).

Outcomes per company-origin, from today's data:
  * onset of headline distress by 6 / 12 / 24 months (`gen.reliability._realized`);
  * environment test: realised largest fall in TTM revenue over the next four halves vs the predicted
    distribution (windows with a structural break are flagged);
  * operating-leverage test: TTM EBIT one year later predicted from the actual revenue change with the
    downside elasticity, vs constant margin and vs the sector-pool elasticity (only revenue falls count).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from ..config import DEFAULT
from ..data import Company, as_of_period, available_tickers, load_company
from ..gen.macro import build_panel, load_catalog
from ..gen.panel import _short_sector, bucket_label, bucket_of
from ..gen.reliability import _origin_date, _realized, distress_flags, onset_dates
from ..gen.scenarios import stress_quarters, weights
from .margin import combine, gm_changes, gm_history, load_spread_library, margin_scores, pooled_gm_scale
from .model import (BETA_PRIOR_OBS, HORIZONS, downside_eps, library_catalog, load_costs, load_library, load_market_map,
                    market_ttm, score_company, single_cost_base, structural_eps, breakeven, VARIABILITY)


VARIABILITY_ALTERNATIVES = {  # employee and other costs less / more variable than the headline 0.5
    "flexible": {**VARIABILITY, "employee": 0.7, "other": 0.7},
    "rigid": {**VARIABILITY, "employee": 0.3, "other": 0.3},
}


def view_at(c: Company, B: int) -> Company | None:
    """The company after its last report in half B (None if it has not reported in B or B-1, or has no TTM)."""
    ends = c.periods["period_end"]
    ok = ends[[bucket_of(d) <= B for d in ends]]
    if not len(ok) or bucket_of(ok.max()) < B - 1:
        return None
    v = as_of_period(c, ok.max())
    if not len(v.ttm) or v.ttm["period_end"].iloc[-1] != ok.max():
        return None
    return v


def _pools(t: str, comps: dict[str, Company], sector_of: dict[str, str]):
    others = [u for u in comps if u != t]
    pool = pd.concat([comps[u].obs for u in others if sector_of[u] == sector_of[t]] + [comps[t].obs.iloc[:0]])
    allc = pd.concat([comps[u].obs for u in others] + [comps[t].obs.iloc[:0]])
    return pool, allc


def eps_inputs(t: str, comps: dict[str, Company], sector_of: dict[str, str], costs: dict | None = None) -> dict:
    struct = structural_eps((costs or {}).get(t), comps[t].latest["period_end"])
    return downside_eps(comps[t].obs, *_pools(t, comps, sector_of), struct)


def _breaks(c: Company, start, end) -> bool:
    p = c.periods
    return bool(p.loc[(p["period_end"] > start) & (p["period_end"] <= end), "structural_break"].max() == 1)


def realized_structural(c: Company, p0: pd.Timestamp, eps: float, eps_pool: float, eps_struct: float = np.nan) -> dict:
    t = c.ttm.set_index("period_end").sort_index()
    if p0 not in t.index:
        return {}
    r0, e0 = t.loc[p0, "revenue"], t.loc[p0, "ebit_underlying"]
    after = t[(t.index > p0) & (t.index <= p0 + pd.Timedelta(days=740))].iloc[:4]
    out = {}
    if len(after) >= 4 or (len(after) and after.index[-1] >= p0 + pd.Timedelta(days=700)):
        out["realized_drawdown_24m"] = float(max(0.0, (1 - after["revenue"] / r0).max()))
        out["drawdown_break"] = _breaks(c, p0, after.index[-1])
    one = t[(t.index >= p0 + pd.Timedelta(days=350)) & (t.index <= p0 + pd.Timedelta(days=380))]
    if len(one) and r0 > 0:
        r1, e1 = one["revenue"].iloc[0], one["ebit_underlying"].iloc[0]
        g = r1 / r0
        c0 = r0 - e0

        def pred(e):
            return r1 - c0 * g ** e

        out.update({"rev_change_1y": float(g - 1), "ebit_change_1y_actual": float((e1 - e0) / r0),
                    "dol_err_model": float((pred(eps) - e1) / r0), "dol_err_pool": float((pred(eps_pool) - e1) / r0),
                    "dol_err_struct": float((pred(eps_struct) - e1) / r0) if np.isfinite(eps_struct) else np.nan,
                    "dol_err_const_margin": float((e0 * g - e1) / r0), "dol_break": _breaks(c, p0, one.index[0])})
    return out


def _library(lib_path, macro_dir, tails_dir, catalog, as_of):
    return None if lib_path is None else load_library(lib_path, {"macro": macro_dir, "tails": tails_dir}, catalog, as_of)


def _spreads(lib_path, macro_dir, tails_dir, catalog, as_of):
    if lib_path is None:
        return None
    return load_spread_library(lib_path.parent / "spreads.csv", {"macro": macro_dir, "tails": tails_dir}, catalog, as_of)


def _costs_asof(costs: dict, t: str, c: Company):
    df = costs.get(t)
    return None if df is None else df[df["period_end"] <= c.latest["period_end"]]


def _margin_all(comps: dict, costs: dict, slib, a) -> dict:
    """Margin-channel results for every company at one date (pooled gm scale across companies)."""
    cs = {t: _costs_asof(costs, t, c) for t, c in comps.items()}
    pooled = pooled_gm_scale([gm_history(c, cs[t]) for t, c in comps.items()])
    return {t: margin_scores(c, cs[t], slib, pooled, a) for t, c in comps.items()}


def realized_margin(c_full: Company, costs: pd.DataFrame | None, p0: pd.Timestamp) -> dict:
    """Largest relative gross-margin fall over the two fiscal years after the last one reported by p0."""
    h = gm_history(c_full, costs)
    if not len(h):
        return {}
    fy_end = c_full.history.set_index("fiscal_year")["period_end"]
    done = h[h["fiscal_year"].map(fy_end) <= p0]
    if not len(done):
        return {}
    fy0 = int(done["fiscal_year"].max())
    g = h.set_index("fiscal_year")["gm"]
    nxt = [g.get(fy0 + 1), g.get(fy0 + 2)]
    if any(v is None or not np.isfinite(v) for v in nxt):
        return {}
    brk = bool(h.set_index("fiscal_year").loc[[fy0 + 1, fy0 + 2], "brk"].max())
    return {"realized_margin_fall_24m": float(max(0.0, 1 - min(nxt) / g[fy0])), "margin_break": brk}


def point_in_time(data_dir: Path, macro_dir: Path, map_path: Path, origins: list[int], report_lag_days: int = 60,
                  verbose: bool = True, tails_dir: Path | None = None, lib_path: Path | None = None,
                  beta_prior_obs: float = BETA_PRIOR_OBS) -> dict[str, pd.DataFrame]:
    """`lib_path` None: no tail library (own market history only)."""
    a = DEFAULT
    mmap = load_market_map(map_path)
    tickers = [t for t in available_tickers(data_dir) if t in mmap]
    full = {t: load_company(data_dir, t) for t in tickers}
    sector_of = {t: _short_sector(full[t].meta) for t in tickers}
    costs = {t: load_costs(data_dir, t) for t in tickers}
    catalog = library_catalog(macro_dir, tails_dir) if tails_dir is not None else load_catalog(macro_dir)
    kw = {"beta_prior_obs": beta_prior_obs}
    rows, monthly, scen = [], [], []
    for B in origins:
        as_of = _origin_date(B, report_lag_days)
        panel = build_panel(macro_dir, as_of=as_of)
        w = weights(panel.data)
        lib = _library(lib_path, macro_dir, tails_dir, catalog, as_of)
        scen.append({"origin": bucket_label(B), "as_of": as_of.date().isoformat(),
                     **{f"w_{k}": v["weight"] for k, v in w.items()}, **{f"state_{k}": v["state"] for k, v in w.items()}})
        comps = {t: v for t in tickers if (v := view_at(full[t], B)) is not None}
        marg = _margin_all(comps, costs, _spreads(lib_path, macro_dir, tails_dir, catalog, as_of), a)  # reused monthly
        next_as_of = _origin_date(B + 1, report_lag_days)
        for t, c in comps.items():
            eps_info = eps_inputs(t, comps, sector_of, costs)
            ttm = market_ttm(macro_dir, mmap[t], catalog, as_of)
            s = score_company(c, ttm, eps_info, panel.data, stress_quarters(panel.data), w, a, lib, mmap[t].group, **kw)
            comb = combine(s, marg[t])
            lat = c.latest
            p0 = pd.Timestamp(lat["period_end"])
            now = bool(distress_flags(c.ttm.iloc[[-1]], a).iloc[0])
            nd, al = lat["nd_ebitdaal"], lat["ebitdaal"]
            base = single_cost_base(lat, c.meta, a)
            row = {"origin": bucket_label(B), "origin_bucket": B, "as_of": as_of.date().isoformat(), "ticker": t,
                   "sector": sector_of[t], "origin_period_end": p0.date().isoformat(), "market_series": ";".join(mmap[t].series),
                   "revenue": float(lat["revenue"]), "ebit_margin": float(lat["ebit_margin"]),
                   "fixed_cost_share": float(1 - s["eps"]),
                   "bank_leverage": float(np.clip(nd, -5, 20)) if pd.notna(nd) and al > 0 else (20.0 if al <= 0 else np.nan),
                   "bank_cover": float(np.clip(lat["icr_bank"], -50, 100)) if pd.notna(lat["icr_bank"]) else np.nan,
                   "interest_share_of_ebitda": float(base.interest / base.ebitda) if base.ebitda > 0 else np.nan,
                   "in_breach_at_origin": now, **s, **marg[t], **comb,
                   "risk_score": comb.get("ttc_24m", np.nan), **{f"p_onset_{k}": comb.get(f"ttc_{k}", np.nan) for k in HORIZONS},
                   **_realized(full[t], p0, a), **realized_structural(full[t], p0, s["eps"], s["eps_pool"], s.get("eps_struct", np.nan)),
                   **realized_margin(full[t], costs.get(t), p0)}
            rows.append(row)
            monthly.append({"date": as_of.date().isoformat(), "origin": bucket_label(B), "ticker": t,
                            "ttc_24m": row["risk_score"], "cur_24m": comb.get("cur_24m", np.nan), "rstar": s["rstar"],
                            "dtd": comb.get("dtd", np.nan), "in_distress_now": now})
        d = as_of + pd.offsets.MonthEnd(1)
        while d < next_as_of:
            pm = build_panel(macro_dir, as_of=d)
            wm, sq = weights(pm.data), stress_quarters(pm.data)
            libm = _library(lib_path, macro_dir, tails_dir, catalog, d)
            for t, c in comps.items():
                eps_info = eps_inputs(t, comps, sector_of, costs)
                sm = score_company(c, market_ttm(macro_dir, mmap[t], catalog, d), eps_info, pm.data, sq, wm, a, libm,
                                   mmap[t].group, **kw)
                cm = combine(sm, marg[t])
                monthly.append({"date": d.date().isoformat(), "origin": bucket_label(B), "ticker": t,
                                "ttc_24m": cm.get("ttc_24m", np.nan), "cur_24m": cm.get("cur_24m", np.nan),
                                "rstar": sm["rstar"], "dtd": cm.get("dtd", np.nan),
                                "in_distress_now": bool(distress_flags(c.ttm.iloc[[-1]], a).iloc[0])})
            d = d + pd.offsets.MonthEnd(1)
        if verbose:
            r = [x for x in rows if x["origin_bucket"] == B]
            print(f"{bucket_label(B)}: {len(r)} companies, mean TTC {np.nanmean([x['risk_score'] for x in r]):.2f}, "
                  f"mean current {np.nanmean([x.get('cur_24m', np.nan) for x in r]):.2f}, "
                  f"scenario weight {sum(v['weight'] for v in w.values()):.2f}", flush=True)
    onsets = onset_dates(full, a)
    return {"diagnostics": pd.DataFrame(rows), "monthly": pd.DataFrame(monthly), "scenarios": pd.DataFrame(scen),
            "onsets": onsets}


def current(data_dir: Path, macro_dir: Path, map_path: Path, as_of: pd.Timestamp, tails_dir: Path, lib_path: Path) -> pd.DataFrame:
    """Scores today: latest reported figures, market, macro and library data published by `as_of`."""
    a = DEFAULT
    mmap = load_market_map(map_path)
    tickers = [t for t in available_tickers(data_dir) if t in mmap]
    comps = {t: load_company(data_dir, t) for t in tickers}
    sector_of = {t: _short_sector(comps[t].meta) for t in tickers}
    costs = {t: load_costs(data_dir, t) for t in tickers}
    catalog = library_catalog(macro_dir, tails_dir)
    panel = build_panel(macro_dir, as_of=as_of)
    w, sq = weights(panel.data), stress_quarters(panel.data)
    lib = _library(lib_path, macro_dir, tails_dir, catalog, as_of)
    marg = _margin_all(comps, costs, _spreads(lib_path, macro_dir, tails_dir, catalog, as_of), a)
    rows = []
    for t, c in comps.items():
        s = score_company(c, market_ttm(macro_dir, mmap[t], catalog, as_of), eps_inputs(t, comps, sector_of, costs), panel.data, sq, w, a,
                          lib, mmap[t].group)
        lat = c.latest
        nd, al = lat["nd_ebitdaal"], lat["ebitdaal"]
        alt = {}
        for tag, v in VARIABILITY_ALTERNATIVES.items():  # sensitivity of R* to the assumed variability of costs
            st = structural_eps(costs.get(t), lat["period_end"], v)
            if st:
                e = downside_eps(c.obs, *_pools(t, comps, sector_of), st)
                alt[f"eps_{tag}"] = e["eps"]
                alt[f"rstar_{tag}"] = breakeven(single_cost_base(lat, c.meta, a), e["eps"], a)["rstar"]
        rows.append({"ticker": t, "sector": sector_of[t], "period_end": pd.Timestamp(lat["period_end"]).date().isoformat(),
                     "in_distress_now": bool(distress_flags(c.ttm.iloc[[-1]], a).iloc[0]),
                     "bank_leverage": float(nd) if pd.notna(nd) and al > 0 else np.inf,
                     "bank_cover": float(lat["icr_bank"]), "ebit_margin": float(lat["ebit_margin"]),
                     "market_series": ";".join(mmap[t].series), **s, **marg[t], **combine(s, marg[t]), **alt})
    out = pd.DataFrame(rows)
    for k, v in weights(panel.data).items():
        out[f"w_{k}"] = v["weight"]
    return out.sort_values("ttc_24m", ascending=False)
