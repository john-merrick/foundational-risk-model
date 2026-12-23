"""Three-page A4 v2 backtest tearsheet: deck/tearsheet_v2.html → deck/ASX_Risk_Foundation_v2_tearsheet.pdf.

Run from the repo root after `python -m arf.backtest_v2 summary` and `python -m arf.exploratory_v2`:
    uv run python deck/tearsheet_v2.py && node deck/print_pdf.js tearsheet_v2.html ASX_Risk_Foundation_v2_tearsheet.pdf
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pandas as pd

from tearsheet_v2_charts import AMBER, CORAL, INK, MUTED, SLATE, TEAL, auc_by_year, calibration, coverage

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "deck"
BT = ROOT / "output/v2/backtest"
S = json.loads((BT / "summary.json").read_text())
X = json.loads((BT / "exploratory.json").read_text())
G = json.loads((ROOT / "output/v2/gate_a.json").read_text())
NAMES = {"BBG": "Billabong", "DSH": "Dick Smith", "TEN": "Ten Network", "RCR": "RCR Tomlinson"}
COMMIT = subprocess.run(["git", "log", "-1", "--format=%h", "--", "output/v2/backtest/summary.json"], cwd=ROOT,
                        capture_output=True, text=True).stdout.strip()


def pct(v, d=0):
    return "–" if v is None or v != v else f"{100 * v:.{d}f}%"


def f3(v):
    return "–" if v is None or v != v else f"{v:.3f}"


def ci(b):
    return f"{b['diff']:+.3f} [{b['ci95'][0]:+.3f}, {b['ci95'][1]:+.3f}]"


def data_facts() -> dict:
    cov = pd.read_csv(ROOT / "data/asx/docs/coverage_h1.csv", dtype={"ticker": str})
    exp = cov[cov["expected"].astype(int).eq(1)]
    found = exp["status"].eq("found").sum()
    c = pd.concat([pd.read_csv(p, dtype={"ticker": str}) for p in (ROOT / "data/asx/covenants").glob("*.csv")])
    num = pd.to_numeric(c["threshold"], errors="coerce").notna() & c["metric"].isin(
        ["interest_cover", "leverage", "gearing"])
    spend_h1 = pd.read_csv(ROOT / "data/asx/extract_log_h1.csv")["est_cost"].sum()
    spend_cov = pd.read_csv(ROOT / "data/asx/covenants_log.csv")["est_cost"].sum()
    return dict(h1_found=int(found), h1_expected=len(exp), cov_reports=c.groupby(["ticker", "fiscal_year"]).ngroups,
                cov_numeric=int(num.sum()), cov_companies=int(c.loc[num, "ticker"].nunique()),
                spend=spend_h1 + spend_cov, spend_h1=spend_h1, spend_cov=spend_cov)


def main():
    D = data_facts()
    M = {r["scorer"]: r for r in S["metrics"]}
    C = S["criteria"]
    PB, V, RS, WC = X["post_burn_in"], X["v1_vs_v2"], X["raw_vs_scorecard"], X["within_cutoff"]
    n_pass = sum(v["passed"] for v in C.values())
    elig = [c for c in S["cases"] if c.get("scored") and not c["in_stress"]]
    scored = [c for c in S["cases"] if c.get("scored")]
    fits = X["calibration_fits"]
    logi = [f for f in fits if f["cal_mode"] == "logistic"]
    src = G["test_sources"]
    cls = {r["key"]: r for r in S["by_class"]}
    per = {r["key"]: r for r in S["by_period"]}

    def mark(ok):
        return f"<b style='color:{TEAL}'>PASS</b>" if ok else f"<b style='color:{CORAL}'>FAIL</b>"

    crit_rows = [
        ("1. Calibrated probabilities", "Brier below base rate and scorecard",
         f"{f3(C['1_brier']['model'])} vs base {f3(C['1_brier']['base'])}, scorecard {f3(C['1_brier']['scorecard'])}",
         C["1_brier"]["passed"]),
        ("2. Better ranking than scorecard", "AUC higher, 95% interval of difference &gt; 0",
         f"{f3(C['2_auc']['model'])} vs {f3(C['2_auc']['scorecard'])}; diff {ci(dict(diff=C['2_auc']['diff'], ci95=C['2_auc']['ci95']))}",
         C["2_auc"]["passed"]),
        ("3. Forecast ranges hold", "80% / 95% coverage within ±5 pts",
         f"{pct(C['3_intervals']['cov80'], 1)} / {pct(C['3_intervals']['cov95'], 1)} ({C['3_intervals']['n']:,} outcomes)",
         C["3_intervals"]["passed"]),
        ("4. Flags severe failures early", "&gt; half of not-yet-stressed cases in top fifth",
         f"{C['4_severe']['top_fifth']} of {C['4_severe']['eligible']} ({len(scored) - len(elig)} of {len(scored)} cases already in stress)",
         C["4_severe"]["passed"]),
        ("5. Fewer infrastructure false alarms", "Infra/utility stress share ≤ half of v1",
         f"{pct(C['5_infra']['v2_share'], 1)} vs {pct(C['5_infra']['v1_share'], 1)} (ratio {C['5_infra']['ratio']:.2f})",
         C["5_infra"]["passed"]),
    ]
    bench = [("v2 model (calibrated) — tested", M["model"]), ("v2 model, raw scores", M["model_raw"]),
             ("Accounting scorecard", M["scorecard"]), ("Altman Z''", M["altman_z2"]),
             ("Leverage rank", M["leverage_rank"])]
    cls_rows = [("Corporate", "corporate"), ("Resources", "resources"), ("Financial", "financial"),
                ("REIT", "reit"), ("Infrastructure", "infrastructure"), ("Utility", "utility")]

    html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
@page {{ size: A4; margin: 0 }}
* {{ box-sizing: border-box }}
body {{ margin: 0; font-family: Arial, Helvetica, sans-serif; color: {INK}; font-size: 8.4pt; line-height: 1.36 }}
.page {{ width: 210mm; height: 297mm; padding: 12mm 14mm 11mm; position: relative; page-break-after: always; overflow: hidden }}
.page:last-child {{ page-break-after: auto }}
h1 {{ font-family: Georgia, serif; font-weight: normal; font-size: 18pt; margin: 0 0 1mm }}
h2 {{ font-family: Georgia, serif; font-weight: normal; font-size: 11.5pt; margin: 4mm 0 1.5mm; color: {INK};
      border-bottom: 1.5pt solid {CORAL}; padding-bottom: 1mm }}
.kick {{ font-size: 7pt; letter-spacing: 1.4pt; color: {TEAL}; font-weight: bold }}
.sub {{ color: {SLATE}; margin: 0 0 2.5mm; font-size: 9pt }}
.kpis {{ display: flex; gap: 2.5mm; margin: 2mm 0 1mm }}
.kpi {{ flex: 1; border: 0.75pt solid #D9D4C7; border-radius: 2mm; padding: 2mm 2.5mm; background: #FAF8F3 }}
.kpi b {{ display: block; font-family: Georgia, serif; font-size: 14pt; font-weight: normal }}
.kpi span {{ font-size: 7pt; color: {SLATE} }}
.box {{ border-left: 2.5pt solid {CORAL}; background: #FBEFEA; padding: 2mm 3mm; margin: 2mm 0 }}
.box.teal {{ border-color: {TEAL}; background: #E6F2F2 }}
.box.amber {{ border-color: {AMBER}; background: #FDF4E6 }}
ol, ul {{ margin: 0; padding-left: 4.5mm }} li {{ margin-bottom: 0.9mm }}
table {{ border-collapse: collapse; width: 100%; font-size: 7.8pt; margin: 1mm 0 }}
th {{ background: {INK}; color: #fff; text-align: left; padding: 1mm 1.5mm; font-weight: bold }}
td {{ border-bottom: 0.5pt solid #D9D4C7; padding: 0.9mm 1.5mm; vertical-align: top }} td.r, th.r {{ text-align: right }}
.cols {{ display: flex; gap: 5mm }} .cols > div {{ flex: 1 }}
.foot {{ position: absolute; bottom: 6mm; left: 14mm; right: 14mm; font-size: 6.6pt; color: {MUTED};
         display: flex; justify-content: space-between }}
.muted {{ color: {SLATE} }} .small {{ font-size: 7pt }}
.tag {{ font-size: 6.5pt; font-weight: bold; letter-spacing: 0.8pt; padding: 0.3mm 1.2mm; border-radius: 1mm; color: #fff }}
.pre {{ background: {TEAL} }} .exp {{ background: {AMBER} }}
</style></head><body>

<div class="page">
<div class="kick">ASX RISK FOUNDATION MODEL · V2 BACKTEST TEARSHEET · 24 DECEMBER 2026</div>
<h1>v2 does not pass its pre-registered test</h1>
<p class="sub">Lender-specific covenant tests and half-yearly data make the model clearly better than v1, but it is not yet
clearly better than a simple accounting scorecard, and its calibration layer gave back the ranking gains.</p>

<div class="kpis">
 <div class="kpi"><span>Pre-registered criteria passed</span><b style="color:{CORAL}">{n_pass} of 5</b><span>forecast ranges only</span></div>
 <div class="kpi"><span>Ranking (AUC, 2-year), tested model</span><b style="color:{CORAL}">{M['model']['auc']:.3f}</b><span>scorecard {M['scorecard']['auc']:.3f} · raw scores {M['model_raw']['auc']:.3f}</span></div>
 <div class="kpi"><span>Probability error (Brier)</span><b style="color:{CORAL}">{M['model']['brier']:.3f}</b><span>base rate {S['base_brier']:.3f} · scorecard {M['scorecard']['brier']:.3f}</span></div>
 <div class="kpi"><span>v2 vs v1, same origins &amp; labels</span><b style="color:{TEAL}">{V['auc_v2_raw']:.2f} vs {V['auc_v1']:.2f}</b><span>AUC; difference {V['boot_v2raw_v1']['diff']:+.3f} [{V['boot_v2raw_v1']['ci95'][0]:+.3f}, {V['boot_v2raw_v1']['ci95'][1]:+.3f}]</span></div>
</div>

<div class="box"><b>Bottom line.</b> Walk-forward over {S['n_cutoffs']} half-year cutoffs (Apr 2013 – Oct 2024;
{S['n_evaluable']:,} company-half-years at risk, {S['onsets']} stress onsets), v2 passes 1 of the 5 criteria fixed before any
v2 result. The model's ranking is consistently a little ahead of the scorecard (raw AUC {RS['diff']:+.3f}, ahead in
{pct(RS['share_positive'])} of bootstrap resamples) but the lead is never statistically clear, and the walk-forward
calibration layer, needed for honest probabilities, flattened scores enough to put the tested model behind the scorecard
({C['2_auc']['diff']:+.3f}). <b>Recommendation:</b> do not deploy v2 probabilities; publish the method and negative result,
and fix calibration and the REIT/infrastructure tests in v3.</div>

<h2>Pre-registered success criteria (fixed 23 Dec 2026, protocol fixed 24 Dec, before any v2 result)</h2>
<table><tr><th>Criterion</th><th>Bar</th><th>Result</th><th>Verdict</th></tr>
{''.join(f"<tr><td><b>{a}</b></td><td>{b}</td><td>{c}</td><td>{mark(ok)}</td></tr>" for a, b, c, ok in crit_rows)}
</table>
<p class="muted small">All on the 2-year horizon, at-risk origins (not already in covenant-level stress) with a complete outcome window.
The tested model is the calibrated probability, as pre-registered.</p>

<h2>What v2 changed</h2>
<div class="cols"><div>
<ul>
<li><b>Lender-specific covenant tests.</b> Every financial covenant disclosed in {D['cov_reports']:,} annual reports was
extracted with page citations: {D['cov_numeric']:,} numeric thresholds from {D['cov_companies']} companies (40 of 44 audited
correct). Each company is tested against its own covenants where disclosed ({pct(src['company'])} of tests), otherwise
the median covenant of its class: corporate, resources, REIT, infrastructure, utility ({pct(src['class_default'])}).</li>
<li><b>REIT cover excludes revaluations.</b> Fair-value gains were extracted for 230 of 232 REIT annual reports.</li>
</ul></div><div>
<ul>
<li><b>Half-yearly data.</b> {D['h1_found']:,} of {D['h1_expected']:,} expected interim reports
({pct(D['h1_found'] / D['h1_expected'], 1)}) extracted; earnings on a trailing-twelve-month basis, never annualised
(audits: 63/63 manual, 99/100 random). Scores now update every six months.</li>
<li><b>Calibration layer</b> on past out-of-sample scores, fully walk-forward.</li>
<li><b>Cost:</b> US${D['spend']:.0f} of the US$500 extraction budget.</li>
</ul></div></div>
<div class="foot"><span>ASX Risk Foundation Model · v2 · fundamentals and official statistics only · results commit {COMMIT}</span><span>1 / 3</span></div>
</div>

<div class="page">
<div class="kick">DIAGNOSTICS: WHERE IT WORKS AND WHERE IT DOESN'T</div>
<div class="cols" style="margin-top:2mm"><div style="flex:1.1">
<h2 style="margin-top:0">All methods, same origins</h2>
<table><tr><th>Method</th><th class="r">AUC</th><th class="r">Within-cutoff AUC</th><th class="r">Top-10% capture</th><th class="r">Brier</th></tr>
{''.join(f"<tr><td>{n}</td><td class='r'>{f3(v['auc'])}</td><td class='r'>{f3(v['auc_within_cutoff'])}</td><td class='r'>{pct(v['top_decile_capture'])}</td><td class='r'>{f3(v.get('brier'))}</td></tr>" for n, v in bench)}
<tr><td class="muted">Constant at the realised rate</td><td class="r muted">0.500</td><td class="r muted">0.500</td><td class="r muted">10%</td><td class="r muted">{S['base_brier']:.3f}</td></tr>
</table>
<p class="muted small">Within-cutoff AUC compares companies scored at the same date. It is identical for raw and calibrated
scores ({M['model']['auc_within_cutoff']:.3f}, scorecard {M['scorecard']['auc_within_cutoff']:.3f}); the pooled gap comes from calibration.
Top-10% capture: share of onsets in each date's riskiest tenth.</p>
</div><div>
<h2 style="margin-top:0">Why calibration hurt</h2>
<ul>
<li>The layer is σ(a + b·logit p) fit on earlier dates. Its slope b was <b>{logi[0]['cal_b']:.2f}</b> when first fitted
(Oct 2015) and only reached <b>{max(f['cal_b'] for f in logi):.2f}</b> by 2024: it compressed scores towards the average.</li>
<li>Compression changes how dates compare with each other, so pooled ranking fell from {M['model_raw']['auc']:.3f} to {M['model']['auc']:.3f}.</li>
<li>Neither model nor scorecard tracks the cycle: correlation of yearly mean score with the realised rate is
{X['cycle_corr']['raw']:+.2f} (raw), {X['cycle_corr']['model']:+.2f} (calibrated), {X['cycle_corr']['scorecard']:+.2f} (scorecard).</li>
<li>Raw scores averaged {pct(M['model_raw']['mean_predicted'], 1)} vs a realised {pct(S['base_rate'], 1)}, much closer than v1
on its own labels (18.1% vs 12.7%): most of v1's over-prediction came from generic tests flagging infrastructure.</li>
</ul></div></div>

<div class="cols"><div>
<img src="data:image/png;base64,{calibration(S)}" style="width:100%">
<p class="muted small">Calibration: deciles of predicted probability against the realised stress rate.</p>
</div><div>
<img src="data:image/png;base64,{auc_by_year(S)}" style="width:100%">
<p class="muted small">Ranking by cutoff year: model vs scorecard, with onsets (bars).</p>
</div></div>

<div class="cols"><div style="flex:1.2">
<h2>By covenant class and period</h2>
<table><tr><th>Segment</th><th class="r">n</th><th class="r">Stress rate</th><th class="r">AUC model</th><th class="r">AUC scorecard</th></tr>
{''.join(f"<tr><td>{lab}</td><td class='r'>{cls[k]['n']:,}</td><td class='r'>{pct(cls[k]['rate'])}</td><td class='r'>{f3(cls[k].get('auc_model'))}</td><td class='r'>{f3(cls[k].get('auc_scorecard'))}</td></tr>" for lab, k in cls_rows if k in cls)}
<tr><td>Annual-report origins</td><td class='r'>{per['FY']['n']:,}</td><td class='r'>{pct(per['FY']['rate'])}</td><td class='r'>{f3(per['FY']['auc_model'])}</td><td class='r'>{f3(per['FY']['auc_scorecard'])}</td></tr>
<tr><td>Half-year origins</td><td class='r'>{per['H1']['n']:,}</td><td class='r'>{pct(per['H1']['rate'])}</td><td class='r'>{f3(per['H1']['auc_model'])}</td><td class='r'>{f3(per['H1']['auc_scorecard'])}</td></tr>
</table>
<p class="muted small">Infrastructure is where lender-specific tests help most (model {f3(cls['infrastructure']['auc_model'])} vs scorecard
{f3(cls['infrastructure']['auc_scorecard'])}). REITs are worse than chance: sampled REIT futures are tested on gearing only,
because the model does not generate revaluation-free interest cover. Half-year origins rank no better than annual ones.</p>
</div><div>
<h2>Verified failures</h2>
<table><tr><th>Company</th><th>Event</th><th>Last score before</th></tr>
{''.join(f"<tr><td>{NAMES.get(c['company'], c['company'])}</td><td>{c['event_date'][:7]}</td><td>rank {c['rank']} of {c['n']} · p {pct(c['p2y'])}</td></tr>" for c in elig)}
</table>
<p class="muted small">{len(scored) - len(elig)} of the {len(scored)} failures inside the test window were already in covenant-level stress at
their last cutoff before the event (e.g. Paladin, Virgin Australia, Arrium), so they count as caught early but
not as ranking wins. Of the four that looked healthy, only Ten Network was flagged; Dick Smith, RCR Tomlinson
and Billabong collapsed suddenly from apparently sound accounts.</p>
<img src="data:image/png;base64,{coverage(S)}" style="width:100%">
</div></div>
<div class="foot"><span>Detail: output/v2/backtest/summary.json, exploratory.json, scores.csv</span><span>2 / 3</span></div>
</div>

<div class="page">
<div class="kick">FOR THE RESEARCH PAPER</div>
<h2 style="margin-top:2mm">Claims the evidence supports</h2>
<table><tr><th style="width:44%">Claim</th><th>Evidence</th><th>Status</th></tr>
<tr><td>A small generative model of company accounts, trained without market data, ranks 2-year covenant-level stress
better than chance and than leverage or Altman Z''.</td><td>AUC {M['model_raw']['auc']:.3f} (raw) vs leverage {M['leverage_rank']['auc']:.3f},
Altman {M['altman_z2']['auc']:.3f}; {S['n_evaluable']:,} origins.</td><td><span class="tag pre">PRE-REG METRIC</span></td></tr>
<tr><td>It is not shown to beat a logistic scorecard on the same accounting ratios.</td><td>Calibrated {ci(dict(diff=C['2_auc']['diff'], ci95=C['2_auc']['ci95']))};
raw {ci(RS)}; after burn-in {ci(PB['auc_boot'])}.</td><td><span class="tag pre">PRE-REG</span></td></tr>
<tr><td>Lender-specific covenant labels and half-year data improve the generative model over v1.</td><td>Same {V['n']} origins and labels: v2 {V['auc_v2_raw']:.3f} vs v1
{V['auc_v1']:.3f}, {ci(V['boot_v2raw_v1'])}; Brier {V['brier_v2']:.3f} vs {V['brier_v1']:.3f}.</td><td><span class="tag exp">EXPLORATORY</span></td></tr>
<tr><td>The model's forecast distributions of the accounts are well calibrated.</td><td>{pct(C['3_intervals']['cov80'], 1)} / {pct(C['3_intervals']['cov95'], 1)} inside 80% / 95% ranges.</td><td><span class="tag pre">PRE-REG PASS</span></td></tr>
<tr><td>Once enough history exists (from Oct 2015), calibrated probabilities beat the scorecard and base rate on Brier and AUC, but not significantly.</td>
<td>Brier {PB['brier_model']:.4f} vs {PB['brier_scorecard']:.4f} (diff {PB['brier_boot']['diff']:+.4f} [{PB['brier_boot']['ci95'][0]:+.4f}, {PB['brier_boot']['ci95'][1]:+.4f}]);
AUC {PB['auc_model']:.3f} vs {PB['auc_scorecard']:.3f}.</td><td><span class="tag exp">EXPLORATORY</span></td></tr>
<tr><td>Disclosed covenants exist and can be machine-read at scale: thresholds cluster tightly by sector.</td><td>Corporate 3.0x EBITDA cover / 3.5x net
leverage; REIT 50% gearing / 2.0x cover; infrastructure 1.2x cover.</td><td><span class="tag pre">DATA</span></td></tr>
</table>

<div class="cols"><div>
<h2>Why it failed: mechanisms to discuss</h2>
<ol>
<li><b>Calibration from scarce history</b> shrank scores (slope {logi[0]['cal_b']:.2f}–{max(f['cal_b'] for f in logi):.2f}), trading ranking for
level accuracy; the 2013–15 burn-in used an intercept-only rule.</li>
<li><b>Path tests weaker than label tests:</b> REIT revaluation-free cover is not generated, so REIT futures cannot breach the
cover covenant that defines realised REIT stress.</li>
<li><b>Infrastructure default from one company:</b> the 4.8x leverage default comes from Chorus alone, so APA, Transurban and
Dalrymple Bay breach every year (criterion 5).</li>
<li><b>Sudden collapses are invisible in accounts:</b> 3 of 4 healthy-looking failures were missed.</li>
<li><b>Half-year origins add timeliness, not accuracy.</b></li>
</ol></div><div>
<h2>Threats to validity</h2>
<ul>
<li>No unseen period: v2 reuses the FY2008–26 history seen in v1 (stated in advance).</li>
<li>Covenant class defaults are medians over the full history (frozen once, not point-in-time).</li>
<li>Rules changed after seeing label shares, all logged in SPEC_v2 §8: REIT generic tests, Atlas Arteria exemption, covenant row cleaning.</li>
<li>Overlapping 2-year windows across half-year origins; inference uses company-cluster bootstrap.</li>
<li>Survivorship: current ASX 200 plus 25 verified distress cases.</li>
<li>Labels are covenant-level stress from accounts, not defaults; only 26 verified severe cases.</li>
</ul></div></div>

<div class="box teal"><b>Suggested paper structure.</b> (1) Problem: credit-stress early warning without market data.
(2) Data: LLM extraction of filings with page-level provenance and audits; machine-read covenants. (3) Model: pretrained
generative model of accounts; covenant engine on sampled futures. (4) Pre-registered evaluation protocol. (5) Results:
v1, v2, benchmarks; negative result on the primary test. (6) Diagnostics: calibration trade-off, sector effects, sudden
collapses. (7) Limitations and v3.</div>
<div class="box amber"><b>v3 candidates (to pre-register before testing):</b> calibrate within covenant class with
stronger pooling or fix b = 1; generate the fair-value line so REIT futures face their real covenant; require ≥ 3
companies per class default; add debt-maturity and refinancing events; test whether the model adds to the scorecard
(combined model) rather than replacing it.</div>
<div class="foot"><span>Pre-registration: SPEC_v2.md §6, §9 and change log §8 (git history timestamps)</span><span>3 / 3</span></div>
</div>
</body></html>"""
    (DECK / "tearsheet_v2.html").write_text(html)
    print(DECK / "tearsheet_v2.html")


if __name__ == "__main__":
    main()
