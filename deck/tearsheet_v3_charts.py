"""Charts for the v3 tearsheet (base64 PNG) from output/v3/backtest/summary.json."""
from __future__ import annotations

import numpy as np
import pandas as pd

from tearsheet_v2_charts import AMBER, CORAL, MUTED, SLATE, TEAL, _png, _style, plt


def event_time(S: dict) -> str:
    P = S["predictability"]
    t = pd.DataFrame(P["event_time"])
    order = ["18-24", "12-18", "6-12", "0-6"]
    t = t.set_index("months_before").reindex(order)
    fig, ax = plt.subplots(figsize=(3.4, 2.3), dpi=220)
    x = np.arange(len(order))
    ax.plot(x, t["median_pct_model"], "o-", color=TEAL, lw=1.6, ms=3.5, label="v3 model")
    ax.plot(x, t["median_pct_scorecard"], "o-", color=SLATE, lw=1.0, ms=3, label="scorecard")
    ax.axhline(P["event_time_non_onset_median"]["model"], color=MUTED, ls="--", lw=0.8)
    ax.text(0, P["event_time_non_onset_median"]["model"] + 0.01, "companies with no stress", fontsize=6, color=MUTED)
    ax.set_xticks(x, [f"{o} m" for o in order])
    ax.set_xlabel("Months before stress onset", fontsize=7, color=SLATE)
    ax.set_ylabel("Median rank among companies\n(percentile, same date)", fontsize=7, color=SLATE)
    ax.set_ylim(0.4, 0.85)
    ax.legend(fontsize=6.5, frameon=False, loc="upper left")
    _style(ax)
    return _png(fig)


def lead_tradeoff(S: dict) -> str:
    t = pd.DataFrame(S["predictability"]["lead_vs_false_alarm"])
    fig, ax = plt.subplots(figsize=(3.4, 2.3), dpi=220)
    ax.plot(t["capture"], t["median_lead_months"], "o-", color=TEAL, lw=1.4, ms=3.5)
    for r in t.itertuples():
        ax.annotate(f"{r.threshold}\n{100 * r.false_alarm_rate:.0f}% false alarms", (r.capture, r.median_lead_months),
                    fontsize=5.5, color=SLATE, xytext=(4, -10), textcoords="offset points")
    ax.set_xlabel("Share of stress episodes flagged at the last date before onset", fontsize=6.5, color=SLATE)
    ax.set_ylabel("Median months of warning", fontsize=7, color=SLATE)
    ax.set_xlim(0.2, 0.8)
    _style(ax)
    return _png(fig)


def dispersion(S: dict) -> str:
    d = pd.DataFrame(S["leverage"]["dispersion"])
    labels = {"rev_growth": "Revenue growth", "ebitda_margin": "EBITDA margin", "nd_ebitda": "Net debt/EBITDA"}
    fig, ax = plt.subplots(figsize=(3.4, 1.7), dpi=220)
    terc = ["low", "mid", "high"]
    w = 0.25
    for i, (feat, g) in enumerate(d.set_index("feature").iterrows()):
        ax.bar(np.arange(3) + (i - 1) * w, [g["cov80_by_tercile"][k] for k in terc], w,
               color=[TEAL, AMBER, CORAL][i], label=f"{labels[feat]} (ρ {g['rho_spread_error']:.2f})")
    ax.axhline(0.8, color=MUTED, ls="--", lw=0.8)
    ax.set_xticks(range(3), ["narrowest third", "middle", "widest third"], fontsize=6.5)
    ax.set_ylim(0.6, 1.0)
    ax.set_ylabel("In 80% range", fontsize=7, color=SLATE)
    ax.legend(fontsize=5.5, frameon=False, loc="upper center", ncol=3)
    _style(ax)
    return _png(fig)
