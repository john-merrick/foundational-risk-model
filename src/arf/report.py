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
th,td{border-bottom:1px solid #e4e7eb;padding:5px 9px;text-align:right;vertical-align:top}th{background:#f5f7fa}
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


def case_study_table(exp: dict) -> pd.DataFrame:
    """Verified severe cases: model 2-year probability and within-origin rank at the last 3 origins before the event.
    "B" marks origins where the company was already in covenant-level breach on its latest accounts."""
    rows = []
    for c in exp.get("cases", []):
        row = {"Company": f"{c['name'].title()} ({c['ticker']})", "Event": f"{c['event_date'][:7]} {c['event_type']}"}
        if not c["scored"]:
            row["T-1"] = "not scored: no report in the data before the event (failed pre-FY2009 or before FY2012 origin)"
        for k, s in enumerate(reversed(c["scored"])):
            row[f"T-{k + 1}"] = (f"FY{s['origin']}: {pct(s['p2y'])} (rank {s['rank']}/{s['n']})"
                                 f"{' B' if s['in_breach'] else ''}")
        rows.append(row)
    return pd.DataFrame(rows).fillna("")


def build(path: Path = OUT / "report.html") -> Path:
    bt = OUT / "backtest"
    scores = pd.read_csv(bt / "scores.csv", dtype={"company": str})
    gen = pd.read_csv(bt / "generative.csv") if (bt / "generative.csv").exists() else pd.DataFrame()
    summ = pd.read_csv(bt / "summary.csv")
    base = json.loads((bt / "summary_meta.json").read_text())
    exp = json.loads((bt / "exploratory.json").read_text()) if (bt / "exploratory.json").exists() else {}
    cur = pd.read_csv(OUT / "current" / "scores.csv", dtype={"company": str})
    ops = json.loads((OUT / "ops.json").read_text()) if (OUT / "ops.json").exists() else {}
    cov = json.loads((OUT / "data_coverage.json").read_text()) if (OUT / "data_coverage.json").exists() else {}
    narrative = json.loads((OUT / "narrative.json").read_text()) if (OUT / "narrative.json").exists() else {}
    cur_cols = {"company": "Ticker", "name": "Name", "group": "Group", "fiscal_year": "Latest FY",
                "p_breach_1y": "P(stress) 1y", "p_breach_2y": "P(stress) 2y", "dtd": "Distance to distress",
                "nd_ebitda": "Net debt/EBITDA", "interest_cover": "Interest cover", "main_driver": "Main rule"}
    cur_fmt = {"P(stress) 1y": pct, "P(stress) 2y": pct, "Distance to distress": f2, "Net debt/EBITDA": f2,
               "Interest cover": f2}
    watch = cur[~cur["in_breach_now"].astype(bool)].head(20)[list(cur_cols)].rename(columns=cur_cols)
    breached = cur[cur["in_breach_now"].astype(bool)][list(cur_cols)].rename(columns=cur_cols)
    boot = pd.DataFrame(exp.get("bootstrap", []))
    if not boot.empty:
        boot = pd.DataFrame({"Comparison": "Model vs " + boot["b"].map(
            {"scorecard_2y": LABELS["scorecard"], "leverage_rank": LABELS["leverage_rank"],
             "altman_z2": LABELS["altman_z2"], "structural_lite_2y": LABELS["structural_lite"]}),
            "Company-origins": boot["n"], "AUC difference": boot["diff"].map(f3),
            "95% interval (company bootstrap)": boot["ci95"].map(lambda v: f"{v[0]:+.3f} to {v[1]:+.3f}"),
            "Share of resamples model ahead": boot["share_positive"].map(pct)})
    rc = exp.get("recalibration", {})
    recal_tbl = pd.DataFrame([
        {"Version": "Model, raw", "Mean predicted": pct(rc["mean_raw"]), "Brier": f3(rc["brier_raw"])},
        {"Version": "Model, recalibrated walk-forward", "Mean predicted": pct(rc["mean_recal"]),
         "Brier": f3(rc["brier_recal"])},
        {"Version": LABELS["scorecard"], "Mean predicted": "", "Brier": f3(rc["brier_scorecard"])},
        {"Version": "Base rate (no information)", "Mean predicted": pct(rc["base_rate"]), "Brier": f3(rc["base_brier"])},
    ]) if rc else pd.DataFrame()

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
             _table(case_study_table(exp)), narrative.get("cases_html", ""),
             "<h3>4.5 Exploratory analyses (after the pre-registered test; they do not change the result)</h3>",
             narrative.get("exploratory_html", ""),
             _table(boot) if not boot.empty else "",
             _table(recal_tbl) if not recal_tbl.empty else "",
             f'<p class="note">Recalibration evaluated on origins {rc.get("origins", [None])[0]}–'
             f'{rc.get("origins", [None])[-1]} ({rc.get("n", 0)} company-origins, {rc.get("onsets", 0)} onsets), '
             "fitted at each origin only on origins whose outcomes were known by its cutoff.</p>" if rc else "",
             "<h2>5. Today</h2>", narrative.get("today_html", ""),
             f"<h3>5.1 Not currently in breach: highest 2-year stress probability</h3>",
             _table(watch, cur_fmt),
             f"<h3>5.2 Already at covenant-level stress on latest accounts ({len(breached)} companies)</h3>",
             _table(breached, cur_fmt),
             '<p class="note">Full list: <code>output/current/scores.csv</code>; sampled paths (joint scenarios for '
             "portfolio use): <code>output/current/paths.parquet</code>.</p>",
             "<h2>6. Operating it</h2>", narrative.get("ops_html", ""),
             _table(pd.DataFrame(ops.get("table", []))) if ops.get("table") else "",
             "<h2>7. Limitations</h2>", narrative.get("limits_html", ""),
             "<h2>8. Decision requested and next steps</h2>", narrative.get("next_html", "")]
    path.write_text("\n".join(parts))
    return path
