"""Two-page A4 tearsheet (deck/tearsheet.html → deck/ASX_Risk_Foundation_tearsheet.pdf via deck/print_pdf.js).

Run from the repo root after deck/build_data.py:
    uv run python deck/tearsheet.py && node deck/print_pdf.js
"""
from __future__ import annotations

import base64
import io
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from arf import pipeline as P  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "deck"
D = json.loads((DECK / "data.json").read_text())
TEAL, CORAL, AMBER, INK, SLATE, MUTED = "#1F8A8A", "#E4572E", "#F2A541", "#14213D", "#3D4A5C", "#9AA5B1"
DRIVERS = [("interest_cover", "Interest cover (EBIT / net interest)", "x"),
           ("nd_ebitda", "Net debt / EBITDA", "x"), ("gearing", "Gearing (net debt / assets)", "%"),
           ("equity_assets", "Equity / assets", "%"), ("ebitda_margin", "EBITDA margin", "%"),
           ("cash_assets", "Cash / assets", "%"), ("cfo_rev", "Operating cash flow / revenue", "%")]
EVENTS = [("ev_capital_raise", "Equity raise in the year"), ("ev_going_concern", "Going-concern warning")]


def pct(v, d=0):
    return "–" if v is None else f"{100 * v:.{d}f}%"


def drivers() -> tuple[list[dict], list[dict], dict]:
    """Non-financials, all backtest origins: medians in the riskiest vs safest fifth of model score (within each
    origin year) and Spearman rank correlation with the score."""
    s = pd.read_csv(ROOT / "output/backtest/scores.csv", dtype={"company": str})
    d = s.merge(P.frames_at(None), on=["company", "fiscal_year", "group"], how="left")
    d = d[d["group"].eq("nonfin")]
    d["q"] = d.groupby("origin_year")["model_p_breach_2y"].transform(
        lambda x: pd.qcut(x.rank(method="first"), 5, labels=False))
    rows = []
    for f, label, unit in DRIVERS:
        x = d[[f, "model_p_breach_2y"]].dropna()
        rho = x[f].rank().corr(x["model_p_breach_2y"].rank())
        top, bot = d.loc[d["q"].eq(4), f].median(), d.loc[d["q"].eq(0), f].median()
        fmt = (lambda v: f"{v:.1f}x") if unit == "x" else (lambda v: f"{100 * v:.0f}%")
        rows.append(dict(label=label, rho=rho, top=fmt(top), bottom=fmt(bot)))
    ev = [dict(label=label, top=d.loc[d["q"].eq(4), e].mean(), bottom=d.loc[d["q"].eq(0), e].mean()) for e, label in EVENTS]
    nb = d[~d["breach_at_origin"].astype(bool)][["interest_cover", "model_p_breach_2y"]].dropna()
    extra = dict(top_in_breach=d.loc[d["q"].eq(4), "breach_at_origin"].mean(),
                 rho_cover_not_breached=nb["interest_cover"].rank().corr(nb["model_p_breach_2y"].rank()))
    return rows, ev, extra


def sparks() -> str:
    fig, axes = plt.subplots(1, 3, figsize=(7.4, 1.55), dpi=220, sharey=True)
    for ax, role in zip(axes, ("high", "volatile", "low")):
        st = D["stocks"][role]
        x = st["origins"]
        ax.plot(x, st["p2y"], color=TEAL, lw=1.8, marker="o", ms=2.5, label="Model")
        ax.plot(x, st["scorecard"], color=AMBER, lw=1.2, ls="--", label="Scorecard")
        ax.set_title(f"{st['name'].replace(' Limited', '').replace(' Ltd', '')} ({st['ticker']})", fontsize=7.5,
                     color=INK, loc="left")
        ax.set_ylim(0, 1.02)
        ax.set_yticks([0, 0.5, 1], ["0%", "50%", "100%"])
        ax.set_xticks([2012, 2016, 2020, 2023], ["FY12", "FY16", "FY20", "FY23"])
        ax.tick_params(labelsize=6, colors=SLATE, length=2)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        for sp in ("left", "bottom"):
            ax.spines[sp].set_color(MUTED)
    axes[2].legend(fontsize=6.5, frameon=False, loc="upper right")
    fig.tight_layout(pad=0.4)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", transparent=True)
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode()


def main():
    S, M, SC, LV = D["summary"], D["summary"]["model"], D["summary"]["scorecard"], D["summary"]["leverage_rank"]
    RC = D["exploratory"]["recalibration"]
    boot = {b["b"]: b for b in D["exploratory"]["bootstrap"]}
    rows, ev, extra = drivers()
    H, L, V = D["stocks"]["high"], D["stocks"]["low"], D["stocks"]["volatile"]
    rk = lambda st, y: f"{st['rank'][st['origins'].index(y)]} of {st['n'][st['origins'].index(y)]}"  # noqa: E731
    cov = lambda st, y: st["interest_cover"][st["fy"].index(y)]  # noqa: E731
    watch = D["today"]["watch"][:6]
    bench = [("Foundation model", M), ("Accounting scorecard", SC), ("Altman Z''", S["altman_z2"]),
             ("Own-history resampling", S["structural_lite"]), ("Leverage rank", LV)]

    html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
@page {{ size: A4; margin: 0 }}
* {{ box-sizing: border-box }}
body {{ margin: 0; font-family: Arial, Helvetica, sans-serif; color: {INK}; font-size: 8.6pt; line-height: 1.38 }}
.page {{ width: 210mm; height: 297mm; padding: 13mm 14mm 11mm; position: relative; page-break-after: always; overflow: hidden }}
.page:last-child {{ page-break-after: auto }}
h1 {{ font-family: Georgia, serif; font-weight: normal; font-size: 19pt; margin: 0 0 1mm }}
h2 {{ font-family: Georgia, serif; font-weight: normal; font-size: 11.5pt; margin: 4.5mm 0 1.5mm; color: {INK};
      border-bottom: 1.5pt solid {CORAL}; padding-bottom: 1mm }}
.kick {{ font-size: 7pt; letter-spacing: 1.4pt; color: {TEAL}; font-weight: bold }}
.sub {{ color: {SLATE}; margin: 0 0 3mm; font-size: 9pt }}
.kpis {{ display: flex; gap: 2.5mm; margin: 2mm 0 1mm }}
.kpi {{ flex: 1; border: 0.75pt solid #D9D4C7; border-radius: 2mm; padding: 2mm 2.5mm; background: #FAF8F3 }}
.kpi b {{ display: block; font-family: Georgia, serif; font-size: 14pt; font-weight: normal }}
.kpi span {{ font-size: 7pt; color: {SLATE} }}
.box {{ border-left: 2.5pt solid {CORAL}; background: #FBEFEA; padding: 2mm 3mm; margin: 2mm 0 }}
.box.teal {{ border-color: {TEAL}; background: #E6F2F2 }}
ol, ul {{ margin: 0; padding-left: 4.5mm }} li {{ margin-bottom: 1mm }}
table {{ border-collapse: collapse; width: 100%; font-size: 8pt; margin: 1mm 0 }}
th {{ background: {INK}; color: #fff; text-align: left; padding: 1.1mm 1.6mm; font-weight: bold }}
td {{ border-bottom: 0.5pt solid #D9D4C7; padding: 1mm 1.6mm }} td.r, th.r {{ text-align: right }}
.cols {{ display: flex; gap: 5mm }} .cols > div {{ flex: 1 }}
.bar {{ display: inline-block; height: 2.2mm; background: {TEAL}; vertical-align: middle }}
.ex {{ border: 0.75pt solid #D9D4C7; border-radius: 2mm; padding: 2mm 2.5mm; flex: 1 }}
.ex b.t {{ font-size: 9pt }} .tag {{ font-size: 6.8pt; font-weight: bold; letter-spacing: 1pt }}
.foot {{ position: absolute; bottom: 6mm; left: 14mm; right: 14mm; font-size: 6.6pt; color: {MUTED};
         display: flex; justify-content: space-between }}
.muted {{ color: {SLATE} }}
</style></head><body>

<div class="page">
<div class="kick">ASX RISK FOUNDATION MODEL · V1 TEARSHEET · 17 DECEMBER 2026</div>
<h1>Forward credit-stress risk for the ASX 200, from filings alone</h1>
<p class="sub">A small generative model writes each company's possible next two years of accounts; coded lender tests turn
them into a probability of covenant-level stress. No share prices are used.</p>

<div class="kpis">
 <div class="kpi"><span>Ranking accuracy (AUC, 2-year)</span><b style="color:{TEAL}">{M['auc']:.2f}</b><span>scorecard {SC['auc']:.2f} · leverage {LV['auc']:.2f}</span></div>
 <div class="kpi"><span>Predicted vs actual stress rate</span><b style="color:{CORAL}">{pct(M['mean_predicted'])} / {pct(D['meta']['base_rate'])}</b><span>runs high: needs calibration</span></div>
 <div class="kpi"><span>Forecast ranges hold</span><b style="color:{TEAL}">{pct(D['coverage80'])}</b><span>of outcomes in 80% range</span></div>
 <div class="kpi"><span>Cost to build 19 years of data</span><b>US$275</b><span>~US$18 per reporting season</span></div>
</div>
<div class="box"><b>Bottom line.</b> Walk-forward over FY2012–FY2023 ({int(M['n']):,} company-years, {int(M['onsets'])} stress
onsets), it ranks risky companies better than every benchmark we tested, but its probabilities run too high, so it
fails the calibration test we set before seeing results (Brier {M['brier']:.3f} vs {D['meta']['base_brier']:.3f}).
Rescaling on past outcomes fixes this ({RC['brier_recal']:.3f}; exploratory). <b>Ask:</b> approve v2 to make it decision-grade.</div>

<h2>How it is calculated</h2>
<ol>
<li><b>Read the filings.</b> Every ASX 200 annual report since FY2008 ({D['coverage']['Annual reports found / expected'].split(' (')[0]} found), plus 25 companies that later failed. A language model extracts ~50 line items, each cited to its page; code checks they reconcile ({D['coverage']['Random audit: values confirmed by independent re-read of cited page'].split(' (')[1].rstrip(')')} of randomly audited values confirmed).</li>
<li><b>Describe each company-year as a sentence:</b> 24 ratios (margins, leverage, interest cover, cash conversion…), 8 events (raises, covenant waivers, going-concern warnings, administrations) and the macro backdrop.</li>
<li><b>Learn how companies evolve:</b> a 5.2-million-parameter transformer, trained first on 11,000 US companies' SEC filings, then on ASX reports. At every backtest date it only sees data published before that date.</li>
<li><b>Write 500 possible futures</b> for each company over the next two years, each under a historical macro scenario shared across companies.</li>
<li><b>Apply lender tests in code</b> to every future: net debt/EBITDA &gt; 4x; EBITDA ≤ 0 or interest cover &lt; 1.5x while indebted; REIT gearing &gt; 45%; losses or a 25% capital fall for financials; administration, covenant waiver or going-concern warning. <b>Risk score = share of futures that breach.</b></li>
</ol>

<h2>What moves the needle</h2>
<div class="cols"><div style="flex:1.45">
<table><tr><th>Input (non-financials)</th><th class="r">Riskiest fifth</th><th class="r">Safest fifth</th><th>Link to score</th></tr>
{''.join(f"<tr><td>{r['label']}</td><td class='r'>{r['top']}</td><td class='r'>{r['bottom']}</td><td><span class='bar' style='width:{abs(r['rho']) * 26:.1f}mm;background:{TEAL if r['rho'] < 0 else CORAL}'></span> {r['rho']:+.2f}</td></tr>" for r in rows)}
{''.join(f"<tr><td>{e['label']}</td><td class='r'>{pct(e['top'])}</td><td class='r'>{pct(e['bottom'])}</td><td class='muted'>share of company-years</td></tr>" for e in ev)}
</table>
<p class="muted" style="font-size:7pt">Medians across all backtest years; link = rank correlation with the model score (red: higher value, higher risk; teal: higher value, lower risk).</p>
</div><div>
<ul>
<li><b>Interest cover is the single biggest driver</b>, then debt relative to earnings and assets. Even among companies not yet in breach, cover alone correlates {extra['rho_cover_not_breached']:+.2f} with the score.</li>
<li><b>Thin margins and weak cash conversion</b> widen the spread of futures, so more paths cross a test.</li>
<li><b>Events add risk:</b> recent equity raises and going-concern warnings are far more common at the top.</li>
<li>{pct(extra['top_in_breach'])} of the riskiest fifth were already in breach on their latest accounts. The model's edge is ranking the rest.</li>
<li>Today the main test driving risk is interest cover for most flagged names.</li>
</ul></div></div>
<div class="foot"><span>ASX Risk Foundation Model · v1 · fundamentals and official statistics only</span><span>1 / 2</span></div>
</div>

<div class="page">
<div class="kick">WHAT IT PREDICTS AND HOW IT HAS PERFORMED</div>
<h2 style="margin-top:2mm">What is predicted</h2>
<div class="cols"><div>
<ul>
<li><b>P(stress) within 1 and 2 years</b> for every ASX 200 company: the share of 500 simulated futures that breach a lender test.</li>
<li><b>Distance to distress:</b> how far the typical future sits from the nearest test, in units of the spread of futures.</li>
<li><b>Main test</b> behind the risk (interest cover, leverage, losses, events), so each score is explainable.</li>
<li><b>Joint scenarios</b> across companies for portfolio use (how many names get into trouble together).</li>
</ul></div><div>
<table><tr><th>Method (FY2012–FY2023)</th><th class="r">AUC</th><th class="r">Brier</th></tr>
{''.join(f"<tr><td>{n}</td><td class='r'>{v['auc']:.3f}</td><td class='r'>{'' if v.get('brier') is None else f'{v['brier']:.3f}'}</td></tr>" for n, v in bench)}
<tr><td class="muted">Guessing the average rate</td><td class="r muted">0.500</td><td class="r muted">{D['meta']['base_brier']:.3f}</td></tr>
</table>
<p class="muted" style="font-size:7pt">AUC: chance a company that became stressed was ranked above one that didn't. Lead over leverage, Altman and own-history is statistically clear; over the scorecard (+{boot['scorecard_2y']['diff']:.3f}) not yet.</p>
</div></div>
<div class="box teal"><b>How to read it.</b> Use it as a ranking at a point in time. It does not forecast how many companies
will be stressed next year, and raw probabilities overstate levels (riskiest tenth: {pct(D['calibration']['predicted'][9])} predicted vs
{pct(D['calibration']['realised'][9])} actual) until calibration is built in.</div>

<h2>Three examples</h2>
<img src="data:image/png;base64,{sparks()}" style="width:100%">
<div class="cols" style="gap:3mm;margin-top:1mm">
<div class="ex"><div class="tag" style="color:{CORAL}">HIGH END</div><b class="t">Paladin Energy (PDN)</b><br>
Ranked {rk(H, 2014)} (FY14) and {rk(H, 2016)} (FY16) as negative earnings and heavy debt built up; the scorecard put it at
{pct(H['scorecard'][3])}–{pct(H['scorecard'][4])}. Administrators were appointed in July 2017. Today {pct(H['now']['p2y'])}: net cash but interest
cover {cov(H, H['now']['fy']):.1f}x during the Langer Heinrich restart.</div>
<div class="ex"><div class="tag" style="color:{AMBER}">MOST VOLATILE</div><b class="t">BlueScope (BSL)</b><br>
{pct(V['p2y'][0])} in FY12 with interest cover {cov(V, 2012):.1f}x after the steel downturn; {pct(V['p2y'][4])} by FY16 as cover recovered
to {cov(V, 2016):.0f}x; net cash from FY18; a COVID bump to {pct(V['p2y'][8])} in FY20. Today {pct(V['now']['p2y'])}. The scorecard sat at 9–18%
throughout, missing both the danger and the recovery.</div>
<div class="ex"><div class="tag" style="color:{TEAL}">LOW END</div><b class="t">TechnologyOne (TNE)</b><br>
{pct(min(L['p2y']))}–{pct(max(L['p2y']))} every year (rank {rk(L, 2022)} in FY22): net cash throughout, EBITDA margin up from
~20% to ~47%, no distress events. Today {pct(L['now']['p2y'])}. The model does not invent risk where the accounts show none.</div>
</div>

<div class="cols" style="margin-top:2mm"><div style="flex:1.25">
<h2>Today: watchlist (not yet in breach)</h2>
<table><tr><th>Company</th><th class="r">P 2y</th><th class="r">ND/EBITDA</th><th class="r">Cover</th></tr>
{''.join(f"<tr><td>{w['name'].replace(' Limited', '').replace(' Ltd', '')} ({w['ticker']})</td><td class='r'>{pct(w['p2y'])}</td><td class='r'>{'–' if w['nd'] is None else f'{w['nd']:.1f}x'}</td><td class='r'>{'–' if w['cover'] is None else f'{w['cover']:.1f}x'}</td></tr>" for w in watch)}
</table>
<p class="muted" style="font-size:7pt">{D['today']['n_breach']} further companies are already at covenant-level stress, mostly leveraged infrastructure where lenders accept more debt than the generic 4x test (a v1 limitation).</p>
</div><div>
<h2>Limits and next step</h2>
<ul>
<li>Generic lender tests over-flag infrastructure and utilities.</li>
<li>Only 15 verified failures in the test window; it missed sudden collapses (Dick Smith, RCR Tomlinson).</li>
<li>Annual data only; survivorship in the universe.</li>
<li><b>v2:</b> sector-specific covenants and debt maturities, half-yearly data, calibration, and a feed into the portfolio optimiser, judged against success criteria fixed in advance.</li>
</ul></div></div>
<div class="foot"><span>Full detail: output/report.html and the sign-off deck · reproducible from the repo</span><span>2 / 2</span></div>
</div>
</body></html>"""
    (DECK / "tearsheet.html").write_text(html)
    print(DECK / "tearsheet.html")


if __name__ == "__main__":
    main()
