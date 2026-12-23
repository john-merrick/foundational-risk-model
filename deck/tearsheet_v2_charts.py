"""Charts for the v2 tearsheet (base64 PNG), from output/v2/backtest/summary.json and scores.csv."""
from __future__ import annotations

import base64
import io

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

TEAL, CORAL, AMBER, INK, SLATE, MUTED = "#1F8A8A", "#E4572E", "#F2A541", "#14213D", "#3D4A5C", "#9AA5B1"


def _png(fig) -> str:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight")
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode()


def _style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.tick_params(labelsize=7, colors=SLATE)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(MUTED)


def calibration(S: dict) -> str:
    c = pd.DataFrame(S["calibration"])
    fig, ax = plt.subplots(figsize=(3.4, 2.5), dpi=220)
    m = max(c["pred"].max(), c["obs"].max()) * 1.05
    ax.plot([0, m], [0, m], color=MUTED, lw=0.8, ls="--", label="perfect")
    for name, col, lab in (("model_raw", AMBER, "model, raw"), ("scorecard", SLATE, "scorecard"),
                           ("model", TEAL, "model, calibrated")):
        g = c[c["scorer"] == name]
        ax.plot(g["pred"], g["obs"], "o-", color=col, ms=3, lw=1.2, label=lab)
    ax.set_xlabel("Predicted 2-year stress probability (decile mean)", fontsize=7, color=SLATE)
    ax.set_ylabel("Observed stress rate", fontsize=7, color=SLATE)
    ax.legend(fontsize=6.5, frameon=False)
    _style(ax)
    return _png(fig)


def auc_by_year(S: dict) -> str:
    y = pd.DataFrame(S["by_year"]).dropna(subset=["auc_model"])
    fig, ax = plt.subplots(figsize=(3.4, 2.5), dpi=220)
    x = y["key"].astype(int)
    ax.plot(x, y["auc_model"], "o-", color=TEAL, ms=3, lw=1.4, label="model")
    ax.plot(x, y["auc_scorecard"], "o-", color=SLATE, ms=3, lw=1.0, label="scorecard")
    ax.axhline(0.5, color=MUTED, lw=0.8, ls="--")
    ax2 = ax.twinx()
    ax2.bar(x, y["onsets"], color=CORAL, alpha=0.18, width=0.6)
    ax2.set_ylabel("stress onsets", fontsize=6.5, color=CORAL)
    ax2.tick_params(labelsize=6.5, colors=CORAL)
    ax2.spines["top"].set_visible(False)
    ax.set_zorder(ax2.get_zorder() + 1)
    ax.patch.set_visible(False)
    ax.set_ylabel("AUC (2-year)", fontsize=7, color=SLATE)
    ax.set_xlabel("Cutoff year", fontsize=7, color=SLATE)
    ax.legend(fontsize=6.5, frameon=False, loc="lower left")
    _style(ax)
    return _png(fig)


def coverage(S: dict) -> str:
    g = pd.DataFrame(S["generative"])
    labels = {"rev_growth": "Revenue growth", "ebitda_margin": "EBITDA margin", "nd_ebitda": "Net debt/EBITDA"}
    fig, ax = plt.subplots(figsize=(3.4, 1.9), dpi=220)
    rows = [(f"{labels[r.feature]}, yr {r.step}", r.cov80, r.cov95) for r in g.itertuples()]
    yy = np.arange(len(rows))
    ax.axvspan(0.75, 0.85, color=TEAL, alpha=0.08)
    ax.axvspan(0.90, 1.0, color=AMBER, alpha=0.08)
    ax.scatter([r[1] for r in rows], yy, color=TEAL, s=12, label="80% range")
    ax.scatter([r[2] for r in rows], yy, color=AMBER, s=12, label="95% range")
    ax.set_yticks(yy, [r[0] for r in rows], fontsize=6.5)
    ax.set_xlim(0.5, 1.0)
    ax.set_xlabel("Share of outcomes inside the forecast range (bands: ±5 pts target)", fontsize=6.5, color=SLATE)
    ax.legend(fontsize=6, frameon=False, loc="lower left")
    _style(ax)
    return _png(fig)
