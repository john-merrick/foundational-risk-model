"""Realised outcomes (SPEC §6): distress onsets after each origin frame.

An origin is a company's frame for fiscal year t, scored as at its `available_date` (report lodgement). The outcome
window for horizon h runs from that date to `period_end + h` years:

- fundamental breach: a realised frame for t+1..t+h meets `arf.engine.breach`;
- event breach: a distress event (`arf.schema.DISTRESS_EVENTS`) announced inside the window (administration counts
  for every group; covenant and going-concern only outside banks/insurers/diversified financials, as in the engine).

Origins already in breach are excluded from the at-risk set (`at_risk = False`). Severe distress = an
`administration` event or a verified distress case dated inside the window.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import engine
from .schema import FIN_GROUPS

HORIZONS = (1, 2)


def breach_table(frames: pd.DataFrame) -> pd.DataFrame:
    """`frames` plus `breach` (bool) and per-rule flags, using the previous fiscal year as `prev`."""
    f = frames.sort_values(["company", "fiscal_year"]).reset_index(drop=True)
    prev = f.groupby("company").shift(1)
    consecutive = (f["fiscal_year"] - prev["fiscal_year"]).eq(1)
    prev = prev.where(consecutive, np.nan)
    flags = engine.rule_flags(f, prev)
    return pd.concat([f, flags.add_prefix("rule_")], axis=1).assign(breach=flags.any(axis=1).to_numpy())


def onsets(frames: pd.DataFrame, events: pd.DataFrame, cases: pd.DataFrame | None = None,
           horizons: tuple[int, ...] = HORIZONS) -> pd.DataFrame:
    """One row per origin frame with `at_risk`, `onset_{h}y`, `severe_{h}y`, `label_source_{h}y`, `complete_{h}y`.

    `events`: columns company, date, event_type. `cases`: columns company, event_date (verified severe cases).
    `complete_{h}y` is False when neither a realised frame for t+h exists nor a distress event resolves the window
    (the company stopped reporting without a recorded event) — such origins are excluded from metrics.
    """
    b = breach_table(frames)
    nxt = b.set_index(["company", "fiscal_year"])["breach"]
    ev = events.assign(date=pd.to_datetime(events["date"]))
    out = b[["company", "group", "fiscal_year", "period_end", "available_date", "breach"]].copy()
    out["period_end"] = pd.to_datetime(out["period_end"])
    out["available_date"] = pd.to_datetime(out["available_date"])
    out["at_risk"] = ~out["breach"]
    ev_by_co = {c: g for c, g in ev.groupby("company")}
    case_by_co = {} if cases is None else {c: pd.to_datetime(g["event_date"]) for c, g in cases.groupby("company")}
    for h in horizons:
        end = out["period_end"] + pd.DateOffset(years=h)
        fund = np.zeros(len(out), bool)
        have_last = np.zeros(len(out), bool)
        for k in range(1, h + 1):
            key = list(zip(out["company"], out["fiscal_year"] + k))
            vals = nxt.reindex(key)
            fund |= vals.fillna(False).to_numpy(bool)
            if k == h:
                have_last = vals.notna().to_numpy()
        evt = np.zeros(len(out), bool)
        sev = np.zeros(len(out), bool)
        for i, (co, grp, start, stop) in enumerate(zip(out["company"], out["group"], out["available_date"], end)):
            g = ev_by_co.get(co)
            if g is not None:
                win = g[(g["date"] > start) & (g["date"] <= stop)]["event_type"]
                admin = win.eq("administration").any()
                other = win.isin(("covenant", "going_concern")).any() and grp not in FIN_GROUPS
                evt[i] = admin or other
                sev[i] = admin
            d = case_by_co.get(co)
            if d is not None and ((d > start) & (d <= stop)).any():
                sev[i] = True
                evt[i] = True
        out[f"onset_{h}y"] = fund | evt
        out[f"severe_{h}y"] = sev
        out[f"label_source_{h}y"] = np.select([fund & evt, fund, evt], ["both", "fundamental", "event"], "none")
        out[f"complete_{h}y"] = have_last | evt
    return out
