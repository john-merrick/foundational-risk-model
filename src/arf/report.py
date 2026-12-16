"""Pitch report (SPEC §1.4): one self-contained HTML file from saved backtest and scoring outputs.

Inputs (written by `arf.cli`): `output/backtest/scores.csv`, `output/backtest/generative.csv`,
`output/backtest/summary.csv`, `output/current/scores.csv`, `output/ops.json`, `output/data_coverage.json`,
`data/universe/distress_cases.csv`. Charts are matplotlib PNGs embedded as base64.
"""
from __future__ import annotations

import base64
import html
import io
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from . import metrics  # noqa: E402
from .evaluate import PROBABILISTIC, SCORE_COLUMNS  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "output"
INK, MUTED, ACCENT, WARN, OK = "#1f2933", "#7b8794", "#2f6fdf", "#d64545", "#2f9e44"
LABELS = {"model": "Foundation model (P breach 2y)", "model_dtd": "Foundation model (distance to distress)",
          "leverage_rank": "Leverage rank", "scorecard": "Accounting scorecard (logistic)",
          "altman_z2": "Altman Z'' (book)", "structural_lite": "Structural-lite (own history)"}

CSS = """
body{font:15px/1.5 -apple-system,Segoe UI,Helvetica,Arial,sans-serif;color:#1f2933;max-width:1080px;margin:32px auto;
padding:0 20px}h1{font-size:28px;margin-bottom:4px}h2{margin-top:36px;border-bottom:1px solid #e4e7eb;padding-bottom:4px}
h3{margin-top:22px}.sub{color:#7b8794;margin-top:0}table{border-collapse:collapse;margin:10px 0 16px;font-size:13px}
th,td{border-bottom:1px solid #e4e7eb;padding:5px 9px;text-align:right;white-space:nowrap}th{background:#f5f7fa}
td:first-child,th:first-child{text-align:left}.wrap{overflow-x:auto}.kpi{display:flex;gap:14px;flex-wrap:wrap;margin:14px 0}
.kpi div{border:1px solid #e4e7eb;border-radius:8px;padding:10px 14px;min-width:150px}.kpi b{display:block;font-size:22px}
.pass{color:#2f9e44;font-weight:600}.fail{color:#d64545;font-weight:600}img{max-width:100%}
.note{color:#52606d;font-size:13px}ol li,ul li{margin:4px 0}code{background:#f5f7fa;padding:1px 4px;border-radius:3px}
"""


def _png(fig) -> str:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=130, bbox_inches="tight")
    plt.close(fig)
    return f'<img src="data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}">'


def _table(df: pd.DataFrame, fmt: dict | None = None) -> str:
    fmt = fmt or {}
    head = "".join(f"<th>{html.escape(str(c))}</th>" for c in df.columns)
    body = []
    for _, r in df.iterrows():
        cells = []
        for c in df.columns:
            v = r[c]
            if c in fmt and pd.notna(v) and not isinstance(v, str):
                v = fmt[c](v)
            cells.append(f"<td>{html.escape('' if pd.isna(v) else str(v))}</td>")
        body.append("<tr>" + "".join(cells) + "</tr>")
    return f'<div class="wrap"><table><tr>{head}</tr>{"".join(body)}</table></div>'


pct = lambda v: f"{v:.1%}"  # noqa: E731
f2 = lambda v: f"{v:.2f}"  # noqa: E731
f3 = lambda v: f"{v:.3f}"  # noqa: E731


def _at_risk(scores: pd.DataFrame, h: int = 2) -> pd.DataFrame:
    return scores[scores["at_risk"].astype(bool) & scores[f"complete_{h}y"].astype(bool)]


def chart_auc_by_origin(scores: pd.DataFrame) -> str:
    d = _at_risk(scores)
    fig, ax = plt.subplots(figsize=(8, 3.2))
    for name, col, color in (("model", "model_p_breach_2y", ACCENT), ("leverage_rank", "leverage_rank", MUTED),
                             ("scorecard", "scorecard_2y", WARN)):
        if col not in d:
            continue
        a = d.groupby("origin_year").apply(lambda g: metrics.auc(g[col].to_numpy(float),
                                                                g["onset_2y"].astype(bool).to_numpy()))
        ax.plot(a.index, a.values, marker="o", color=color, label=LABELS[name])
    ax.axhline(0.5, color=MUTED, lw=0.8, ls=":")
    ax.set_ylim(0.3, 1.0)
    ax.set_ylabel("AUC, 2-year onset")
    ax.set_xlabel("Origin fiscal year")
    ax.legend(frameon=False, fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    return _png(fig)


def chart_calibration(scores: pd.DataFrame) -> str:
    d = _at_risk(scores)
    fig, ax = plt.subplots(figsize=(4.2, 4))
    for name, col, color in (("model", "model_p_breach_2y", ACCENT), ("scorecard", "scorecard_2y", WARN),
                             ("structural_lite", "structural_lite_2y", MUTED)):
        if col not in d or d[col].isna().all():
            continue
        c = metrics.calibration(d[col].to_numpy(float), d["onset_2y"].astype(bool).to_numpy())
        ax.plot(c["predicted"], c["realised"], marker="o", color=color, label=LABELS[name], lw=1)
    lim = max(0.05, float(np.nanmax(ax.get_xlim()[1])))
    ax.plot([0, lim], [0, lim], color=MUTED, lw=0.8, ls=":")
    ax.set_xlabel("Predicted P(onset within 2y), decile mean")
    ax.set_ylabel("Realised onset rate")
    ax.legend(frameon=False, fontsize=7)
    ax.spines[["top", "right"]].set_visible(False)
    return _png(fig)


def chart_cycle(scores: pd.DataFrame) -> str:
    """Mean predicted 2-year breach probability vs realised onset rate by origin year: does it move with the cycle?"""
    d = _at_risk(scores)
    if "model_p_breach_2y" not in d:
        return ""
    g = d.groupby("origin_year").agg(predicted=("model_p_breach_2y", "mean"),
                                     realised=("onset_2y", lambda s: s.astype(bool).mean()),
                                     scorecard=("scorecard_2y", "mean"))
    fig, ax = plt.subplots(figsize=(8, 3.2))
    ax.plot(g.index, g["realised"], color=INK, marker="s", label="Realised 2-year onset rate")
    ax.plot(g.index, g["predicted"], color=ACCENT, marker="o", label="Model mean predicted")
    ax.plot(g.index, g["scorecard"], color=WARN, marker=".", ls="--", label="Scorecard mean predicted")
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    ax.set_xlabel("Origin fiscal year")
    ax.legend(frameon=False, fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    return _png(fig)


def chart_pit(gen: pd.DataFrame) -> str:
    if gen.empty:
        return ""
    feats = list(gen["feature"].unique())
    fig, axes = plt.subplots(1, len(feats), figsize=(3.0 * len(feats), 2.6), sharey=True)
    for ax, f in zip(np.atleast_1d(axes), feats):
        p = gen.loc[gen["feature"].eq(f), "pit"].dropna()
        ax.hist(p, bins=10, range=(0, 1), color=ACCENT, alpha=0.8, density=True)
        ax.axhline(1, color=INK, lw=0.8, ls=":")
        ax.set_title(f, fontsize=9)
        ax.spines[["top", "right"]].set_visible(False)
    fig.suptitle("Where realised values fell within the model's forecast distribution (flat = calibrated)",
                 fontsize=9)
    return _png(fig)


def case_study_table(scores: pd.DataFrame, cases: pd.DataFrame) -> pd.DataFrame:
    """For each verified severe case: model probability and rank in each of the 3 origin years before the event."""
    if cases.empty or "model_p_breach_2y" not in scores:
        return pd.DataFrame()
    rows = []
    s = scores.copy()
    s["rank"] = s.groupby("origin_year")["model_p_breach_2y"].rank(ascending=False)
    s["n"] = s.groupby("origin_year")["model_p_breach_2y"].transform("count")
    for c in cases.itertuples(index=False):
        ev = pd.Timestamp(c.event_date)
        g = s[(s["company"] == c.ticker) & (pd.to_datetime(s["available_date"]) < ev)].sort_values("origin_year")
        if g.empty:
            rows.append({"Company": f"{c.name} ({c.ticker})", "Event": f"{ev:%Y-%m} {c.event_type}",
                         "Scored before event": "no (no frame before the event in the data)"})
            continue
        row = {"Company": f"{c.name} ({c.ticker})", "Event": f"{ev:%Y-%m} {c.event_type}",
               "Scored before event": "yes"}
        for k, (_, r) in enumerate(g.tail(3).iloc[::-1].iterrows()):
            row[f"T-{k + 1} origin"] = int(r["origin_year"])
            row[f"T-{k + 1} P(2y)"] = pct(r["model_p_breach_2y"]) if pd.notna(r["model_p_breach_2y"]) else ""
            row[f"T-{k + 1} rank"] = f"{int(r['rank'])}/{int(r['n'])}" if pd.notna(r["rank"]) else ""
        rows.append(row)
    return pd.DataFrame(rows)


def build(path: Path = OUT / "report.html") -> Path:
    bt = OUT / "backtest"
    scores = pd.read_csv(bt / "scores.csv")
    gen = pd.read_csv(bt / "generative.csv") if (bt / "generative.csv").exists() else pd.DataFrame()
    summ = pd.read_csv(bt / "summary.csv")
    base = json.loads((bt / "summary_meta.json").read_text())
    cur = pd.read_csv(OUT / "current" / "scores.csv")
    ops = json.loads((OUT / "ops.json").read_text()) if (OUT / "ops.json").exists() else {}
    cov = json.loads((OUT / "data_coverage.json").read_text()) if (OUT / "data_coverage.json").exists() else {}
    cases_path = ROOT / "data" / "universe" / "distress_cases.csv"
    cases = pd.read_csv(cases_path) if cases_path.exists() else pd.DataFrame()
    narrative = json.loads((OUT / "narrative.json").read_text()) if (OUT / "narrative.json").exists() else {}

    m = summ.set_index("scorer")
    model_auc = m.loc["model", "auc"] if "model" in m.index else np.nan
    lev_auc = m.loc["leverage_rank", "auc"] if "leverage_rank" in m.index else np.nan
    model_brier = m.loc["model", "brier"] if "model" in m.index else np.nan
    cov80 = gen["hit80"].mean() if not gen.empty else np.nan
    cov95 = gen["hit95"].mean() if not gen.empty else np.nan
    passes = (model_auc > lev_auc) and (model_brier < base["base_brier"]) and abs(cov80 - 0.8) <= 0.10 and \
        abs(cov95 - 0.95) <= 0.10
    verdict = (f'<span class="pass">PASS</span>' if passes else f'<span class="fail">DOES NOT PASS</span>')

    tbl = summ.copy()
    tbl["scorer"] = tbl["scorer"].map(LABELS).fillna(tbl["scorer"])
    tbl = tbl.rename(columns={"scorer": "Scorer", "n": "Company-origins", "onsets": "Onsets", "auc": "AUC",
                              "auc_within_origin": "AUC within origin", "top_decile_capture": "Top-decile capture",
                              "brier": "Brier", "mean_predicted": "Mean predicted"})
    parts = [f"<style>{CSS}</style>",
             "<h1>ASX Risk Foundation Model — v1 validation</h1>",
             f'<p class="sub">Generated {pd.Timestamp.now():%Y-%m-%d}. Specification frozen 2026-12-16 '
             "(SPEC.md). Fundamentals and official statistics only — no market prices.</p>",
             "<h2>1. Summary</h2>",
             narrative.get("summary_html", ""),
             '<div class="kpi">'
             f"<div>Pre-registered test<b>{verdict}</b></div>"
             f"<div>AUC, 2-year onset<b>{f2(model_auc)}</b>vs leverage rank {f2(lev_auc)}</div>"
             f"<div>Brier<b>{f3(model_brier)}</b>vs base rate {f3(base['base_brier'])}</div>"
             f"<div>80% / 95% interval coverage<b>{pct(cov80)} / {pct(cov95)}</b></div>"
             f"<div>Onsets in test<b>{int(m.loc['model', 'onsets']) if 'model' in m.index else 0}</b>"
             f"base rate {pct(base['base_rate'])}</div></div>",
             "<h2>2. How it works</h2>", narrative.get("how_html", ""),
             "<h2>3. Data</h2>", narrative.get("data_html", ""),
             _table(pd.DataFrame(cov.get("table", []))) if cov.get("table") else "",
             "<h2>4. How it behaved historically</h2>",
             "<h3>4.1 Discrimination and calibration vs benchmarks (24-month onsets, FY2012–FY2023 origins)</h3>",
             _table(tbl, {"AUC": f2, "AUC within origin": f2, "Top-decile capture": pct, "Brier": f3,
                          "Mean predicted": pct}),
             f'<p class="note">Base rate {pct(base["base_rate"])}; base-rate Brier {f3(base["base_brier"])}. '
             "AUC within origin compares companies scored at the same date only.</p>",
             chart_auc_by_origin(scores), chart_calibration(scores),
             "<h3>4.2 Through the cycle</h3>", chart_cycle(scores), narrative.get("cycle_html", ""),
             "<h3>4.3 Forecast distributions</h3>", chart_pit(gen),
             _table(gen.groupby(["feature", "step"]).agg(n=("crps", "size"), crps=("crps", "mean"),
                                                         coverage_80=("hit80", "mean"),
                                                         coverage_95=("hit95", "mean")).reset_index(),
                    {"crps": f3, "coverage_80": pct, "coverage_95": pct}) if not gen.empty else "",
             "<h3>4.4 Case studies: verified severe distress</h3>",
             _table(case_study_table(scores, cases)), narrative.get("cases_html", ""),
             "<h2>5. Today</h2>", narrative.get("today_html", ""),
             _table(cur.head(25), {c: pct for c in cur.columns if c.startswith("p_")} | {"dtd": f2}),
             '<p class="note">Full list: <code>output/current/scores.csv</code>.</p>',
             "<h2>6. Operating it</h2>", narrative.get("ops_html", ""),
             _table(pd.DataFrame(ops.get("table", []))) if ops.get("table") else "",
             "<h2>7. Limitations</h2>", narrative.get("limits_html", ""),
             "<h2>8. Decision requested and next steps</h2>", narrative.get("next_html", "")]
    path.write_text("\n".join(parts))
    return path
