"""Covenant-level stress rules v2 (SPEC_v2 §4).

A frame is in stress if any applicable covenant test is breached on the computed ratio, or a distress event
occurs. Applicable tests for a non-financial frame:

1. the financial covenants disclosed in the company's latest annual report with `report_date` ≤ the frame's
   `available_date` (`data/asx/covenants/`), for the metrics it discloses;
2. class defaults (`data/universe/covenant_defaults.csv`) for the other metrics (interest cover, leverage, gearing);
3. EBITDA ≤ 0 while holding net debt (v1 rule) for non-REIT classes.

Interest-cover and EBITDA tests apply only with net debt > 0 (v1). REIT interest cover is measured excluding net
fair-value gains (`ebitda_interest_ex_fv`); without that field only gearing and events apply to the REIT frame.
Financials keep the v1 rules (`arf.engine`). Events as v1.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from . import engine as v1
from .schema import DISTRESS_EVENTS

ROOT = Path(__file__).resolve().parents[2]
METRICS = ("interest_cover", "leverage", "gearing")
# covenant basis -> computed ratio column; "unspecified" uses the first entry of the metric
BASIS_COLUMN = {
    "interest_cover": {"unspecified": "ebitda_interest", "ebitda_interest": "ebitda_interest",
                       "ebit_interest": "interest_cover"},
    "leverage": {"unspecified": "nd_ebitda", "net_debt_ebitda": "nd_ebitda", "gross_debt_ebitda": "gross_debt_ebitda"},
    "gearing": {"unspecified": "gearing", "net_debt_assets": "gearing", "gross_debt_assets": "gross_debt_assets",
                "net_debt_net_debt_equity": "nd_nd_equity", "gross_debt_debt_equity": "gross_debt_debt_equity"},
}
REIT_COVER = "ebitda_interest_ex_fv"
DIRECTION = {"interest_cover": "min", "leverage": "max", "gearing": "max"}  # threshold is a floor / ceiling
GENERIC = {"interest_cover": ("ebitda_interest", 1.5), "leverage": ("nd_ebitda", 4.0), "gearing": ("gearing", 0.45)}
# v1 generic tests by class (SPEC_v2 §4.2 fallback): non-REITs had cover + leverage, REITs gearing only (their v1
# cover test was removed; v2 REIT cover comes from disclosures/defaults, measured ex fair value).
GENERIC_METRICS = {"reit": ("gearing",)}
GENERIC_METRICS_DEFAULT = ("interest_cover", "leverage")


def normalise_threshold(metric: str, threshold: float) -> float:
    """Gearing thresholds disclosed as percentages (e.g. 50) become fractions."""
    if metric == "gearing" and threshold > 1.5:
        return threshold / 100.0
    return float(threshold)


def ratio_column(metric: str, basis: str | None, covenant_class: str | None) -> str:
    if metric == "interest_cover" and covenant_class == "reit":
        return REIT_COVER
    return BASIS_COLUMN[metric].get(basis or "unspecified", BASIS_COLUMN[metric]["unspecified"])


def load_covenants(root: Path = ROOT) -> pd.DataFrame:
    """Numeric disclosed covenants on the three metrics: ticker, report_date, metric, basis, threshold, comparator."""
    files = sorted((root / "data/asx/covenants").glob("*.csv"))
    if not files:
        return pd.DataFrame(columns=["ticker", "report_date", "metric", "basis", "threshold", "comparator"])
    c = pd.concat([pd.read_csv(f, dtype={"ticker": str}) for f in files], ignore_index=True)
    c = c[c["metric"].isin(METRICS) & pd.to_numeric(c["threshold"], errors="coerce").notna()].copy()
    if "check" in c:  # threshold not on page, unparseable, likely a target/achieved ratio, or unit contradicts metric
        bad = c["check"].fillna("ok").str.contains("prov|unparsed|no_context|metric_unit")
        c = c[~bad]
    if "comparator" in c:  # comparator must match the metric's direction (floor for cover, ceiling otherwise)
        floor = c["metric"].map(DIRECTION).eq("min")
        ok = (floor & c["comparator"].isin([">", ">="])) | (~floor & c["comparator"].isin(["<", "<="]))
        c = c[ok | c["comparator"].isna()]
    c["threshold"] = [normalise_threshold(m, float(t)) for m, t in zip(c["metric"], c["threshold"])]
    c["report_date"] = pd.to_datetime(c["report_date"])
    return c


def load_defaults(root: Path = ROOT) -> pd.DataFrame:
    p = root / "data/universe/covenant_defaults.csv"
    return pd.read_csv(p) if p.exists() else pd.DataFrame(columns=["covenant_class", "metric", "basis", "threshold"])


def load_ratio_exclusions(root: Path = ROOT) -> frozenset[str]:
    """Companies whose statutory ratios do not measure covenant capacity (`data/universe/ratio_exclusions.csv`)."""
    p = root / "data/universe/ratio_exclusions.csv"
    return frozenset(pd.read_csv(p, dtype={"ticker": str})["ticker"]) if p.exists() else frozenset()


RATIO_EXCLUDED = load_ratio_exclusions()


def tests_for(frames: pd.DataFrame, covenants: pd.DataFrame, defaults: pd.DataFrame) -> pd.DataFrame:
    """Long table of applicable tests: one row per (frame index, metric) with ratio column, threshold, source."""
    rows = []
    cov_by = {t: g.sort_values("report_date") for t, g in covenants.groupby("ticker")}
    dflt = {(r.covenant_class, r.metric): (r.basis, float(r.threshold)) for r in defaults.itertuples()}
    avail = pd.to_datetime(frames["available_date"])
    for i, co, cls, grp, av in zip(frames.index, frames["company"], frames["covenant_class"], frames["group"], avail):
        if grp in ("bank", "insurer", "divfin") or co in RATIO_EXCLUDED:
            continue
        own = {}
        g = cov_by.get(co)
        if g is not None:
            g = g[g["report_date"] <= av]
            if len(g):
                latest = g[g["report_date"].eq(g["report_date"].max())]
                for r in latest.itertuples():
                    own.setdefault(r.metric, []).append((r.basis, r.threshold))
        for m in METRICS:
            if m in own:
                for basis, thr in own[m]:
                    rows.append((i, m, ratio_column(m, basis, cls), thr, "company"))
            elif (cls, m) in dflt:
                basis, thr = dflt[(cls, m)]
                rows.append((i, m, ratio_column(m, basis, cls), thr, "class_default"))
            elif m in GENERIC_METRICS.get(cls, GENERIC_METRICS_DEFAULT):
                col, thr = GENERIC[m]
                rows.append((i, m, ratio_column(m, None, cls) if m == "interest_cover" else col, thr, "generic"))
    return pd.DataFrame(rows, columns=["frame", "metric", "column", "threshold", "source"])


def rule_flags(frames: pd.DataFrame, covenants: pd.DataFrame, defaults: pd.DataFrame,
               prev: pd.DataFrame | None = None, tests: pd.DataFrame | None = None) -> pd.DataFrame:
    """Per-frame breach flags: `cov_<metric>` (covenant tests), `ebitda_nonpositive`, financial rules, events.
    `tests` (from `tests_for`, `frame` = index label of `frames`) may be supplied precomputed."""
    out = pd.DataFrame(False, index=frames.index, columns=[f"cov_{m}" for m in METRICS])
    t = tests_for(frames, covenants, defaults) if tests is None else tests
    has_debt = frames.get("has_net_debt", (frames["gearing"] > 0).astype(float)).fillna(0).astype(bool)
    if len(t):
        pos = frames.index.get_indexer(t["frame"])
        vals = np.full(len(t), np.nan)
        cols = t["column"].to_numpy()
        for c in np.unique(cols):
            if c in frames:
                m = cols == c
                vals[m] = frames[c].to_numpy(float)[pos[m]]
        lo = t["metric"].map(DIRECTION).eq("min").to_numpy()
        thr = t["threshold"].to_numpy(float)
        breach = np.where(lo, vals < thr, vals > thr) & ~np.isnan(vals)
        # cover tests only bite with net debt (v1 rule)
        breach &= ~(t["metric"].eq("interest_cover").to_numpy() & ~has_debt.to_numpy()[pos])
        metric = t["metric"].to_numpy()
        for m in METRICS:
            hit = np.zeros(len(frames), bool)
            np.logical_or.at(hit, pos[metric == m], breach[metric == m])
            out[f"cov_{m}"] = hit
    nonfin_like = ~frames["group"].isin(("bank", "insurer", "divfin"))
    out["ebitda_nonpositive"] = (nonfin_like & frames["covenant_class"].ne("reit") & has_debt
                                 & ~frames["company"].isin(RATIO_EXCLUDED)
                                 & (frames["ebitda_margin"] <= 0).fillna(False))
    fin = v1.rule_flags(frames.assign(group=frames["group"].where(~nonfin_like, "_none")), prev)
    out["loss"] = fin["loss"]
    out["equity_drop"] = fin["equity_drop"]
    for ev in DISTRESS_EVENTS:
        col = f"ev_{ev}"
        hit = (frames[col] > 0).fillna(False) if col in frames else pd.Series(False, index=frames.index)
        if ev != "administration":
            hit = hit & nonfin_like
        out[col] = hit.astype(bool)
    return out


def breach(frames: pd.DataFrame, covenants: pd.DataFrame, defaults: pd.DataFrame,
           prev: pd.DataFrame | None = None) -> pd.Series:
    return rule_flags(frames, covenants, defaults, prev).any(axis=1)


def derive_path_ratios(paths: pd.DataFrame, fill_ebitda: bool = False) -> pd.DataFrame:
    """Covenant ratios the generative model does not emit, derived from generated features (SPEC_v2 §9).
    `fill_ebitda` (SPEC_v3 §2.3): blank EBITDA margin = EBIT margin + D&A/revenue; blank net debt/EBITDA then
    = gearing / (EBITDA margin × revenue/assets)."""
    p = paths.copy()
    if fill_ebitda:
        p["ebitda_margin"] = p["ebitda_margin"].fillna(p["ebit_margin"] + p["da_rev"])
        ea = p["ebitda_margin"] * p["rev_assets"]
        p["nd_ebitda"] = p["nd_ebitda"].fillna((p["gearing"] / ea).where(ea > 0))
    ebit_m = p["ebit_margin"].where(p["ebit_margin"].abs() > 1e-9)
    p["ebitda_interest"] = p["interest_cover"] * p["ebitda_margin"] / ebit_m
    p["gross_debt_assets"] = p["gearing"] + p["cash_assets"]
    ebitda_assets = p["ebitda_margin"] * p["rev_assets"]
    p["gross_debt_ebitda"] = (p["gross_debt_assets"] / ebitda_assets).where(ebitda_assets > 0)
    p["nd_nd_equity"] = p["gearing"] / (p["gearing"] + p["equity_assets"])
    p["gross_debt_debt_equity"] = p["gross_debt_assets"] / (p["gross_debt_assets"] + p["equity_assets"])
    p["has_net_debt"] = (p["gearing"] > 0).astype(float)
    p["ebitda_interest_ex_fv"] = np.nan  # not generated: REIT paths are tested on gearing and events only
    return p


def rate_multiplier(p: pd.DataFrame, passthrough: dict) -> np.ndarray:
    """SPEC_v3 §5.2: m = max(r₀ + λₖΔₖ, 0.5%) / r₀ per path frame (1 where not applicable). `passthrough`:
    `r0` (company → cost of debt), `st` (company → current-debt share), `delta` (n_paths, horizon) policy-rate
    change vs origin, in percentage points."""
    r0 = p["company"].map(passthrough["r0"]).to_numpy(float)
    r0 = np.clip(r0, 0.01, 0.15)
    st = p["company"].map(passthrough["st"]).fillna(0.5).to_numpy(float)
    k = p["step"].to_numpy(int)
    lam = st + (1 - st) * np.minimum(1.0, k / 4)
    d = passthrough["delta"]
    delta = np.where(k >= 1, d[p["path"].to_numpy(int) % d.shape[0], np.clip(k - 1, 0, d.shape[1] - 1)], 0.0) / 100
    m = np.maximum(r0 + lam * delta, 0.005) / r0
    ok = (k >= 1) & ~np.isnan(m) & ~p["group"].isin(("bank", "insurer", "divfin")).to_numpy() \
        & (p["gearing"].to_numpy(float) > 0)
    return np.where(ok, m, 1.0)


def path_breach_probability(paths: pd.DataFrame, horizon: int, classes: pd.Series, cutoff,
                            covenants: pd.DataFrame, defaults: pd.DataFrame, fill_ebitda: bool = False,
                            passthrough: dict | None = None) -> pd.DataFrame:
    """P(v2 stress within 1..horizon years) per company from sampled paths (`company, path, step, group`, features,
    events; step 0 = origin). Covenants are those disclosed by `cutoff`; `classes` maps company → covenant class.
    v3 options: `fill_ebitda` (§2.3), `passthrough` (§5.2). Also returns covenant headroom: per path the minimum
    scaled headroom over steps 1..H and tests ((value − threshold)/|threshold|, signed so ≥ 0 = inside), summarised
    per company as `headroom_med` and `headroom_iqr`."""
    p = paths.sort_values(["company", "path", "step"]).reset_index(drop=True)
    p["covenant_class"] = p["company"].map(classes)
    p["available_date"] = pd.Timestamp(cutoff)
    p = derive_path_ratios(p, fill_ebitda)
    if passthrough is not None:
        m = rate_multiplier(p, passthrough)
        p["interest_cover"] = p["interest_cover"] / m
        p["ebitda_interest"] = p["ebitda_interest"] / m
    prev = p.groupby(["company", "path"]).shift(1)
    heads = p.drop_duplicates("company")
    t_co = tests_for(heads, covenants, defaults)
    t_co["company"] = heads.loc[t_co["frame"], "company"].to_numpy()
    t = (p[["company"]].reset_index().merge(t_co.drop(columns="frame"), on="company")
         .rename(columns={"index": "frame"}).drop(columns="company"))
    flags = rule_flags(p, covenants, defaults, prev, tests=t)
    hit = flags.any(axis=1).to_numpy()
    out = {}
    for h in range(1, horizon + 1):
        m = p["step"].between(1, h).to_numpy()
        out[f"p_breach_{h}y"] = pd.Series(hit[m], index=pd.MultiIndex.from_arrays(
            [p["company"][m], p["path"][m]])).groupby(level=[0, 1]).any().groupby(level=0).mean()
    fwd = p["step"].between(1, horizon).to_numpy()
    per_path = flags[fwd].groupby([p["company"][fwd], p["path"][fwd]]).any()
    for r in per_path.columns:
        out[f"p_rule_{r}"] = per_path[r].groupby(level=0).mean()
    out = pd.DataFrame(out).join(_headroom(p, t, horizon))
    out.index.name = "company"
    return out


def _headroom(p: pd.DataFrame, t: pd.DataFrame, horizon: int) -> pd.DataFrame:
    pos = t["frame"].to_numpy()
    vals = np.full(len(t), np.nan)
    cols = t["column"].to_numpy()
    for c in np.unique(cols):
        if c in p:
            sel = cols == c
            vals[sel] = p[c].to_numpy(float)[pos[sel]]
    thr = t["threshold"].to_numpy(float)
    lo = t["metric"].map(DIRECTION).eq("min").to_numpy()
    room = np.where(lo, vals - thr, thr - vals) / np.abs(thr)
    r = pd.Series(room, index=pos).groupby(level=0).min().reindex(p.index)
    fwd = p["step"].between(1, horizon)
    per_path = r[fwd].groupby([p["company"][fwd], p["path"][fwd]]).min()
    g = per_path.groupby(level=0)
    return pd.DataFrame({"headroom_med": g.median(), "headroom_iqr": g.quantile(0.75) - g.quantile(0.25)})
