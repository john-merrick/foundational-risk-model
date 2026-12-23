# ASX Risk Foundation Model — v2 specification

Status: workstreams 1–2 (sector-specific covenant tests, half-yearly data) frozen 2026-12-23, before any v2 data or
result was seen. v1 (`SPEC.md`) stays the reference; everything not changed here carries over. Changes after this
date are logged in §8 with the reason.

## 1. Objective

Make the v1 model decision-grade. This document covers the first two of the four v2 workstreams approved in the v1
sign-off deck:

1. **Labels that match lending:** stress is judged against each company's own disclosed financial covenants where
   available, otherwise against the typical disclosed covenant of its covenant class; REIT interest cover excludes
   property revaluations.
2. **Half-yearly data:** interim (H1) reports are extracted so every company has a frame at each half-year end, with
   flows on a trailing-twelve-month (TTM) basis.

Workstreams 3 (calibration, macro stress scenarios, richer events) and 4 (portfolio integration) follow in later
sections of this spec; the success criteria in §6 apply to the v2 model as a whole and are fixed now.

## 2. Covenant classes

Every universe company is assigned one class in `data/universe/covenant_class.csv`
(`ticker,covenant_class,reason,source`):

| Class | Meaning |
|---|---|
| `infrastructure` | Regulated or long-concession assets financed at high leverage: toll roads, airports, ports, rail, pipelines, energy networks, data-centre platforms, telecom fixed-line networks |
| `utility` | Energy generation and retail (gentailers), water |
| `reit` | Real-estate investment trusts and stapled property groups (v1 group `reit`) |
| `resources` | Mining, oil and gas producers and developers |
| `corporate` | All other non-financials |
| `financial` | v1 groups `bank`, `insurer`, `divfin` (rules unchanged from v1) |

Assignment uses the company's business description in its annual report (principal activities), with GICS industry
group as a cross-check; each row records the reason.

## 3. Disclosed covenants

From each annual report, the pages mentioning financial covenants / undertakings / capital management are located
without a model; a language model then returns every **disclosed financial covenant** with page citation:

```
ticker,fiscal_year,report_date,metric,comparator,threshold,definition,basis,facility,doc_ids_id,page,method,check
```

- `metric` ∈ `interest_cover` (EBIT or EBITDA over interest), `leverage` (debt or net debt over EBITDA),
  `gearing` (debt or net debt over assets, or over debt + equity), `other` (recorded, not used).
- `basis` records the definitions needed to compute the ratio: numerator/denominator variants
  (`ebitda_interest`, `ebit_interest`, `net_debt_ebitda`, `gross_debt_ebitda`, `net_debt_assets`,
  `gross_debt_assets`, `net_debt_net_debt_equity`, `gross_debt_debt_equity`), else `unspecified`.
- Values must appear on the cited page (provenance check); a threshold not stated numerically is not recorded.
- Statements that covenants exist without a numeric threshold are recorded with `threshold` blank (used only for the
  disclosure count).

## 4. Stress rules (engine v2)

A company-year (or half-year) frame is **in covenant-level stress** if any applicable test is breached on the
computed ratio, or a distress event occurs (v1 events unchanged).

1. **Company covenants:** the covenants disclosed in the latest annual report whose `report_date` ≤ the frame's
   `available_date` (no look-ahead), tested on the matching computed ratio (`basis`; `unspecified` interest cover →
   EBITDA basis, `unspecified` leverage → net debt basis, `unspecified` gearing → net debt / total assets).
2. **Class defaults** for metrics a company has not disclosed: the median disclosed threshold of that metric and
   basis family within the covenant class, over all disclosures in the dataset, rounded to 0.1x or 1 percentage
   point; where a class has fewer than 5 numeric disclosures of a metric, the v1 generic threshold applies
   (net debt/EBITDA 4.0x, interest cover 1.5x, REIT gearing 45%). The derived defaults are written to
   `data/universe/covenant_defaults.csv` once, before any model result is computed, and frozen.
3. **REIT interest cover** = (EBIT − net fair-value gains on investment property and financial instruments recognised
   in profit) / net finance costs. New extracted field `fair_value_gain` (§5). Without it for a REIT frame, only
   gearing and events apply.
4. As in v1, earnings/cover tests apply only with net debt > 0; impairments are added back; financials unchanged.

Ratios required (added to `arf.features`): `ebitda_interest`, `gross_debt_ebitda`, `gross_debt_assets`,
`nd_nd_equity`, `gross_debt_debt_equity`, `ebit_interest_ex_fv` (REIT), in addition to the v1 features.

## 5. Half-yearly data

- **Documents:** for every ticker and fiscal year FY2008–latest, the interim report covering the first half (Half
  Year Report / Interim Financial Report / Appendix 4D with half-year accounts), selected from ASX announcements by
  the same rules as v1 (`data/asx/docs/index_h1.csv`), downloaded with page text and OCR where needed.
- **Extraction:** the v1 pipeline with the H1 period: same fields, values for the six months (flows) or at the
  half-year end (balances), with the comparative half-year (flows) and prior year-end (balances) columns.
  Output `data/asx/facts_h1/{TICKER}.csv` with the SPEC §4.2 columns plus `period` (`H1`).
- **Frames:** one frame per company per half-year end. Balance-sheet values at that date. Flows on a TTM basis:
  at an H1 end, TTM = H1(t) + FY(t−1) − H1(t−1); at a year end, TTM = FY(t). A TTM value is computed only when all
  three inputs exist and were published by the frame's `available_date`; otherwise the flow is blank (no
  annualising). Growth rates compare with the same half a year earlier.
- **Labels:** stress onsets are evaluated at every half-year frame; horizons stay 1 and 2 years (2 and 4 half-years).

## 6. v2 success criteria (fixed now, applied to the final v2 model)

Walk-forward, point in time, origins every half-year from H1 FY2012 to the last origin with a complete 2-year
outcome, using the v2 labels (§4). v2 **passes** only if all hold on the 2-year horizon:

1. **Brier** below both the base-rate Brier and the accounting scorecard's Brier (scorecard refit on the same v2
   labels and half-year frames).
2. **AUC** above the scorecard's, with the 95% company-cluster bootstrap interval of the difference above zero.
3. **Forecast intervals:** pooled 80% and 95% interval coverage of revenue growth, EBITDA margin and net debt/EBITDA
   within ±5 percentage points of nominal.
4. **Severe distress:** of the verified severe cases (`distress_cases.csv`) that were *not* in covenant-level stress
   at their last origin before the event, more than half ranked in the top fifth of that origin.
5. **Infrastructure false alarms:** the share of `infrastructure` and `utility` company-years in covenant-level
   stress under v2 rules is at most half the share under v1 rules, with every severe distress case in those classes
   still labelled as stress before its event.

Known limitation stated in advance: the v2 test reuses the FY2008–FY2026 history already seen in v1; no unseen
period exists. The criteria above were fixed before any v2 output, and every model and calibration step stays
walk-forward.

## 7. Budget

Language-model extraction for these workstreams is capped at **US$500** (expected: interim reports ≈ US$275, covenant
pages ≈ US$100, fair-value field ≈ US$25), tracked in the extraction logs.

## 9. v2 model and backtest protocol (fixed 2026-12-24, before any v2 model was trained)

- **Cutoffs:** 30 April and 31 October each year, from 2013-04-30 to 2024-10-31 (24 cutoffs). The first is v1's first
  cutoff and the first SEC pretraining checkpoint; §6's "H1 FY2012" is read as that first origin, since no
  point-in-time pretraining checkpoint exists earlier. 2024-10-31 is the last cutoff whose origins can have a complete
  2-year window (the data end with FY2026 reports).
- **Origins:** at each cutoff, each company's latest v2 frame (FY or H1) with `available_date` ≤ cutoff and
  `period_end` ≥ cutoff − 15 months. At risk = not in v2 stress on that frame as known at the cutoff.
- **Model:** the v1 architecture and token vocabulary; the latest SEC pretraining checkpoint ≤ cutoff, fine-tuned at
  each cutoff (v1 hyperparameters) on v2 frames known at the cutoff, arranged as two annual chains per company — FY
  frames, and H1 frames with TTM flows — each step one year. The validation split is by company (both chains).
- **Sampling:** 500 paths of 2 annual steps from the origin frame's chain; macro scenarios as v1. Each path frame is
  tested with engine v2 using the covenants and class defaults known at the cutoff. Ratios the model does not
  generate are derived from generated features: EBITDA cover = interest cover × EBITDA margin / EBIT margin; gross
  debt/assets = gearing + cash/assets; gross debt/EBITDA = gross debt/assets ÷ (EBITDA margin × revenue/assets);
  net debt/(net debt + equity) = gearing / (gearing + equity/assets), and the gross-debt analogue; net debt > 0 ⇔
  gearing > 0. REIT cover excluding fair value is not generated, so REIT paths are tested on gearing and events only.
  Raw p₁, p₂ = share of paths in stress within 1 / 2 years.
- **Calibration layer (the v2 model's probability):** p = σ(a + b·logit p₂ᵣₐ𝓌). At each cutoff, (a, b) are fit by
  logistic regression on earlier cutoffs' at-risk origins whose 2-year outcome is known at this cutoff (labels
  recomputed from frames and events known at the cutoff), when there are ≥ 30 such onsets from ≥ 3 earlier cutoffs.
  Otherwise b = 1 and a is set so that the mean calibrated probability over this cutoff's at-risk origins equals the
  historical at-risk 2-year onset rate known at the cutoff (raw if no history).
- **Benchmarks:** accounting scorecard (v1 design) refit at each cutoff on at-risk origins with 2-year outcomes known at
  the cutoff (all FY and H1 frames); leverage rank; Altman Z''; the v1 model's FY-origin scores (exploratory).
- **Evaluation sample:** at-risk origins with a complete 2-year outcome on the final v2 labels. Base-rate Brier =
  ȳ(1 − ȳ) on that sample (as v1).
- **Criterion 2:** company-cluster bootstrap, 2,000 resamples. **Criterion 3:** realised value = the same chain's frame
  1 and 2 years after the origin; features revenue growth, EBITDA margin, net debt/EBITDA. **Criterion 4:** for each
  verified case's first event, the company's last origin with cutoff before the event; if not in stress there, its
  rank by calibrated p₂ among that cutoff's at-risk origins.

## 8. Change log
- 2026-12-23: workstreams 1–2 and §6 frozen.
- 2026-12-23 (data cleaning, before any v2 label or model output was computed): disclosed covenants used by the
  engine and the class defaults exclude rows flagged `prov`/`unparsed` (threshold not verifiable on the page),
  `no_context` (likely a target or achieved ratio) and `metric_unit` (unit contradicts the metric), and rows whose
  comparator contradicts the metric's direction (e.g. "EBITDA must exceed 1.2x net debt" stored as leverage > 1.2;
  47 rows) — all identified in the extraction audit. Each annual report counts once per metric and basis (its
  tightest threshold). Class defaults derived and frozen in `data/universe/covenant_defaults.csv` (11 class × metric
  defaults; utility has too few disclosures and uses the v1 generic thresholds).
- 2026-12-23 (post-hoc, after reviewing v2 label shares; user decision): (a) criterion 5 is **failing on labels
  alone** under the frozen rules — infrastructure/utility stress share 34.2% vs v1 44.6% (ratio 0.77 > 0.50). The
  infrastructure leverage default (4.8x) rests on one company's disclosures (Chorus) yet meets the frozen
  "≥5 disclosures" rule; APA, TCL and DBI operate at 6–8x by design. The frozen rules are **kept unchanged**;
  criterion 5 will be reported as failed and infrastructure covenant treatment is deferred to v3. (b) ALX (Atlas
  Arteria) is exempt from ratio tests (events only; `data/universe/ratio_exclusions.csv`) because it equity-accounts
  its toll roads and its statutory EBITDA/interest ratios are not meaningful — a logged accounting limitation.
  With the ALX exemption applied: infrastructure/utility FY stress share 29.7% vs v1 44.6% (ratio 0.67) — criterion
  5 still fails on labels.
- 2026-12-23 (post-hoc, after seeing REIT v2 stress share 22%): the v1-generic fallback applies the metrics v1
  applied per class — cover + leverage for non-REITs, gearing only for REITs. The first implementation gave REITs a
  generic 4.0x net debt/EBITDA test, which v1 never had and which REIT debt (asset-backed) is not tested on; REIT
  share fell to 8.2%.
- 2026-12-23 (data quality, before any v2 model output): H1 frames are dropped unless the half-year end is 165–200
  days after the previous FY end and before the current FY end (where those exist) — removes quarterlies indexed
  as halves, mislabelled fiscal years and balance-date changes (35 of 3,023 H1 frames).
- 2026-12-23: H1 data complete — 2,946/3,344 expected halves (88.1%); extraction US$208.51; audit 63/63 manual,
  99/100 random. H1 EBITDA-based ratios exist for 61% of non-financial H1 frames (FY 77%) because TTM needs D&A
  in all three reports.
- 2026-12-24 **v2 result (pre-registered test, §6/§9): DOES NOT PASS — 1 of 5 criteria.** 24 cutoffs, 3,522
  evaluable at-risk origins, 641 onsets. (1) Brier 0.1475 vs base 0.1489 and scorecard 0.1443 — fail. (2) AUC 0.638
  vs scorecard 0.655, difference −0.018 [−0.067, +0.034] — fail. (3) interval coverage 78.2% / 93.5% — pass.
  (4) 1 of 4 eligible severe cases in the top fifth (11 of the 15 cases scored before their event were already in
  stress at their last origin) — fail. (5) infrastructure/utility ratio 0.67 — fail. The calibration layer's fitted slope was 0.08–0.51,
  shrinking scores toward the trailing mean and lowering pooled AUC (raw 0.676). Exploratory analyses (not
  pre-registered) are in `output/v2/backtest/exploratory.json`.
