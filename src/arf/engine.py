"""Coded risk engine (SPEC §5.4): breach rules on frames, path probabilities, distance to distress.

Frames are rows of the feature table built by `arf.features.build_frames` (one row per company-year). The engine
is the only place the breach rules live: realised labels (`arf.labels`) and sampled paths (`arf.sample`) both use
`breach`.

Feature semantics required from `arf.features`:
- ``ebitda_margin`` = EBITDA / revenue (EBITDA ≤ 0 ⇔ margin ≤ 0 when revenue > 0).
- ``nd_ebitda`` = bank-basis net debt / EBITDA; NaN when EBITDA ≤ 0.
- ``interest_cover`` = EBIT / net finance costs; capped at ``COVER_CAP`` when net finance costs ≤ 0.
- ``gearing`` = (borrowings − cash) / total assets (REITs).
- ``roa`` = NPAT / total assets; ``equity_assets`` = total equity / total assets.
- Event columns ``ev_<type>`` ∈ {0, 1} for `arf.schema.EVENT_TYPES` announced during the fiscal year.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .schema import DISTRESS_EVENTS

COVER_CAP = 100.0
ND_EBITDA_MAX = 4.0
COVER_MIN_NONFIN = 1.5
REIT_GEARING_MAX = 0.45
# No REIT interest-cover rule: statutory REIT EBIT includes property revaluations, which lender ICR tests exclude,
# and revaluations are not extracted (SPEC §10, 2026-12-17).
FIN_EQUITY_DROP = 0.25

NONFIN_RULES = ("ebitda_nonpositive", "nd_ebitda_high", "cover_low")
REIT_RULES = ("gearing_high",)
FIN_RULES = ("loss", "equity_drop")


def _col(df: pd.DataFrame, name: str) -> pd.Series:
    return df[name] if name in df else pd.Series(np.nan, index=df.index)


def _flag(cond: pd.Series) -> pd.Series:
    return cond.fillna(False).astype(bool)


def rule_flags(frames: pd.DataFrame, prev: pd.DataFrame | None = None) -> pd.DataFrame:
    """Per-rule breach flags for each frame; `group` column selects the rule set.

    `prev` holds the previous year's frames aligned on the same index (needed for the financials' equity-drop rule);
    without it that rule is not evaluated.
    """
    g = frames["group"]
    out = pd.DataFrame(index=frames.index)
    nonfin = g.eq("nonfin")
    reit = g.eq("reit")
    fin = g.isin(("bank", "insurer", "divfin"))
    cover = _col(frames, "interest_cover")
    # Earnings and cover rules describe lender distress, so they apply only with net debt (borrowings > cash).
    # Net-cash companies (pre-profit biotech, explorers, tech) are caught by the going-concern event instead.
    has_debt = _flag(_col(frames, "gearing") > 0)
    out["ebitda_nonpositive"] = nonfin & has_debt & _flag(_col(frames, "ebitda_margin") <= 0)
    out["nd_ebitda_high"] = nonfin & _flag(_col(frames, "nd_ebitda") > ND_EBITDA_MAX)
    out["cover_low"] = nonfin & has_debt & _flag(cover < COVER_MIN_NONFIN)
    out["gearing_high"] = reit & _flag(_col(frames, "gearing") > REIT_GEARING_MAX)
    out["loss"] = fin & _flag(_col(frames, "roa") < 0)
    if prev is not None:
        ratio = _col(frames, "equity_assets") / _col(prev, "equity_assets")
        out["equity_drop"] = fin & _flag(ratio < 1 - FIN_EQUITY_DROP)
    else:
        out["equity_drop"] = False
    events = DISTRESS_EVENTS
    for ev in events:
        col = f"ev_{ev}"
        hit = _flag(_col(frames, col) > 0)
        if ev != "administration":
            hit = hit & ~fin  # covenant / going-concern events apply to non-financials and REITs only
        out[col] = hit
    return out


def breach(frames: pd.DataFrame, prev: pd.DataFrame | None = None) -> pd.Series:
    """True where a frame meets its group's breach rule (SPEC §5.4)."""
    return rule_flags(frames, prev).any(axis=1)


def headroom(frames: pd.DataFrame) -> pd.Series:
    """Signed headroom to the nearest threshold of the group's rule, in natural units of each ratio (≥ 0 = inside).

    Used for distance to distress: the median sampled path's headroom divided by the spread of headroom across paths.
    Non-financials: min over (EBITDA margin), (4.0 − ND/EBITDA)/4.0, (cover − 1.5)/1.5 — each scaled to its threshold.
    """
    g = frames["group"]
    margin = _col(frames, "ebitda_margin")
    nd = _col(frames, "nd_ebitda")
    cover = _col(frames, "interest_cover").clip(upper=COVER_CAP)
    nd_room = ((ND_EBITDA_MAX - nd) / ND_EBITDA_MAX).where(nd.notna(), -1.0 * (margin <= 0))
    nonfin = pd.concat([margin / 0.10, nd_room, (cover - COVER_MIN_NONFIN) / COVER_MIN_NONFIN], axis=1).min(axis=1)
    reit = (REIT_GEARING_MAX - _col(frames, "gearing")) / REIT_GEARING_MAX
    fin = _col(frames, "roa") / 0.01
    return nonfin.where(g.eq("nonfin"), reit.where(g.eq("reit"), fin))

def path_breach_probability(paths: pd.DataFrame, horizon: int) -> pd.DataFrame:
    """P(breach within `horizon` years) per company from sampled paths.

    `paths`: one row per (company, path, step) with step = 0..H (step 0 = the origin frame, used only as the previous
    year for the financials' equity-drop rule) and the feature/event columns plus `group`.
    Returns one row per company: `p_breach_{h}y` for h = 1..horizon, `dtd`, and `p_rule_<rule>` shares over the
    full horizon.
    """
    paths = paths.sort_values(["company", "path", "step"]).reset_index(drop=True)
    prev = paths.groupby(["company", "path"]).shift(1)
    flags = rule_flags(paths, prev)
    fwd = paths["step"].between(1, horizon)
    keys = [paths["company"], paths["path"]]
    hit = flags.any(axis=1)
    out = {}
    for h in range(1, horizon + 1):
        within = hit[paths["step"].between(1, h)].groupby([k[paths["step"].between(1, h)] for k in keys]).any()
        out[f"p_breach_{h}y"] = within.groupby(level=0).mean()
    room = headroom(paths)[fwd].groupby([k[fwd] for k in keys]).min()
    med = room.groupby(level=0).median()
    q = room.groupby(level=0).quantile([0.1, 0.9]).unstack()
    spread = (q[0.9] - q[0.1]) / 2.563  # 10–90% range of a normal = 2.563 sd
    out["dtd"] = med / spread.replace(0, np.nan)
    per_path = flags[fwd].groupby([k[fwd] for k in keys]).any()
    for r in per_path.columns:
        out[f"p_rule_{r}"] = per_path[r].groupby(level=0).mean()
    out = pd.DataFrame(out)
    out.index.name = "company"
    return out
