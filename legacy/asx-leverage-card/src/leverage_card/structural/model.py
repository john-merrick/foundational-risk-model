"""Structural risk score: financial leverage x operating leverage x the market cycle.

For each company at a reporting date:

1. Operating leverage. Downside cost elasticity eps: how much operating costs (incl. D&A) fall when revenue
   falls, from the company's own year-on-year changes in halves where revenue fell by at least 2% (ratio
   sum(dc*dr)/sum(dr^2), so larger falls count more; smaller falls are dominated by cost noise), blended with the
   elasticity implied by its cost base (latest annual expense note: line shares x VARIABILITY; K_STRUCT
   observations-equivalent), or with its sector's downturns when no expense note exists (K0).
   Downside DOL = (R - eps*C) / EBIT.
2. Financial leverage. Breakeven revenue decline R*: the smallest fall in trailing-twelve-month revenue at
   which, with costs moving by eps and D&A, lease cash, net debt and interest held at today's values, bank
   leverage reaches the covenant (or EBITDAaL <= 0), bank cover falls to the covenant, or EBIT <= 0
   (`metrics.revenue_decline_to_breach`).
3. Environment. Market paths over 2, 4, 6 and 8 quarters from two sources:
   * own market: every historical window of the company's market series (`data/structural/market_map.csv`,
     trailing-four-quarter level, 1990+);
   * tail library: every historical window of many official series (Australia, US, UK; activity series for
     value/volume markets, price series for price markets; `data/tails/library.csv`), each standardised by its
     own median and robust scale per horizon and mapped onto the company's market: median_own + scale_own * z.
     Each library series has equal total weight, so markets can suffer falls they have not had yet.
   Company revenue change after k quarters:  beta * market change + mu * k/4 + (r - mu) * sqrt(k/4)
   beta = revenue sensitivity to its market (OLS on year-on-year changes, structural breaks excluded) shrunk
   towards 1 by information: the sample's squared market deviations vs BETA_PRIOR_OBS typical market years (locked
   rule, set before the frozen test); mu = median residual (own trend vs market);
   r = each past residual (idiosyncratic shocks).

Outputs:
  * through-the-cycle P(revenue drawdown within 6 / 12 / 24 months >= R*) = (1 - LIB_WEIGHT) * own market
    + LIB_WEIGHT * library;
  * current environment: the own-market part reweighted by today's stress-scenario weights (normal windows
    (1 - sum pi), windows starting at each scenario's past episodes pi_s; rate-shock R* with +2.5pp on floating
    debt), library part unchanged;
  * distance to distress: (expected 2-year log revenue change - log(1 - R*)) / 2-year revenue scale, where the
    scale combines beta * the market's robust 2-year scale and the idiosyncratic scale; continuous, so it ranks
    companies that no historical window would breach;
  * severe-but-plausible stress: the 99th percentile 2-year revenue fall of the mixture and the bank ratios at it.
Margin squeezes (gross margin falling with revenue intact) are a second channel in `margin.py`; the headline
score combines both. No company revenue, volume, price or cost drivers are forecast.
"""

from __future__ import annotations

import dataclasses
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from ..config import Assumptions
from ..data import Company
from ..gen.macro import load_catalog, load_series, nominal_end
from ..gen.scenarios import SCENARIOS, episodes
from ..metrics import Elasticities, base_from, dol, revenue_decline_to_breach, shocked_position

STEPS = np.array([2, 4, 6, 8])  # quarters after the reporting date (half-year reporting)
HORIZONS = {"6m": 2, "12m": 4, "24m": 8}
K0 = 3.0  # sector observations-equivalent in the downside elasticity blend
MIN_FALL = -0.02  # log revenue change counted as a downturn observation
EPS_RANGE = (0.0, 1.5)
BETA_RANGE = (0.0, 3.0)
BETA_PRIOR_OBS = 6.0  # typical market years of information in the beta = 1 prior
MIN_SENS_OBS = 3
LIB_WEIGHT = 0.5  # share of the tail library in the through-the-cycle distribution
LAMBDAS = (0.0, 0.25, 0.5, 0.75, 1.0)  # library weights reported for sensitivity
MIN_LIB_WINDOWS = 40  # a library series needs 10 years of windows by the scoring date
LIB_START = "1960-01-01"
RATE_SHOCK = 0.025
DTD_CAP = 50.0


@dataclass(frozen=True)
class MarketSpec:
    ticker: str
    series: tuple[str, ...]
    basis: str
    rationale: str
    caveat: str

    @property
    def group(self) -> str:
        return "price" if self.basis == "price" else "activity"


def load_market_map(path: Path) -> dict[str, MarketSpec]:
    df = pd.read_csv(path).fillna("")
    return {r.ticker: MarketSpec(r.ticker, tuple(s.strip() for s in r.series_ids.split(";")), r.basis, r.rationale, r.caveat)
            for r in df.itertuples()}


# ---------------------------------------------------------------------------------------------------------
# Market levels, windows and the tail library


def ttm_level(parts: list[tuple[Path, str]], catalog: pd.DataFrame, as_of=None) -> pd.Series:
    """Quarterly trailing-four-quarter mean level (components summed) from observations published by `as_of`
    (observation date + release lag). Monthly quarters need all three months."""
    out = []
    for d, sid in parts:
        s = load_series(d, sid)
        if s is None:
            raise FileNotFoundError(f"series {sid} missing in {d}")
        if as_of is not None:
            s = s[s.index + pd.Timedelta(days=int(catalog.loc[sid, "release_lag_days"])) <= pd.Timestamp(as_of)]
        g = s.groupby(s.index.to_period("Q")).agg(["mean", "count"])
        need = 3 if catalog.loc[sid, "frequency"] == "M" else 1
        out.append(g["mean"].where(g["count"] >= need))
    lv = pd.concat(out, axis=1).sum(axis=1, min_count=len(out))
    lv = lv.reindex(pd.period_range(lv.index.min(), lv.index.max(), freq="Q"))
    ttm = lv.rolling(4, min_periods=4).mean()
    ttm.index = ttm.index.to_timestamp(how="end").normalize()
    return ttm.dropna()


def market_ttm(macro_dir: Path, spec: MarketSpec, catalog: pd.DataFrame, as_of=None) -> pd.Series:
    return ttm_level([(macro_dir, sid) for sid in spec.series], catalog, as_of)


def market_windows(ttm: pd.Series) -> pd.DataFrame:
    """Log change of the level from each start quarter to 2, 4, 6, 8 quarters later (complete only)."""
    lv = np.log(ttm.where(ttm > 0))
    return pd.DataFrame({k: lv.shift(-k) - lv for k in STEPS}).dropna()


def standardize(win: pd.DataFrame) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(z (W, K), median (K,), robust scale (K,)) of the windows, per horizon."""
    x = win[list(STEPS)].to_numpy(float)
    med = np.median(x, 0)
    sd = 1.4826 * np.median(np.abs(x - med), 0)
    return (x - med) / np.where(sd > 0, sd, np.nan), med, sd


@dataclass(frozen=True)
class Library:
    z: dict[str, np.ndarray]  # group -> standardized windows (W, K)
    w: dict[str, np.ndarray]  # group -> weights (W,), each series sums to 1
    series: dict[str, list[str]]


def library_catalog(macro_dir: Path, tails_dir: Path) -> pd.DataFrame:
    return pd.concat([load_catalog(macro_dir), load_catalog(tails_dir)])


def load_library(lib_path: Path, dirs: dict[str, Path], catalog: pd.DataFrame, as_of=None) -> Library:
    spec = pd.read_csv(lib_path)
    z, w, names = {}, {}, {}
    for g, rows in spec.groupby("group"):
        zs, ws, ns = [], [], []
        for r in rows.itertuples():
            ttm = ttm_level([(dirs[r.dir], r.series_id)], catalog, as_of)
            win = market_windows(ttm[ttm.index >= LIB_START])
            if len(win) < MIN_LIB_WINDOWS:
                continue
            zz, _, sd = standardize(win)
            if not np.all(sd > 0):
                continue
            zs.append(zz)
            ws.append(np.full(len(zz), 1.0 / len(zz)))
            ns.append(r.series_id)
        if zs:
            z[g], w[g], names[g] = np.vstack(zs), np.concatenate(ws), ns
    return Library(z, w, names)


# ---------------------------------------------------------------------------------------------------------
# Company components


def _yoy_pairs(c: Company) -> pd.DataFrame:
    """Year-on-year TTM revenue changes (period ends one year apart), excluding windows with a structural break."""
    t = c.ttm.set_index("period_end").sort_index()
    breaks = c.periods.set_index("period_end")["structural_break"]
    rows = []
    for p in t.index:
        prev = t.index[(t.index >= p - pd.Timedelta(days=380)) & (t.index <= p - pd.Timedelta(days=350))]
        if not len(prev):
            continue
        q = prev[-1]
        if breaks[(breaks.index > q) & (breaks.index <= p)].max() == 1:
            continue
        r0, r1 = t.loc[q, "revenue"], t.loc[p, "revenue"]
        if r0 > 0 and r1 > 0:
            rows.append({"start": q, "end": p, "dy": float(np.log(r1 / r0))})
    return pd.DataFrame(rows, columns=["start", "end", "dy"])


def revenue_sensitivity(c: Company, ttm: pd.Series, prior_obs: float = BETA_PRIOR_OBS) -> dict:
    """beta: OLS slope (with intercept) of year-on-year revenue changes on the market's, shrunk towards 1 by the
    information in the sample: (S * beta_ols + S0) / (S + S0), S = sum of squared market deviations in the sample,
    S0 = prior_obs typical market years (prior_obs x the market's robust year-on-year scale squared, from its whole
    published history). A calm sample (little market movement) leaves beta near 1 whatever its slope.
    mu: median residual (own trend vs market); residuals and their robust scale."""
    pairs = _yoy_pairs(c)
    lv = np.log(ttm)
    pairs["dm"] = [lv.get(nominal_end(e), np.nan) - lv.get(nominal_end(s), np.nan) for s, e in zip(pairs["start"], pairs["end"])]
    pairs = pairs.dropna()
    n = len(pairs)
    yoy = (lv - lv.shift(4)).dropna()
    s_ref = float(1.4826 * np.median(np.abs(yoy - yoy.median()))) if len(yoy) else np.nan
    S = float(((pairs["dm"] - pairs["dm"].mean()) ** 2).sum()) if n else 0.0
    S0 = prior_obs * s_ref ** 2 if np.isfinite(s_ref) else 0.0
    if n >= MIN_SENS_OBS and S > 0:
        own = float(np.cov(pairs["dy"], pairs["dm"])[0, 1] / pairs["dm"].var())
        beta = float(np.clip((S * own + S0) / (S + S0), *BETA_RANGE))
    else:
        own, beta = np.nan, 1.0
    resid = (pairs["dy"] - beta * pairs["dm"]).to_numpy()
    mu = float(np.median(resid)) if n else 0.0
    sig = float(1.4826 * np.median(np.abs(resid - mu))) if n >= 4 else np.nan
    return {"beta": beta, "beta_own": own, "beta_n": n, "beta_info": S / S0 if S0 > 0 else np.inf, "mu": mu,
            "resid_scale": sig, "resid": resid}


def _down(obs: pd.DataFrame) -> pd.DataFrame:
    return obs[obs["dln_revenue"] <= MIN_FALL]


def _ratio(obs: pd.DataFrame) -> float:
    d = _down(obs)
    den = float((d["dln_revenue"] ** 2).sum())
    return float((d["dln_costs"] * d["dln_revenue"]).sum() / den) if den > 0 else np.nan


# Share of each cost line that moves with revenue in a downturn (fixed before testing; see the report).
VARIABILITY = {"materials": 1.0, "contracted": 1.0, "employee": 0.5, "occupancy": 0.0, "d_and_a": 0.0, "other": 0.5}
K_STRUCT = 6.0  # observations-equivalent of the company's own cost structure as the prior
COST_LINES = ("materials", "contracted", "employee", "occupancy", "d_and_a")


def load_costs(data_dir: Path, ticker: str) -> pd.DataFrame | None:
    p = data_dir / f"{ticker}_costs.csv"
    if not p.exists():
        return None
    df = pd.read_csv(p, parse_dates=["period_end"])
    return df[df["total_expenses"].notna() & (df["total_expenses"] > 0)].sort_values("period_end")


def structural_eps(costs: pd.DataFrame | None, as_of_period_end, variability: dict = VARIABILITY) -> dict:
    """Elasticity implied by the cost base in the latest annual expense note up to `as_of_period_end`:
    sum of line shares x variability; undisclosed lines and unlisted costs count as 'other'."""
    if costs is None:
        return {}
    c = costs[costs["period_end"] <= pd.Timestamp(as_of_period_end)]
    if not len(c):
        return {}
    r = c.iloc[-1]
    shares = {k: float(r[k] / r["total_expenses"]) if pd.notna(r.get(k)) else 0.0 for k in COST_LINES}
    shares["other"] = max(0.0, 1.0 - sum(shares.values()))
    eps = sum(shares[k] * variability[k] for k in shares)
    return {"eps_struct": float(eps), "struct_fy": int(r["fiscal_year"]), **{f"share_{k}": v for k, v in shares.items()}}


def downside_eps(obs: pd.DataFrame, pool: pd.DataFrame, fallback: pd.DataFrame, struct: dict | None = None) -> dict:
    """Coded downturn ratio for the company blended with a prior: its own cost structure when an expense note is
    available (K_STRUCT observations-equivalent), else its sector pool (other companies, same sector; the
    all-company pool when the sector has fewer than 3 downturn observations; K0)."""
    n = len(_down(obs))
    own = _ratio(obs)
    own = float(np.clip(own, *EPS_RANGE)) if np.isfinite(own) else own
    use_pool, pool_name = (pool, "sector") if len(_down(pool)) >= 3 else (fallback, "all companies")
    ref = float(np.clip(_ratio(use_pool), *EPS_RANGE))
    struct = struct or {}
    if "eps_struct" in struct:
        prior, k, prior_name = struct["eps_struct"], K_STRUCT, f"cost structure FY{struct['struct_fy']}"
    else:
        prior, k, prior_name = ref, K0, pool_name
    eps = prior if not np.isfinite(own) else (n * own + k * prior) / (n + k)
    return {"eps": float(np.clip(eps, *EPS_RANGE)), "eps_own": own, "eps_pool": ref, "eps_n": n, "eps_pool_name": prior_name,
            "eps_prior": float(prior), **struct}


def single_cost_base(latest: pd.Series, meta: dict, a: Assumptions):
    """Cards' Base with all operating costs (incl. any reported input line) in one cost base."""
    b = base_from(latest, meta, a)
    return dataclasses.replace(b, costs=b.costs + b.input_cost, input_cost=0.0)


def headline_conditions(a: Assumptions) -> dict:
    return {
        "bank leverage": lambda p: p["nd_ebitdaal"] >= a.covenant_nd_ebitdaal,
        "bank cover": lambda p: p["icr_bank"] <= a.covenant_icr_bank,
        "EBIT <= 0": lambda p: p["ebit"] <= 0,
    }


def breakeven(base, eps: float, a: Assumptions, rate_shock: float = 0.0) -> dict:
    el = Elasticities(eps, eps, eps, eps)
    per = {k: float(revenue_decline_to_breach(base, el, f, rate_shock)[0]) for k, f in headline_conditions(a).items()}
    binding = min(per, key=per.get)
    return {"rstar": per[binding], "binding": binding if np.isfinite(per[binding]) else "none within 95%", **{f"rstar_{k}": v for k, v in per.items()}}


def distance_to_distress(rstar: float, beta: float, mu: float, med8: float, sd8: float, resid_scale: float) -> float:
    """(expected 2-year log revenue change - log(1 - R*)) / 2-year revenue scale; 0 in distress, DTD_CAP when no
    breach within a 95% fall."""
    if rstar <= 0:
        return 0.0
    if not np.isfinite(rstar) or rstar >= 0.95:
        return DTD_CAP
    e = beta * med8 + 2 * mu
    s = float(np.sqrt((beta * sd8) ** 2 + 2 * (resid_scale if np.isfinite(resid_scale) else 0.0) ** 2))
    return float(min((e - np.log(1 - rstar)) / s, DTD_CAP)) if s > 0 else DTD_CAP


# ---------------------------------------------------------------------------------------------------------
# Scores


def drawdowns(m: np.ndarray, beta: float, mu: float, resid: np.ndarray) -> np.ndarray:
    """Revenue declines (fraction, >0 = fall) at STEPS for market paths m (W, K) and every residual: (W, E, K)."""
    e = (resid - mu) if len(resid) else np.zeros(1)
    k = STEPS / 4.0
    c = beta * m[:, None, :] + mu * k[None, None, :] + e[None, :, None] * np.sqrt(k)[None, None, :]
    return 1.0 - np.exp(c)


def exceed(dd: np.ndarray, w: np.ndarray, rstar: float) -> dict:
    """P(max decline up to each horizon >= R*), window weights w (normalised)."""
    if rstar <= 0:  # already in distress
        return {lab: 1.0 for lab in HORIZONS}
    w = w / w.sum()
    out = {}
    for lab, h in HORIZONS.items():
        peak = dd[..., STEPS <= h].max(-1)  # (W, E)
        out[lab] = float((w[:, None] * (peak >= rstar)).sum() / peak.shape[1])
    return out


def _quantiles(dd: np.ndarray, w: np.ndarray, qs=(0.5, 0.8, 0.9)) -> list[float]:
    peak = np.maximum(dd.max(-1), 0.0).ravel()  # drawdown: no fall = 0, as for realised outcomes
    ww = np.repeat(w / w.sum(), dd.shape[1]) / dd.shape[1]
    order = np.argsort(peak)
    cw = np.cumsum(ww[order])
    return [float(peak[order][min(np.searchsorted(cw, q), len(peak) - 1)]) for q in qs]


def _mix(p_own: dict, p_lib: dict | None, lam: float) -> dict:
    return {k: (1 - lam) * p_own[k] + lam * p_lib[k] if p_lib is not None else p_own[k] for k in p_own}


def score_company(c: Company, ttm: pd.Series, eps_info: dict, panel_data: pd.DataFrame, stress_q, scen_w: dict,
                  a: Assumptions, library: Library | None = None, group: str = "activity", lam: float = LIB_WEIGHT,
                  beta_prior_obs: float = BETA_PRIOR_OBS) -> dict:
    """All structural quantities and scores for company `c` (already viewed as of the scoring date)."""
    latest = c.latest
    base = single_cost_base(latest, c.meta, a)
    eps = eps_info["eps"]
    el = Elasticities(eps, eps, eps, eps)
    be = breakeven(base, eps, a)
    be_rate = breakeven(base, eps, a, RATE_SHOCK)
    sens = revenue_sensitivity(c, ttm, beta_prior_obs)
    win = market_windows(ttm)
    out = {**eps_info, **be, "rstar_rate_shock": be_rate["rstar"],
           "dol_down": float(dol(base, eps)) if base.ebit > 0 else np.nan,
           **{k: v for k, v in sens.items() if k != "resid"}, "market_windows": len(win),
           "market_start": win.index.min().date().isoformat() if len(win) else "", "library_weight": lam}
    if len(win) < 8:
        return out
    _, med, sd = standardize(win)
    out["dtd"] = distance_to_distress(be["rstar"], sens["beta"], sens["mu"], float(med[-1]), float(sd[-1]), sens["resid_scale"])
    m_own = win[list(STEPS)].to_numpy(float)
    dd_own = drawdowns(m_own, sens["beta"], sens["mu"], sens["resid"])
    w_own = np.ones(len(win))
    p_own = exceed(dd_own, w_own, be["rstar"])
    p_lib, dd_lib, w_lib = None, None, None
    if library is not None and group in library.z:
        dd_lib = drawdowns(med + sd * library.z[group], sens["beta"], sens["mu"], sens["resid"])
        w_lib = library.w[group]
        p_lib = exceed(dd_lib, w_lib, be["rstar"])
        out["library_series"] = len(library.series[group])
    ttc = _mix(p_own, p_lib, lam)
    out.update({f"ttc_{k}": v for k, v in ttc.items()}, **{f"own_{k}": v for k, v in p_own.items()},
               **({f"lib_{k}": v for k, v in p_lib.items()} if p_lib else {}))

    # predicted 2-year drawdown distribution (mixture) for the environment test, per library weight
    dd_all = dd_own if dd_lib is None else np.concatenate([dd_own, dd_lib])
    for l in LAMBDAS if dd_lib is not None else (0.0,):
        wts = w_own / w_own.sum() * (1 - l) if dd_lib is None else np.concatenate([w_own / w_own.sum() * (1 - l), w_lib / w_lib.sum() * l])
        keep = wts > 0
        q = _quantiles(dd_all[keep], wts[keep], (0.5, 0.8, 0.9, 0.99))
        tag = "" if abs(l - lam) < 1e-9 else f"_l{int(l * 100)}"
        if tag:
            out[f"dd24_p90{tag}"] = q[2]
        else:
            out.update({"dd24_p50": q[0], "dd24_p80": q[1], "dd24_p90": q[2], "dd24_p99": q[3]})
    if "dd24_p99" in out:
        pos = shocked_position(base, el, -out["dd24_p99"])
        out.update({"p99_bank_leverage": float(np.clip(pos["nd_ebitdaal"], -20, 99)),
                    "p99_bank_cover": float(np.clip(pos["icr_bank"], -99, 999))})

    # current environment: own-market windows reweighted by today's scenario weights; library part unchanged
    spans = {t: pd.date_range(t, periods=9, freq="QE") for t in win.index}
    stress = set(pd.DatetimeIndex(stress_q).normalize())
    normal = np.array([not (set(spans[t].normalize()) & stress) for t in win.index])
    cur_own = {lab: 0.0 for lab in HORIZONS}
    total = 0.0
    for s in SCENARIOS:
        pi = scen_w.get(s.name, {}).get("weight", 0.0)
        starts = [pd.Timestamp(t).normalize() for t in episodes(panel_data, s)]
        mask = win.index.normalize().isin(starts)
        if pi <= 0 or not mask.any():
            continue
        p = exceed(dd_own[mask], np.ones(mask.sum()), be_rate["rstar"] if s.name == "rate_shock" else be["rstar"])
        for lab in HORIZONS:
            cur_own[lab] += pi * p[lab]
        total += pi
    p_norm = exceed(dd_own[normal], np.ones(normal.sum()), be["rstar"]) if normal.any() else p_own
    for lab in HORIZONS:
        cur_own[lab] += (1 - total) * p_norm[lab]
    out.update({f"cur_{k}": v for k, v in _mix(cur_own, p_lib, lam).items()}, scenario_weight_used=total)

    # worst own-market window (systematic part only: beta and own trend, no idiosyncratic shock)
    sysdd = drawdowns(m_own, sens["beta"], sens["mu"], np.zeros(0))[:, 0, :].max(-1)
    i = int(np.argmax(sysdd))
    fall = float(max(sysdd[i], 0.0))
    pos = shocked_position(base, el, -fall)
    out.update({"worst_window_start": win.index[i].date().isoformat(), "worst_revenue_fall": fall,
                "worst_bank_leverage": float(np.clip(pos["nd_ebitdaal"], -20, 99)),
                "worst_bank_cover": float(np.clip(pos["icr_bank"], -99, 999)), "worst_ebit": float(pos["ebit"])})
    return out
