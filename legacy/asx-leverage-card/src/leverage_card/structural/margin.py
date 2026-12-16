"""Margin-squeeze channel: distress from gross margin falling while revenue holds.

A business whose costs are mostly bought-in materials (fuel, crude, steel feed, ammonia, goods for resale) passes
revenue falls through to its costs, so the revenue channel rarely breaches it; its risk is the spread between
what it sells and what it buys. For each company at a reporting date:

Applies when the latest annual expense note by the date discloses materials at >= MARGIN_MIN_SHARE of total
expenses (costs mostly bought-in); otherwise the margin channel is zero.

1. Gross profit GP = revenue - materials, materials = materials share of the latest annual expense note x TTM
   operating costs (`{TICKER}_costs.csv`). Gross margin gm = GP / revenue.
2. Breakeven margin fall S*: the smallest relative fall in GP at unchanged revenue (the materials bill rising,
   `metrics.input_rise_to_breach` with no pass-through) at which the headline conditions hold.
3. Environment: annual log changes in gm from two sources mixed (1 - LIB_WEIGHT) / LIB_WEIGHT:
   * the company's own annual gm history (FY rows up to the date, structural breaks excluded);
   * a spread library: year-on-year changes in log price ratios of official series (refining cracks, steel vs ore,
     urea vs gas; `data/tails/spreads.csv`), standardised by each series' own median and robust scale and mapped
     onto the company's own gm scale (pooled across companies when it has fewer than 4 changes).
   Two independent annual draws give the 2-year path (half-years by square-root scaling).
4. P(margin fall within 6 / 12 / 24 months >= S*); margin distance to distress =
   (expected 2-year log gm change - log(1 - S*)) / (annual scale x sqrt 2).

Combined with the revenue channel as independent: P = 1 - (1 - P_revenue)(1 - P_margin); the distance to
distress is the nearer of the two channels.
"""

from __future__ import annotations

import dataclasses
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from ..config import Assumptions
from ..data import Company
from ..metrics import Elasticities, input_rise_to_breach, shocked_position
from .model import DTD_CAP, HORIZONS, LIB_WEIGHT, headline_conditions, single_cost_base, ttm_level

MIN_OWN = 4
MARGIN_MIN_SHARE = 0.5  # the channel applies to businesses whose costs are mostly bought-in materials
N_QUANT = 120  # quantiles of the annual-change mixture used to enumerate 2-year paths
STEP_YEARS = np.array([0.5, 1.0, 1.5, 2.0])
HORIZON_YEARS = {"6m": 0.5, "12m": 1.0, "24m": 2.0}


@dataclass(frozen=True)
class SpreadLibrary:
    z: np.ndarray  # standardized year-on-year changes, all series
    w: np.ndarray  # weights, each series sums to 1
    series: list[str]


def load_spread_library(path: Path, dirs: dict[str, Path], catalog: pd.DataFrame, as_of=None) -> SpreadLibrary:
    spec = pd.read_csv(path)
    zs, ws, names = [], [], []
    for r in spec.itertuples():
        num = ttm_level([(dirs[r.num_dir], r.numerator)], catalog, as_of)
        den = ttm_level([(dirs[r.den_dir], r.denominator)], catalog, as_of)
        lr = np.log((num / den).where((num > 0) & (den > 0))).dropna()
        x = (lr - lr.shift(4)).dropna().to_numpy()
        if len(x) < 40:
            continue
        med = np.median(x)
        sd = 1.4826 * np.median(np.abs(x - med))
        if sd <= 0:
            continue
        zs.append((x - med) / sd)
        ws.append(np.full(len(x), 1.0 / len(x)))
        names.append(r.spread_id)
    if not zs:
        return SpreadLibrary(np.zeros(0), np.zeros(0), [])
    return SpreadLibrary(np.concatenate(zs), np.concatenate(ws), names)


def gm_history(c: Company, costs: pd.DataFrame | None) -> pd.DataFrame:
    """Annual gross margin from the expense notes (materials share x operating costs) and the company's annual
    figures, fiscal years reported by `c` (already viewed as of the scoring date)."""
    h = c.history
    if costs is None or not len(h):
        return pd.DataFrame(columns=["fiscal_year", "gm", "brk"])
    cc = costs.dropna(subset=["materials"]).set_index("fiscal_year")
    rows = []
    for r in h.itertuples():
        if r.fiscal_year not in cc.index or not (r.revenue > 0):
            continue
        share = cc.loc[r.fiscal_year, "materials"] / cc.loc[r.fiscal_year, "total_expenses"]
        mr = share * (r.revenue - r.ebit_underlying) / r.revenue
        if 0 < mr < 1:
            rows.append({"fiscal_year": int(r.fiscal_year), "gm": float(1 - mr), "brk": int(r.structural_break)})
    return pd.DataFrame(rows, columns=["fiscal_year", "gm", "brk"])


def gm_changes(hist: pd.DataFrame) -> np.ndarray:
    h = hist.sort_values("fiscal_year")
    out = []
    for a, b in zip(h.iloc[:-1].itertuples(), h.iloc[1:].itertuples()):
        if b.fiscal_year == a.fiscal_year + 1 and not b.brk:
            out.append(np.log(b.gm / a.gm))
    return np.array(out)


def _robust(x: np.ndarray) -> tuple[float, float]:
    med = float(np.median(x))
    return med, float(1.4826 * np.median(np.abs(x - med)))


def margin_breakeven(c: Company, a: Assumptions, materials_share_ttm: float) -> dict:
    """S*: relative gross-profit fall at unchanged revenue that triggers each headline condition."""
    base = single_cost_base(c.latest, c.meta, a)
    mat = materials_share_ttm * base.costs
    gp = base.revenue - mat
    if not (mat > 0 and gp > 0):
        return {}
    b = dataclasses.replace(base, costs=base.costs - mat, input_cost=mat)
    el = Elasticities(1.0, 1.0, 1.0, 1.0)
    per = {k: float(input_rise_to_breach(b, el, f, 0.0)[0]) * mat / gp for k, f in headline_conditions(a).items()}
    binding = min(per, key=per.get)
    return {"sstar": per[binding], "margin_binding": binding if np.isfinite(per[binding]) else "none within range",
            "gm": float(gp / base.revenue), "materials_ttm": float(mat), "gp_ttm": float(gp), "_base": b}


def _weighted_quantiles(x: np.ndarray, w: np.ndarray, n: int) -> np.ndarray:
    o = np.argsort(x)
    cw = np.cumsum(w[o]) / w.sum()
    q = (np.arange(n) + 0.5) / n
    return x[o][np.minimum(np.searchsorted(cw, q), len(x) - 1)]


def margin_scores(c: Company, costs: pd.DataFrame | None, lib: SpreadLibrary | None, pooled_scale: float, a: Assumptions,
                  lam: float = LIB_WEIGHT) -> dict:
    hist = gm_history(c, costs)
    if not len(hist):
        return {}
    latest = costs[costs["fiscal_year"] <= hist["fiscal_year"].max()].iloc[-1]  # latest expense note by the date
    if pd.isna(latest["materials"]):
        return {"margin_applies": False}
    share = float(latest["materials"] / latest["total_expenses"])
    if share < MARGIN_MIN_SHARE:
        return {"margin_applies": False, "margin_share": share}
    be = margin_breakeven(c, a, share)
    if not be:
        return {}
    x_own = gm_changes(hist)
    med, sd = _robust(x_own) if len(x_own) >= MIN_OWN else (0.0, np.nan)
    if not np.isfinite(sd) or sd <= 0:
        sd = pooled_scale
    out = {k: v for k, v in be.items() if not k.startswith("_")}
    out.update({"margin_applies": True, "margin_share": share, "margin_n": len(x_own), "margin_scale": sd, "margin_trend": med})
    sstar = be["sstar"]
    # annual-change mixture: own history and library mapped onto the company's scale
    xs, ws = [], []
    if len(x_own):
        xs.append(x_own)
        ws.append(np.full(len(x_own), (1 - lam if lib is not None and len(lib.z) else 1.0) / len(x_own)))
    if lib is not None and len(lib.z):
        xs.append(med + sd * lib.z)
        ws.append(lib.w / lib.w.sum() * (lam if len(x_own) else 1.0))
    if not xs:
        return out
    x, w = np.concatenate(xs), np.concatenate(ws)
    q = _weighted_quantiles(x, w, N_QUANT)
    x1, x2 = np.meshgrid(q, q, indexing="ij")
    path = np.stack([med * 0.5 + (x1 - med) * np.sqrt(0.5), x1, x1 + med * 0.5 + (x2 - med) * np.sqrt(0.5), x1 + x2], -1)
    fall = 1 - np.exp(path)  # relative fall in gross margin at each step (W, W, 4)
    for lab, yrs in HORIZON_YEARS.items():
        peak = fall[..., STEP_YEARS <= yrs].max(-1)
        out[f"margin_{lab}"] = 1.0 if sstar <= 0 else float((peak >= sstar).mean())
    peak24 = np.maximum(fall.max(-1), 0).ravel()
    out["margin_dd24_p90"], out["margin_dd24_p99"] = (float(v) for v in np.quantile(peak24, [0.9, 0.99]))
    out["dtd_margin"] = 0.0 if sstar <= 0 else (DTD_CAP if not np.isfinite(sstar) or sstar >= 0.95
                                                else float(min((2 * med - np.log(1 - sstar)) / (sd * np.sqrt(2)), DTD_CAP)))
    pos = shocked_position(be["_base"], Elasticities(1.0, 1.0, 1.0, 1.0), 0.0, 0.0,
                           out["margin_dd24_p99"] * be["gp_ttm"] / be["materials_ttm"], 0.0)
    out["margin_p99_bank_leverage"] = float(np.clip(pos["nd_ebitdaal"], -20, 99))
    return out


def combine(rev: dict, margin: dict) -> dict:
    """Headline probabilities from both channels (independent) and the nearer distance to distress."""
    out = {}
    for lab in HORIZONS:
        for pre in ("ttc", "cur"):
            r = rev.get(f"{pre}_{lab}", np.nan)
            m = margin.get(f"margin_{lab}", 0.0)
            out[f"rev_{pre}_{lab}" if pre == "ttc" else f"rev_cur_{lab}"] = r
            out[f"{pre}_{lab}"] = float(1 - (1 - r) * (1 - m)) if np.isfinite(r) else np.nan
    out["dtd_revenue"] = rev.get("dtd", np.nan)
    out["dtd"] = float(np.nanmin([rev.get("dtd", np.nan), margin.get("dtd_margin", np.nan)])) \
        if np.isfinite([rev.get("dtd", np.nan), margin.get("dtd_margin", np.nan)]).any() else np.nan
    return out


def pooled_gm_scale(hists: list[pd.DataFrame]) -> float:
    x = np.concatenate([gm_changes(h) for h in hists if len(h)] + [np.zeros(0)])
    return _robust(x)[1] if len(x) >= MIN_OWN else 0.02
