# ASX Risk Foundation Model — v3 specification (pre-registration)

Status: **frozen 2026-12-24** before any v3 data, model or result (decisions A–C confirmed by the project owner). Everything not changed here carries over from `SPEC.md` and
`SPEC_v2.md`. Changes after freezing are logged in §14 with the reason.

## 1. Objective and honest framing

v2 failed its pre-registered test (1 of 5). The missed-failure study (`output/v2/case_signals.json`) and macro test
(`output/v2/macro_sensitivity_*.json`) found four fixable causes, which v3 addresses:

1. **EBITDA gaps** — blank EBITDA in 36% of non-financial origins; blank values propagate into sampled futures (87–90%
   of path frames), so EBITDA covenant tests cannot fire. Where EBITDA was complete the model beat the scorecard
   (AUC +0.058 [+0.007, +0.109]); where blank it did not (−0.025).
2. **Post-period events** — going-concern opinions, suspensions and emergency raises published between the period end
   and the cutoff were in no frame, and were not counted in origin stress status.
3. **Debt maturity** — not represented (current-debt share was a borderline incremental signal, OR 1.50 [0.98, 2.29]).
4. **Macro** — scenarios drawn uniformly from all history; no mechanism links rates to interest cost; the model's
   output barely responds to macro regime (rank correlation ≥ 0.987 across regimes).

All four were identified by looking at v2 results on the FY2008–FY2026 history, so v3 is a **third look at the same
history**. Evidence for v3 therefore rests on (a) a paired comparison with v2 on identical origins and labels,
(b) the pre-registered criteria below, and (c) a **prospective test** frozen now and evaluated on outcomes that do
not yet exist (§12).

## 2. EBITDA gaps

### 2.1 Gap-fill extraction
For every non-financial annual and interim report whose facts lack `d_and_a`, or lack both `ebit` and `finance_costs`
(555 FY, 680 H1 reports at drafting), a targeted language-model pass re-reads the cash-flow statement and its
reconciliation, the income statement and the PP&E / intangibles / finance-cost notes for `d_and_a`, `finance_costs`,
`impairment_expense` and `ebit`. Same provenance rules as v1 (value on the cited page; scale check); an explicit
`not_presented` is recorded when the statement shows no such line. Output `data/asx/facts_gap/` (FY) and
`data/asx/facts_gap_h1/` (H1), merged after the original facts (original values are never overwritten).
Audit: 50 random gap-fill values re-read independently. Budget §13.

### 2.2 Point-in-time D&A imputation
Where D&A is still missing in a report, it is imputed as revenue × the company's most recent published D&A/revenue
ratio from an earlier report (published before this report, period end ≤ 3 years earlier); flagged
`method = imputed_da`. For H1 TTM flows, each of the three inputs is imputed separately before the TTM sum. Finance
costs are not imputed.

### 2.3 No blank EBITDA in sampled futures
In path stress tests, where a generated `ebitda_margin` is blank, EBITDA margin = generated `ebit_margin` +
generated `da_rev`. Fine-tuning frames use the gap-filled and imputed values, so blank EBITDA tokens arise only where
revenue or EBIT is genuinely unavailable.

## 3. Post-period events

At a cutoff c, for each origin frame with period end e:
- **Model conditioning:** the origin frame's event tokens cover (e − 1 year, c], not (e − 1 year, e].
- **Origin stress status:** a distress event (administration; covenant breach/waiver or going-concern opinion for
  non-financials) dated in (e, c] puts the origin in stress (not at risk).
- **Label window:** onset windows start at the cutoff c (v2 started them at the frame's publication date, so events
  already public at the cutoff could count as future onsets). Window end unchanged (e + h years).
These label rules apply to every model and benchmark compared in v3, including re-scored v2 outputs.

## 4. Debt maturity

Two new frame features, also model tokens:
- `st_debt_share` = current borrowings / (current + non-current borrowings); blank without borrowings;
- `st_debt_liquidity` = current borrowings / (cash + max(operating cash flow TTM, 0)), capped at 10; 0 without
  current borrowings.
The token vocabulary changes, so the five SEC pretraining checkpoints are re-trained with the v1 hyperparameters and
cutoffs (SEC facts have both borrowing fields). Debt maturity enters stress only through the model and through the
rate pass-through (§5.2); stress rules are unchanged apart from §2–3.

## 5. Macro

### 5.1 Regime-conditioned scenarios
Scenario anchor months are drawn with probability ∝ 0.8 · K(d) / ΣK + 0.2 / N, where d is the standardised Euclidean
distance between the AU macro state at the anchor month (12-month values of GDP growth, unemployment, policy rate,
10-year yield, CPI inflation, commodity prices in AUD, AUD/USD) and the latest state known at the cutoff;
K(d) = exp(−d² / 2h²) with h = the median distance over eligible anchors; standardisation uses moments of data known at
the cutoff. The 20% uniform share keeps tail scenarios.

### 5.2 Interest-rate pass-through
For each path frame at step k: effective cost of debt at origin r₀ = net finance costs (TTM) / gross borrowings
(bounded to [1%, 15%]); repricing share λₖ = st_debt_share + (1 − st_debt_share) · min(1, k/4) (blank share → 0.5);
Δₖ = scenario policy rate at step k − policy rate at origin. Interest cover in the path frame is divided by
mₖ = max(r₀ + λₖΔₖ, 0.5%) / r₀ before covenant tests (EBIT and EBITDA bases alike). Applied to non-financials with
net debt. Rationale: v2's generated cover showed no rate response; the pass-through makes the response mechanical.

## 6. Calibration

(Decision A, owner-confirmed; chosen after seeing v2 results.) The v2 logistic layer (slope fitted 0.08–0.51, which flattened scores and cut pooled AUC from 0.676 to
0.638) is replaced by an intercept-only walk-forward recalibration at every cutoff: p = σ(a + logit p_raw), with a set
so the mean calibrated probability over the cutoff's at-risk origins equals the historical at-risk 2-year onset rate
known at the cutoff. Within-cutoff ranking is unchanged.

## 7. Evaluation protocol

As SPEC_v2 §9 (24 half-year cutoffs, 2013-04-30 … 2024-10-31; origins; 500 paths; 2-year horizon), with §2–§6 above.
Benchmarks: accounting scorecard refit with the same new information — imputed EBITDA ratios and the two
debt-maturity features (Decision B), leverage rank, Altman Z'', and the v2 model's stored raw scores re-evaluated on v3 labels with
v3 calibration (paired comparison).

## 8. Success criteria (2-year horizon, at-risk origins with complete windows)

v3 passes only if all hold:
1. **Brier** below the base-rate Brier and the scorecard's Brier.
2. **AUC above the scorecard**, 95% company-cluster bootstrap interval of the difference above zero.
3. **Interval coverage** of revenue growth, EBITDA margin and net debt/EBITDA: pooled 80% and 95% within ±5 points.
4. **Better than v2:** v3 AUC above v2's on the same origins and labels, bootstrap interval above zero.
5. **Gap parity:** on non-financial origins whose EBITDA was blank under v2, v3 AUC ≥ the scorecard's AUC.

## 9. Predictability before the event (reported, not pass/fail)

1. **Horizon-sliced AUC:** onsets in (0, 6], (6, 12] and (12, 24] months after the cutoff, scored separately.
2. **Event-time curves:** for companies with an onset, their within-cutoff percentile rank at cutoffs 24, 18, 12 and
   6 months before the onset, against the rank distribution of companies without an onset in the next 2 years.
3. **Lead time vs false alarms:** at a top-quintile threshold, each onset's lead time = months of continuous flagging
   before the onset; false-alarm rate = flagged at-risk origins with no onset within 2 years; plotted across thresholds.
4. **Cumulative accuracy profile** and accuracy ratio.
5. **Gradual vs sudden onsets:** an onset is gradual if the covenant headroom at the two preceding frames declined
   each time; capture reported separately — an empirical ceiling on what accounts alone can predict.
6. **Verified failures** (`distress_cases.csv`): rank path over the last four cutoffs before each event.

## 10. Is the model capturing leverage and inherent risk? (reported, not pass/fail)

1. **Operating leverage:** model-implied DOL = slope of generated %ΔEBIT on generated %Δrevenue across a company's
   paths (step 1), against the company's historical DOL (median year-on-year ratio, ≥ 4 years, point in time) and the
   realised DOL; rank correlations.
2. **Financial leverage:** slope of generated Δlog(interest cover) on Δlog(EBIT) across paths (≈ 1 if debt cost is
   steady), and pass-through response by debt maturity.
3. **Inherent risk (dispersion):** rank correlation between each origin's predicted spread (IQR of generated revenue
   growth and EBITDA margin, step 1) and its realised absolute error; interval coverage by spread tercile.
4. **Structural decomposition:** does the model add to a structural score z = covenant headroom / predicted spread?
   (logistic of onset on z and logit p, cluster bootstrap.)
5. **Shock tests** at the last cutoff: origin revenue −10%; policy rate +200 bp — direction and size of the change in
   p₂ by operating leverage, debt maturity and sector.
6. **Macro beta fidelity:** for resources and importers, revenue-growth sensitivity to commodity prices and AUD/USD
   across scenario regimes against the company's historical beta.

## 11. Ablations (reported, not pass/fail)
v3 minus each change (gap fill/imputation, post-period events, debt-maturity tokens, regime scenarios, rate
pass-through, calibration) on the same origins, to attribute any change in AUC and Brier.

## 12. Prospective test (frozen now, evaluated later)
At cutoff 2026-10-31 (Decision C), v3 scores every company; scores, model hash and code commit are committed before
any outcome exists. Evaluated on 1- and 2-year outcomes (first read 2027-10-31, final 2028-10-31) against the same
scorecard frozen at the same date, with criteria 1, 2 and 4 of §8.

## 13. Budget
Language-model gap-fill extraction capped at US$500 (owner-set); expected ≈ US$60–100.

## 14. Change log
- 2026-12-24: frozen.
- 2026-12-24 (data, before any v3 result): gap-fill complete — 1,235 reports, US$31; D&A found for 92% of FY and
  67% of H1 reports lacking it (rest mostly `not_presented`); audit 44/50 values (impairment weakest: 5 errors), 23/25
  `not_presented` claims confirmed. Gap rows flagged `cash_line` or `ebit_label` (known mis-reads) are excluded.
  EBITDA available for non-financial frames: FY 80% → 92%, H1 64% → 86%. DSH FY2015 stays blank (corrupted
  income-statement text layer).
