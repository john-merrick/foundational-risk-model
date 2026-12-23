"""Realised outcomes for v2 frames (SPEC_v2 §5): covenant-level stress onsets after each origin frame.

Origins are half-yearly or annual frames, so windows are dates, not fiscal-year steps. For an origin frame with
`period_end` e and `available_date` a, horizon h years:
- fundamental onset: any later frame of the company with period_end in (e, e + h years] is in stress
  (`breach_fn`);
- event onset: a distress event dated in (a, e + h years] (administration for every group; covenant and going
  concern for non-financials);
- `complete_{h}y`: a frame exists with period_end ≥ e + h years − 31 days, or an event resolved the window.
Origins already in stress are not at risk. Severe = administration event or a verified case in the window.
"""
from __future__ import annotations

from typing import Callable

import numpy as np
import pandas as pd

from .schema import FIN_GROUPS

HORIZONS = (1, 2)


def onsets(frames: pd.DataFrame, breach_fn: Callable[[pd.DataFrame, pd.DataFrame], pd.Series],
           events: pd.DataFrame, cases: pd.DataFrame | None = None,
           horizons: tuple[int, ...] = HORIZONS) -> pd.DataFrame:
    f = frames.sort_values(["company", "seq"]).reset_index(drop=True)
    key = f.set_index(["company", "seq"])
    prev = key.reindex(list(zip(f["company"], f["seq"] - 2))).reset_index(drop=True)  # one year earlier
    f["breach"] = breach_fn(f, prev).to_numpy()
    f["period_end"] = pd.to_datetime(f["period_end"])
    f["available_date"] = pd.to_datetime(f["available_date"])
    out = f[["company", "group", "covenant_class", "fiscal_year", "period", "seq", "period_end", "available_date",
             "breach"]].copy()
    out["at_risk"] = ~out["breach"]
    ev = events.assign(date=pd.to_datetime(events["date"]))
    ev_by = {c: g for c, g in ev.groupby("company")}
    case_by = {} if cases is None else {c: pd.to_datetime(g["event_date"]) for c, g in cases.groupby("company")}
    fr_by = {c: g for c, g in f.groupby("company")}
    for h in horizons:
        onset, sev, comp = (np.zeros(len(out), bool) for _ in range(3))
        src = np.full(len(out), "none", dtype=object)
        for i, (co, grp, e, a) in enumerate(zip(out["company"], out["group"], out["period_end"], out["available_date"])):
            end = e + pd.DateOffset(years=h)
            g = fr_by[co]
            later = g[(g["period_end"] > e) & (g["period_end"] <= end)]
            fund = bool(later["breach"].any())
            done = bool((g["period_end"] >= end - pd.Timedelta(days=31)).any())
            evt = admin = False
            eg = ev_by.get(co)
            if eg is not None:
                win = eg[(eg["date"] > a) & (eg["date"] <= end)]["event_type"]
                admin = bool(win.eq("administration").any())
                evt = admin or (bool(win.isin(("covenant", "going_concern")).any()) and grp not in FIN_GROUPS)
            d = case_by.get(co)
            if d is not None and ((d > a) & (d <= end)).any():
                admin = evt = True
            onset[i], sev[i] = fund or evt, admin
            src[i] = "both" if fund and evt else "fundamental" if fund else "event" if evt else "none"
            comp[i] = done or evt
        out[f"onset_{h}y"], out[f"severe_{h}y"], out[f"label_source_{h}y"], out[f"complete_{h}y"] = onset, sev, src, comp
    return out
