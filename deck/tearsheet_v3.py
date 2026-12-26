"""Four-page A4 v3 tearsheet: deck/tearsheet_v3.html → deck/ASX_Risk_Foundation_v3_tearsheet.pdf.

Run from the repo root after `python -m arf.evaluate_v3` (and `python -m arf.prospective_v3`):
    uv run python deck/tearsheet_v3.py && node deck/print_pdf.js tearsheet_v3.html ASX_Risk_Foundation_v3_tearsheet.pdf
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from tearsheet_v2 import pct, f3
from tearsheet_v2_charts import AMBER, CORAL, INK, MUTED, SLATE, TEAL
from tearsheet_v3_charts import dispersion, event_time, lead_tradeoff

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "deck"
S = json.loads((ROOT / "output/v3/backtest/summary.json").read_text())
PRO = ROOT / "output/v3/prospective/manifest.json"
COMMIT = subprocess.run(["git", "log", "-1", "--format=%h", "--", "output/v3/backtest/summary.json"], cwd=ROOT,
                        capture_output=True, text=True).stdout.strip()
NAMES = {"BBG": "Billabong", "DSH": "Dick Smith", "RCR": "RCR Tomlinson", "TEN": "Ten Network", "EHL": "Emeco",
         "AGO": "Atlas Iron", "DML": "Mineral Deposits", "RFG": "Retail Food Group"}


def ci(diff, c):
    z = lambda v: v + 0.0 if round(v, 3) != 0 else 0.0  # noqa: E731  (no "-0.000")
    return f"{z(diff):+.3f} [{z(c[0]):+.3f}, {z(c[1]):+.3f}]"


def mark(ok):
    return f"<b style='color:{TEAL}'>PASS</b>" if ok else f"<b style='color:{CORAL}'>FAIL</b>"


def main():
    C = S["criteria"]
    M = {r["scorer"]: r for r in S["metrics"]}
    P, L = S["predictability"], S["leverage"]
    A = {r["variant"]: r for r in S["ablations"]}
    cls = {r["cls"]: r for r in S["by_class"]}
    n_pass = sum(bool(v["passed"]) if not isinstance(v["passed"], str) else v["passed"] == "True" for v in C.values())
    pro = json.loads(PRO.read_text()) if PRO.exists() else None
    hz = {r["window"]: r for r in P["horizon_auc"]}
    lt = {r["threshold"]: r for r in P["lead_vs_false_alarm"]}
    gs = {r["kind"]: r for r in P["gradual_vs_sudden"]}
    op, ce, st, mb = L["operating_leverage"], L["cover_elasticity"], L["structural"], L["macro_beta"]
    disp = {r["feature"]: r for r in L["dispersion"]}
    ptm = L["passthrough_by_maturity"]

    crit_rows = [
        ("1. Calibrated probabilities", "Brier below base rate and scorecard",
         f"{f3(C['1_brier']['model'])} vs base {f3(C['1_brier']['base'])}, scorecard {f3(C['1_brier']['scorecard'])}",
         C["1_brier"]["passed"]),
        ("2. Better ranking than scorecard", "AUC higher, 95% interval &gt; 0",
         f"{f3(C['2_auc_vs_scorecard']['model'])} vs {f3(C['2_auc_vs_scorecard']['scorecard'])}; "
         f"{ci(C['2_auc_vs_scorecard']['diff'], C['2_auc_vs_scorecard']['ci95'])}", C["2_auc_vs_scorecard"]["passed"]),
        ("3. Forecast ranges hold", "80% / 95% coverage within ±5 pts",
         f"{pct(C['3_intervals']['cov80'], 1)} / {pct(C['3_intervals']['cov95'], 1)}", C["3_intervals"]["passed"]),
        ("4. Better than v2", "AUC higher on same origins, interval &gt; 0",
         f"{f3(C['4_vs_v2']['v3'])} vs {f3(C['4_vs_v2']['v2'])}; {ci(C['4_vs_v2']['diff'], C['4_vs_v2']['ci95'])}",
         C["4_vs_v2"]["passed"]),
        ("5. No penalty where data was missing", "AUC ≥ scorecard where v2 EBITDA was blank",
         f"{f3(C['5_gap_parity']['model'])} vs {f3(C['5_gap_parity']['scorecard'])} ({C['5_gap_parity']['n']} origins)",
         C["5_gap_parity"]["passed"]),
    ]
    ok = lambda v: v is True or v == "True"  # noqa: E731
    crit_rows = [(a, b, c, ok(d)) for a, b, c, d in crit_rows]
    bench = [("v3 model (tested)", M["v3 model"]), ("v2 model, same labels", M["v2 model (v3 labels)"]),
             ("Scorecard, same new data", M["scorecard (v3 features)"]), ("Scorecard, v2 data", M["scorecard (v2 features)"]),
             ("Altman Z''", M["Altman Z''"]), ("Leverage rank", M["leverage rank"])]
    abl = [("Gap-fill extraction + D&amp;A imputation", "minus gap fill and D&A imputation"),
           ("Debt-maturity tokens (re-pretrained)", "minus debt-maturity tokens"),
           ("Rate pass-through", "minus rate pass-through"), ("Regime-weighted macro scenarios", "minus regime-weighted scenarios"),
           ("Post-period event tokens", "minus post-period event tokens"), ("EBITDA fill in simulated futures", "minus EBITDA fill in paths")]
    cases = [c for c in P["cases"] if c["company"] in ("DSH", "RCR", "BBG", "EHL", "AGO", "RFG", "DML")]

    def case_row(c):
        cells = []
        for p in c["path"]:
            cells.append("<span style='color:%s'>stress</span>" % CORAL if p["in_stress"] else
                         f"{100 * p['pct']:.0f}th" if p["pct"] is not None else "–")
        return f"<tr><td>{NAMES.get(c['company'], c['company'])}</td><td>{c['event_date'][:7]}</td><td>{' → '.join(cells)}</td></tr>"

    html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
@page {{ size: A4; margin: 0 }}
* {{ box-sizing: border-box }}
body {{ margin: 0; font-family: Arial, Helvetica, sans-serif; color: {INK}; font-size: 8.3pt; line-height: 1.35 }}
.page {{ width: 210mm; height: 297mm; padding: 12mm 14mm 11mm; position: relative; page-break-after: always; overflow: hidden }}
.page:last-child {{ page-break-after: auto }}
h1 {{ font-family: Georgia, serif; font-weight: normal; font-size: 18pt; margin: 0 0 1mm }}
h2 {{ font-family: Georgia, serif; font-weight: normal; font-size: 11.5pt; margin: 3.5mm 0 1.5mm; border-bottom: 1.5pt solid {CORAL}; padding-bottom: 1mm }}
.kick {{ font-size: 7pt; letter-spacing: 1.4pt; color: {TEAL}; font-weight: bold }}
.sub {{ color: {SLATE}; margin: 0 0 2.5mm; font-size: 9pt }}
.kpis {{ display: flex; gap: 2.5mm; margin: 2mm 0 1mm }}
.kpi {{ flex: 1; border: 0.75pt solid #D9D4C7; border-radius: 2mm; padding: 2mm 2.5mm; background: #FAF8F3 }}
.kpi b {{ display: block; font-family: Georgia, serif; font-size: 14pt; font-weight: normal }}
.kpi span {{ font-size: 7pt; color: {SLATE} }}
.box {{ border-left: 2.5pt solid {CORAL}; background: #FBEFEA; padding: 2mm 3mm; margin: 2mm 0 }}
.box.teal {{ border-color: {TEAL}; background: #E6F2F2 }} .box.amber {{ border-color: {AMBER}; background: #FDF4E6 }}
ol, ul {{ margin: 0; padding-left: 4.5mm }} li {{ margin-bottom: 0.8mm }}
table {{ border-collapse: collapse; width: 100%; font-size: 7.7pt; margin: 1mm 0 }}
th {{ background: {INK}; color: #fff; text-align: left; padding: 1mm 1.5mm }}
td {{ border-bottom: 0.5pt solid #D9D4C7; padding: 0.85mm 1.5mm; vertical-align: top }} td.r, th.r {{ text-align: right }}
.cols {{ display: flex; gap: 5mm }} .cols > div {{ flex: 1 }}
.foot {{ position: absolute; bottom: 6mm; left: 14mm; right: 14mm; font-size: 6.6pt; color: {MUTED}; display: flex; justify-content: space-between }}
.muted {{ color: {SLATE} }} .small {{ font-size: 7pt }}
.v {{ font-weight: bold }} .yes {{ color: {TEAL} }} .no {{ color: {CORAL} }} .part {{ color: {AMBER} }}
</style></head><body>

<div class="page">
<div class="kick">ASX RISK FOUNDATION MODEL · V3 BACKTEST TEARSHEET · DECEMBER 2026</div>
<h1>v3 beats the scorecard; it misses the pre-registered bar by one criterion</h1>
<p class="sub">Fixing the data gaps behind the missed failures produced the first statistically clear lead over an accounting
scorecard. The macro and debt-maturity mechanisms added almost nothing.</p>
<div class="kpis">
 <div class="kpi"><span>Pre-registered criteria passed</span><b style="color:{AMBER}">{n_pass} of 5</b><span>fails only "better than v2"</span></div>
 <div class="kpi"><span>Ranking vs scorecard (AUC)</span><b style="color:{TEAL}">{C['2_auc_vs_scorecard']['model']:.3f}</b><span>scorecard {C['2_auc_vs_scorecard']['scorecard']:.3f}; lead {ci(C['2_auc_vs_scorecard']['diff'], C['2_auc_vs_scorecard']['ci95'])}</span></div>
 <div class="kpi"><span>Probability error (Brier)</span><b style="color:{TEAL}">{C['1_brier']['model']:.3f}</b><span>base {C['1_brier']['base']:.3f} · scorecard {C['1_brier']['scorecard']:.3f}</span></div>
 <div class="kpi"><span>Warning before stress (top 20%)</span><b>{pct(lt['top 20%']['capture'])}</b><span>caught · median {lt['top 20%']['median_lead_months']:.0f} months ahead</span></div>
</div>
<div class="box"><b>Bottom line.</b> Walk-forward over {S['n_cutoffs']} half-year cutoffs ({S['n_evaluable']:,} company-half-years at risk,
{S['onsets']} stress onsets), v3 passes 4 of 5 criteria fixed on 24 Dec before any v3 data or result. It is the first version whose
lead over the accounting scorecard is statistically clear, and its probabilities beat both the base rate and the scorecard.
It misses criterion 4: the gain over v2 on identical origins ({ci(C['4_vs_v2']['diff'], C['4_vs_v2']['ci95'])}) is not clear of zero.
Part of the scorecard gap comes from the pre-registered label fixes, which lower the scorecard too: on the same labels v2
also leads it, though not significantly ({ci(0.034, [-0.022, 0.088])}). <b>Recommendation:</b> treat v3 as a credible ranking tool for
watchlists, not yet as decision-grade probabilities; confirm on the frozen prospective test.</div>
<h2>Pre-registered criteria (SPEC_v3 §8, frozen 24 Dec 2026)</h2>
<table><tr><th>Criterion</th><th>Bar</th><th>Result</th><th>Verdict</th></tr>
{''.join(f"<tr><td><b>{a}</b></td><td>{b}</td><td>{c}</td><td>{mark(o)}</td></tr>" for a, b, c, o in crit_rows)}
</table>
<div class="cols"><div>
<h2>All methods, identical origins and labels</h2>
<table><tr><th>Method</th><th class="r">AUC</th><th class="r">Same-date AUC</th><th class="r">Top-10% capture</th><th class="r">Brier</th></tr>
{''.join(f"<tr><td>{n}</td><td class='r'>{f3(v['auc'])}</td><td class='r'>{f3(v['auc_within'])}</td><td class='r'>{pct(v['top_decile_capture'])}</td><td class='r'>{f3(v.get('brier'))}</td></tr>" for n, v in bench)}
</table></div><div>
<h2>What v3 changed</h2>
<ul>
<li><b>EBITDA gaps:</b> 1,235 reports re-read for D&amp;A, finance costs, impairment and EBIT (US$31; 44/50 audited correct),
plus point-in-time D&amp;A imputation. EBITDA now available for 92% of annual and 86% of half-year non-financial frames (was 80% / 64%).</li>
<li><b>Post-period events:</b> going-concern opinions, suspensions and emergency raises published by the cutoff now count.</li>
<li><b>Debt maturity:</b> current-debt share and current debt ÷ liquidity, as new model tokens (SEC pretraining re-run).</li>
<li><b>Macro:</b> scenarios weighted to periods like today; interest cost repriced along each scenario's rate path.</li>
<li><b>Calibration:</b> intercept-only, keeping each date's ranking (v2's layer flattened scores).</li>
</ul></div></div>
<div class="foot"><span>ASX Risk Foundation Model · v3 · fundamentals and official statistics only · results commit {COMMIT}</span><span>1 / 4</span></div>
</div>

<div class="page">
<div class="kick">CAN IT SEE STRESS COMING?</div>
<div class="cols" style="margin-top:2mm"><div>
<h2 style="margin-top:0">Signal builds as stress approaches</h2>
<img src="data:image/png;base64,{event_time(S)}" style="width:100%">
<p class="muted small">Where companies that later hit stress ranked among all at-risk companies at each date, by time to onset.
The model's signal sharpens in the final 12 months; the scorecard's is flat and slightly ahead 12–24 months out.</p>
</div><div>
<h2 style="margin-top:0">Warning time vs false alarms</h2>
<img src="data:image/png;base64,{lead_tradeoff(S)}" style="width:100%">
<p class="muted small">Each point is a flagging rule. Wider flags catch more episodes and earlier, at the cost of more names that
never get into trouble. Base rate of stress within 2 years: {pct(S['base_rate'])}.</p>
</div></div>
<div class="cols"><div>
<h2>Accuracy by how far ahead</h2>
<table><tr><th>Stress arrives within</th><th class="r">Onsets</th><th class="r">AUC model</th><th class="r">AUC scorecard</th></tr>
{''.join(f"<tr><td>{w.replace('m', ' months')}</td><td class='r'>{r['onsets']}</td><td class='r'>{f3(r['auc_model'])}</td><td class='r'>{f3(r['auc_scorecard'])}</td></tr>" for w, r in hz.items())}
</table>
<p class="muted small">Accuracy ratio (2·AUC − 1) on same-date ranks: model {P['accuracy_ratio']['model']:.2f}, scorecard {P['accuracy_ratio']['scorecard']:.2f}.
The riskiest 20% of names hold {pct(P['cap'][1]['captured'])} of onsets.</p>
<h2>How much stress is predictable from accounts?</h2>
<table><tr><th>Onset type</th><th class="r">Share</th><th class="r">AUC model</th><th class="r">AUC scorecard</th><th class="r">In top fifth</th></tr>
{''.join(f"<tr><td>{k.capitalize()}</td><td class='r'>{pct(gs[k]['share'])}</td><td class='r'>{f3(gs[k]['auc_model'])}</td><td class='r'>{f3(gs[k]['auc_scorecard'])}</td><td class='r'>{pct(gs[k]['top_quintile_capture'])}</td></tr>" for k in ('gradual', 'sudden', 'unknown'))}
</table>
<p class="muted small">Gradual: covenant headroom shrank at each of the two reports before the origin. Only {pct(gs['gradual']['share'])} of onsets
look like that; most stress arrives from accounts that were not visibly deteriorating, which caps what filings alone can do.
The scorecard is slightly better on gradual cases; the model's edge is on the sudden ones.</p>
</div><div>
<h2>Verified failures: rank at the last four dates before the event</h2>
<table><tr><th>Company</th><th>Event</th><th>Percentile rank (or already in stress)</th></tr>
{''.join(case_row(c) for c in cases)}
</table>
<ul class="small">
<li><b>RCR Tomlinson</b> ranked 98th → 81st → 72nd percentile through 2017–18; its going-concern opinion (now counted) then put it in stress at the 31 Oct 2018 cutoff, three weeks before administration.</li>
<li><b>Billabong</b> is now correctly in stress before its recapitalisation: the gap-fill found the half-year D&amp;A and the $534m impairment, giving negative EBITDA.</li>
<li><b>Dick Smith</b> is still missed (25th–32nd): its FY2015 income statement has a corrupted text layer, so EBIT and interest stay blank. OCR is the fix.</li>
<li>Most other failures in the window were already in covenant-level stress well before the event.</li>
</ul></div></div>
<div class="foot"><span>SPEC_v3 §9 measures · output/v3/backtest/summary.json → predictability</span><span>2 / 4</span></div>
</div>

<div class="page">
<div class="kick">IS IT CAPTURING LEVERAGE AND INHERENT RISK?</div>
<table style="margin-top:3mm"><tr><th style="width:21%">Question</th><th style="width:47%">Evidence</th><th>Verdict</th></tr>
<tr><td><b>Inherent risk</b>: does it know which companies are volatile?</td>
<td>Wider forecast ranges go to companies whose results then move most: rank correlation of range width with realised error
{disp['ebitda_margin']['rho_spread_error']:.2f} (EBITDA margin), {disp['rev_growth']['rho_spread_error']:.2f} (revenue growth),
{disp['nd_ebitda']['rho_spread_error']:.2f} (net debt/EBITDA). Coverage holds in every third of range width.</td>
<td class="v yes">Yes, strongly</td></tr>
<tr><td><b>Distance to covenant</b> vs a structural formula</td>
<td>Headroom ÷ uncertainty alone ranks at AUC {st['auc_z']:.3f}; the model at {st['auc_model']:.3f}. In a joint regression the formula's
weight is {st['coef_z_std']['coef']:+.2f} [{st['coef_z_std']['ci95'][0]:+.2f}, {st['coef_z_std']['ci95'][1]:+.2f}] and the model's
{st['coef_model_std']['coef']:+.2f} [{st['coef_model_std']['ci95'][0]:+.2f}, {st['coef_model_std']['ci95'][1]:+.2f}].</td>
<td class="v yes">Yes: subsumes it</td></tr>
<tr><td><b>Financial leverage</b>: does interest cover follow earnings?</td>
<td>Across simulated futures, interest cover moves {ce['median']:.2f}× with EBIT (IQR {ce['iqr'][0]:.2f}–{ce['iqr'][1]:.2f}); with steady
debt the identity implies 1.0×. The model learns the link but damps it.</td>
<td class="v part">Partly</td></tr>
<tr><td><b>Operating leverage</b>: does EBIT respond to revenue as the company's history implies?</td>
<td>Model-implied EBIT sensitivity to revenue: median {op['median_model']:.2f}× vs {op['median_historical']:.2f}× historically. Company-level
agreement is nil (ρ {op['rho_model_historical']:.2f}), but history barely predicts next year's figure either
(ρ {op['rho_historical_realised']:.2f}): year-on-year operating leverage is mostly noise at this frequency.</td>
<td class="v part">Average yes, company-specific no</td></tr>
<tr><td><b>Interest-rate risk</b> by debt maturity</td>
<td>The explicit pass-through raises 2-year stress probability by {100 * ptm[0]['mean_change_p2y']:.1f} / {100 * ptm[1]['mean_change_p2y']:.1f} /
{100 * ptm[2]['mean_change_p2y']:.1f} points for companies with &lt;10% / 10–40% / &gt;40% of debt current: small, and not larger for short
maturities. Ablation: AUC {ci(A['minus rate pass-through']['v3_minus_this'], A['minus rate pass-through']['ci95'])}.</td>
<td class="v no">No measurable value</td></tr>
<tr><td><b>Macro sensitivity</b>: commodity prices, AUD, GDP</td>
<td>Simulated revenue barely responds to scenario macro (median commodity beta {mb['cmdty']['median_model']:.4f} vs
{mb['cmdty']['median_hist']:.4f} historically; resources {mb['cmdty']['median_model_resources']:.4f} vs {mb['cmdty']['median_hist_resources']:.4f}) and the
company ranking does not match history (ρ {mb['cmdty']['rho_all']:+.2f} commodity, {mb['fx']['rho_all']:+.2f} AUD, {mb['gdp']['rho_all']:+.2f} GDP).
Regime-weighted scenarios change AUC by {ci(A['minus regime-weighted scenarios']['v3_minus_this'], A['minus regime-weighted scenarios']['ci95'])}.</td>
<td class="v no">No</td></tr>
</table>
<div class="cols"><div>
<img src="data:image/png;base64,{dispersion(S)}" style="width:100%">
<p class="muted small">Share of realised outcomes inside the model's 80% range, by how wide the model made the range.</p>
</div><div>
<div class="box teal" style="margin-top:3mm"><b>What this means.</b> The model is good at the "how uncertain is this company"
half of credit risk and at combining many ratios into a ranking. It is weak at the mechanical half: how earnings,
interest and debt move together, and how the economy feeds through. It generates each ratio as a separate token, so
accounting identities are learned only loosely and macro tokens are mostly ignored. Imposing the macro and rate links
on top (v3) did not help; they need to be built into what the model simulates.</div>
</div></div>
<div class="foot"><span>SPEC_v3 §10 · output/v3/backtest/summary.json → leverage</span><span>3 / 4</span></div>
</div>

<div class="page">
<div class="kick">WHAT DROVE THE GAIN, AND FOR THE PAPER</div>
<div class="cols" style="margin-top:2mm"><div>
<h2 style="margin-top:0">Ablations: v3 minus each change (same origins and labels)</h2>
<table><tr><th>Change removed</th><th class="r">AUC without</th><th class="r">v3 lead (95% CI)</th></tr>
{''.join(f"<tr><td>{n}</td><td class='r'>{f3(A[k]['auc'])}</td><td class='r'>{ci(A[k]['v3_minus_this'], A[k]['ci95'])}</td></tr>" for n, k in abl if k in A)}
<tr><td>Calibration (raw scores)</td><td class='r'>{f3(A['raw (no calibration)']['auc'])}</td><td class='r muted'>Brier {f3(A['raw (no calibration)']['brier'])} vs {f3(C['1_brier']['model'])}</td></tr>
</table>
<p class="muted small">Better data did the work: the gap-fill extraction and D&amp;A imputation is the only change whose contribution
approaches significance. Debt-maturity tokens add a little; the macro, rate and event mechanisms add nothing measurable.
Calibration fixes levels (Brier) without hurting ranking.</p>
<h2>By covenant class</h2>
<table><tr><th>Class</th><th class="r">n</th><th class="r">AUC model</th><th class="r">AUC scorecard</th></tr>
{''.join(f"<tr><td>{'REIT' if k == 'reit' else k.capitalize()}</td><td class='r'>{cls[k]['n']:,}</td><td class='r'>{f3(cls[k]['auc_model'])}</td><td class='r'>{f3(cls[k]['auc_scorecard'])}</td></tr>" for k in ('corporate', 'resources', 'financial', 'reit', 'infrastructure', 'utility') if k in cls)}
</table>
</div><div>
<h2 style="margin-top:0">Claims for the paper</h2>
<ol>
<li><b>Pre-registered:</b> a generative model of filings, without market data, beats a logistic scorecard on the same
information ({ci(C['2_auc_vs_scorecard']['diff'], C['2_auc_vs_scorecard']['ci95'])}) and has lower Brier than base rate and scorecard.</li>
<li><b>Pre-registered:</b> forecast distributions of the accounts are calibrated (third time across versions).</li>
<li><b>Pre-registered, negative:</b> the v3 changes are not shown to improve on v2 ({ci(C['4_vs_v2']['diff'], C['4_vs_v2']['ci95'])}).</li>
<li><b>Exploratory:</b> data completeness, not model mechanics, is the binding constraint: the gap-fill ablation is the largest effect, and in v2 the model's lead existed only where EBITDA was complete.</li>
<li><b>Exploratory:</b> about 60% of covenant-level stress arrives without a visible two-period decline in headroom; the model's edge is concentrated there and in the final 12 months.</li>
<li><b>Exploratory:</b> the model captures company-specific volatility well but not operating-leverage mechanics or macro transmission.</li>
</ol>
<h2>Threats to validity</h2>
<ul class="small">
<li>Third look at the FY2008–26 history (stated in advance); evidence rests on pre-registration, paired comparisons and the prospective test.</li>
<li>v3 labels (event timing, better data) differ from v2's; comparisons across versions use the same v3 labels.</li>
<li>Small verified-failure sample; covenant-level stress, not default.</li>
<li>Class covenant defaults frozen from full-history medians.</li>
</ul>
<div class="box amber"><b>Prospective test (frozen):</b> {('scores for ' + str(pro['n_companies']) + ' companies at the ' + pro['cutoff'] + ' cutoff, committed with model hashes (code ' + pro['commit'][:7] + '); first read Oct 2027, final Oct 2028.') if pro else 'pending.'}</div>
<div class="box teal"><b>v4 candidates:</b> OCR fallback for corrupted text layers; simulate line items (revenue,
costs, debt, interest) and derive ratios from them so identities hold; a macro-to-revenue link estimated per sector;
combine with the scorecard rather than replace it.</div>
</div></div>
<div class="foot"><span>Pre-registration: SPEC_v3.md (frozen 71944c0) · change log §14</span><span>4 / 4</span></div>
</div>
</body></html>"""
    (DECK / "tearsheet_v3.html").write_text(html)
    print(DECK / "tearsheet_v3.html")


if __name__ == "__main__":
    main()
