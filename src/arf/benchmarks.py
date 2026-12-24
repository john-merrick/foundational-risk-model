"""Pre-specified benchmarks (SPEC §7), all point-in-time.

Each scorer takes the origin frames (one row per company, the latest frame available at the cutoff) and returns a
score where higher = riskier. Probabilistic scorers return probabilities in [0, 1].

1. `leverage_rank`: within-group percentile of current leverage (ND/EBITDA, gearing for REITs, −equity/assets for
   financials); EBITDA ≤ 0 counts as the highest leverage.
2. `scorecard`: logistic regression on current features, refit at each origin on earlier origins whose outcome
   windows had closed by the cutoff.
3. `altman_z2`: Altman Z''-score (book-equity version, no market inputs); returned as −Z'' so higher = riskier.
4. `structural_lite`: the company's own year-on-year changes in log revenue and EBITDA margin, bootstrapped onto
   today's frame with debt, D&A and net finance costs held fixed; P(breach within h years) via `arf.engine`.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from . import engine
from .schema import FIN_GROUPS

SCORECARD_FEATURES = ("ebitda_margin", "ebit_margin", "nd_ebitda", "interest_cover", "liab_assets", "equity_assets",
                      "cash_assets", "cfo_rev", "rev_growth", "roa", "gearing", "share_change")
MIN_OWN_CHANGES = 4
N_PATHS = 2000


def leverage_rank(frames: pd.DataFrame) -> pd.Series:
    lev = pd.Series(np.nan, index=frames.index)
    nonfin = frames["group"].eq("nonfin")
    nd = frames["nd_ebitda"].where(frames["ebitda_margin"] > 0, np.inf)
    lev[nonfin] = nd[nonfin]
    reit = frames["group"].eq("reit")
    lev[reit] = frames.loc[reit, "gearing"]
    fin = frames["group"].isin(FIN_GROUPS)
    lev[fin] = -frames.loc[fin, "equity_assets"]
    return lev.groupby(frames["group"]).rank(pct=True)


def _design(frames: pd.DataFrame, features=SCORECARD_FEATURES) -> pd.DataFrame:
    x = frames.reindex(columns=list(features)).astype(float)
    x["interest_cover"] = np.log1p(x["interest_cover"].clip(lower=-0.99, upper=engine.COVER_CAP))
    x["nd_ebitda"] = x["nd_ebitda"].clip(-10, 20)
    x["ebitda_nonpos"] = (frames["ebitda_margin"] <= 0).astype(float)
    for g in ("reit", "bank", "insurer", "divfin"):
        x[f"g_{g}"] = frames["group"].eq(g).astype(float)
    return x.replace([np.inf, -np.inf], np.nan)


def scorecard(train_frames: pd.DataFrame, train_y: pd.Series, frames: pd.DataFrame,
              features=SCORECARD_FEATURES) -> pd.Series:
    """Fit on (train_frames, train_y) — origins whose windows closed before the cutoff — and score `frames`."""
    xt = _design(train_frames, features)
    med = xt.median()
    if train_y.nunique() < 2:
        return pd.Series(train_y.mean() if len(train_y) else np.nan, index=frames.index)
    model = make_pipeline(StandardScaler(), LogisticRegression(alpha=2.0, max_iter=2000))
    model.fit(xt.fillna(med).fillna(0.0), train_y.astype(int))
    return pd.Series(model.predict_proba(_design(frames, features).fillna(med).fillna(0.0))[:, 1], index=frames.index)


def altman_z2(frames: pd.DataFrame) -> pd.Series:
    """−Z'' with Z'' = 6.56 WC/TA + 3.26 RE/TA + 6.72 EBIT/TA + 1.05 BE/TL (Altman 1995 emerging-market/non-manufacturer
    form). Inputs are ratios the feature builder provides: `wc_assets`, `re_assets`, `ebit_assets`, `equity_liab`."""
    z = (6.56 * frames["wc_assets"] + 3.26 * frames["re_assets"] + 6.72 * frames["ebit_assets"]
         + 1.05 * frames["equity_liab"])
    return -z


def structural_lite(history: pd.DataFrame, frames: pd.DataFrame, horizon: int = 2, seed: int = 0) -> pd.DataFrame:
    """P(breach within 1..horizon years) by bootstrapping each company's own (Δlog revenue, Δ EBITDA margin) pairs.

    `history`: all frames available at the cutoff (for the change pairs). `frames`: origin frames (one per company).
    Companies with fewer than `MIN_OWN_CHANGES` pairs draw from their group's pooled pairs.
    """
    rng = np.random.default_rng(seed)
    h = history.sort_values(["company", "fiscal_year"])
    d = pd.DataFrame({
        "company": h["company"], "group": h["group"],
        "dr": h["rev_growth"],
        "dm": h.groupby("company")["ebitda_margin"].diff().where(h.groupby("company")["fiscal_year"].diff().eq(1)),
    }).dropna()
    pooled = {g: grp[["dr", "dm"]].to_numpy() for g, grp in d.groupby("group")}
    own = {c: grp[["dr", "dm"]].to_numpy() for c, grp in d.groupby("company")}
    rows = []
    for _, f in frames.iterrows():
        pairs = own.get(f["company"])
        if pairs is None or len(pairs) < MIN_OWN_CHANGES:
            pairs = pooled.get(f["group"])
        if pairs is None or not len(pairs):
            continue
        draw = pairs[rng.integers(0, len(pairs), size=(N_PATHS, horizon))]
        rev = np.exp(np.cumsum(draw[..., 0], axis=1))  # revenue relative to origin
        margin = f["ebitda_margin"] + np.cumsum(draw[..., 1], axis=1)
        ebitda = rev * margin
        ebitda0 = f["ebitda_margin"]
        da = f.get("da_rev", np.nan)
        ebit = ebitda - da
        ebit0 = f.get("ebit_margin", np.nan)
        cols = {"group": f["group"], "ebitda_margin": margin.ravel()}
        nd0 = f.get("nd_ebitda", np.nan)
        with np.errstate(divide="ignore", invalid="ignore"):
            nd = np.where(ebitda > 0, nd0 * ebitda0 / ebitda, np.nan)
            cover0 = f.get("interest_cover", np.nan)
            cover = np.where(cover0 >= engine.COVER_CAP, engine.COVER_CAP, cover0 * ebit / ebit0)
            gearing = np.full_like(ebitda, f.get("gearing", np.nan))
            # ROA moves with EBITDA (in revenue units) scaled by revenue/assets; D&A, interest and tax held fixed.
            roa = f.get("roa", np.nan) + (ebitda - ebitda0) * f.get("rev_assets", np.nan)
        cols.update(nd_ebitda=nd.ravel(), interest_cover=cover.ravel(), gearing=gearing.ravel(), roa=roa.ravel(),
                    equity_assets=np.full(ebitda.size, f.get("equity_assets", np.nan)))
        p = pd.DataFrame(cols)
        p["company"] = f["company"]
        p["path"] = np.repeat(np.arange(N_PATHS), horizon)
        p["step"] = np.tile(np.arange(1, horizon + 1), N_PATHS)
        rows.append(p)
    if not rows:
        return pd.DataFrame(columns=[f"p_breach_{k}y" for k in range(1, horizon + 1)])
    return engine.path_breach_probability(pd.concat(rows, ignore_index=True), horizon)
