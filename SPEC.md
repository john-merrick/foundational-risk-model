# ASX Risk Foundation Model — v1 specification

Status: frozen for v1 on 2026-12-16. Changes after this date are listed in §10 with the reason.

## 1. Objective

Build, test and validate a small, locally trained **generative foundation model of company fundamentals** that
produces a forward measure of financial-distress risk for every ASX 200 company, and show how that measure would
have behaved historically (FY2012–FY2025) against what actually happened.

v1 is complete when all of the following hold:

1. A point-in-time, cited fundamentals dataset covers the current ASX 200 (and verified historical distress cases),
   annual, FY2008–latest, values as first reported, every value traceable to an ASX-lodged document and page.
2. The model is pretrained on US SEC XBRL company facts and fine-tuned on the ASX data, entirely on local hardware.
3. Walk-forward backtests (origins FY2012–FY2023) score every company at every origin using only information
   published by then, and are compared with pre-specified benchmarks on pre-specified metrics (§7).
4. A pitch report explains how it works, data coverage, historical behaviour (aggregate and case studies), today's
   scores, operating requirements (runtime, cost, refresh), limitations and the decision asked for.
5. Code, data contract, tests and the report are reproducible from the repo with documented commands.

v1 is a decision aid for whether to fund further development. It is not a production credit model.

## 2. Principles

- **Inputs:** company filings lodged with the ASX (and, for pretraining, SEC XBRL filings), official macro and price
  statistics. **No equity prices, market capitalisation, multiples, equity volatility or credit spreads.**
- **Never fabricate.** A value is either extracted from a cited document page, derived by a documented formula from
  extracted values, or blank.
- **Point-in-time.** Every value carries the date it became public (ASX lodgement date / SEC filed date). A backtest
  at origin *t* may only use values public by *t*.
- **Pre-registration.** Labels, metrics, benchmarks and backtest design (§6–§7) are fixed before any model output is
  compared with outcomes. Nothing is tuned on test outcomes; tuning uses training-period validation splits only.
- **Auditable risk logic.** The model generates future fundamentals; a coded engine (§5) turns them into breach and
  distress probabilities.

## 3. Universe

- **ASX 200 constituents as at 2026-12-16**, all sectors including banks, insurers, diversified financials and
  REITs (`data/universe/universe.csv`, with source). Companies are followed under former ASX codes where they
  changed code.
- **Historical distress cases**: ASX-listed companies that were in the ASX 200 at any time since 2008 and later
  entered administration, receivership, liquidation or a creditor scheme, or completed a lender-driven
  recapitalisation. Each case is verified from ASX announcements (`data/universe/distress_cases.csv`, with the
  announcement cited). These reduce survivorship bias; v1 does not reconstruct full historical index membership,
  so residual survivorship bias is a stated limitation.
- **Sector groups** (from GICS industry group): `nonfin` (default), `bank`, `insurer`, `reit`, `divfin`.
  The engine applies group-specific breach rules (§5).

## 4. Data contract

### 4.1 ASX documents (`data/asx/`)
- `announcements/{CODE}.csv`: every announcement headline per ASX code, 2007–present:
  `code,date,time,price_sensitive,headline,pages,ids_id,url`.
- `docs/index.csv`: selected periodic documents: `ticker,code,fiscal_year,doc_type,date,ids_id,url,path,pages`.
  `doc_type` ∈ `annual_report`, `appendix_4e`, `preliminary_final`, `full_year_statements`. One primary document
  per ticker-year (the annual report if lodged; otherwise the document containing the full statements).
- PDFs and per-page text are cached under `data/asx/docs/{TICKER}/` (git-ignored; reproducible from `index.csv`).

### 4.2 Facts (`data/asx/facts/{TICKER}.csv`), long format
```
ticker,fiscal_year,period_end,report_date,basis,field,value,currency,doc_ids_id,page,method,check
```
- `basis`: `current` (the fiscal year the report is for) or `comparative` (prior-year column in the same report,
  possibly restated). Point-in-time use takes `current`; `comparative` fills gaps and flags restatements.
- `value`: millions of `currency` (reporting currency, e.g. AUD, USD), sign conventions in the field table; share
  counts in millions.
- `method`: `llm:<model>` or `derived:<formula id>`. `check`: `ok`, or a `;`-separated list of failed checks.
- Fields: `src/arf/schema.py` (`FIELDS`) is the single source of truth for names, statement, definition and sign.

### 4.3 Events (`data/asx/events/{TICKER}.csv`)
```
ticker,code,date,event_type,headline,ids_id,method
```
`event_type` ∈ `administration` (administrator/receiver/liquidator appointed, DOCA, creditor scheme),
`covenant` (waiver, amendment, relief, standstill with lenders), `going_concern` (material uncertainty disclosed),
`capital_raise` (placement, entitlement offer, SPP, rights issue; completed or launched), `suspension`
(suspension from quotation, excluding routine pending-announcement halts), `delisting`, `refinancing`,
`dividend_suspension`. Classification by rules plus a language-model judge on headlines; `method` records which.

### 4.4 SEC pretraining data (`data/sec/`)
- Annual 10-K values from SEC company facts mapped to the same `FIELDS` (`src/arf/sec_map.py`), point-in-time by
  `filed` date, first-reported value per fiscal year; SIC code mapped to the same sector groups.
- Output: `data/sec/facts.parquet` in the §4.2 columns (`doc_ids_id` = accession number, `page` blank).

### 4.5 Macro (`data/macro/`)
Annual official series (RBA, ABS, US FRED/BEA/BLS): real GDP growth, unemployment rate, CPI inflation, policy rate,
10-year government yield, AUD/USD, RBA commodity price index; `catalog.csv` with source URL and release lag.
Aligned to each company's fiscal year end using only values published by the origin date.

## 5. Model and engine

### 5.1 Representation
Each company-year becomes a **frame** of tokens: header (sector group, country, size bucket), macro context tokens,
one token per feature (quantised ratio or change, §5.2), event tokens, and explicit `missing` tokens. Features are
unit-free, so US and ASX companies share one vocabulary. Bins: pooled quantiles from the training split with
open-ended tail bins. No company identifiers are tokens.

### 5.2 Features (from `FIELDS`, formulas in `src/arf/features.py`)
Revenue growth (log), EBITDA margin, EBIT margin, D&A/revenue, capex/revenue, CFO/revenue, cash conversion,
net debt/EBITDA (bank basis: borrowings − cash, EBITDA before AASB 16 lease effects where disclosed), interest cover
(EBIT/net finance costs), leverage (liabilities/assets), equity/assets, cash/assets, lease liabilities/assets,
dividends/revenue, employee cost share, materials share, intangibles/assets, share count change. Financials add
net interest income/assets, credit impairment/loans, loans/deposits, ROA.

### 5.3 Model
Decoder-only transformer, ~5–30M parameters, trained by next-token prediction over company histories. Pretrained on
SEC data, fine-tuned on ASX data. Sampling generates the next 1–3 frames given history, conditioned on a macro path.
Macro paths for a scenario are drawn from historical macro windows (shared across companies in a scenario, which
gives joint scenarios for portfolio use).

### 5.4 Engine (coded)
A sampled path **breaches** in a year if any of the following hold for that year's frame:
- `nonfin`: net debt/EBITDA > 4.0x, or EBITDA ≤ 0, or interest cover < 1.5x, or an `administration`, `covenant`
  or `going_concern` event token.
- `reit`: (borrowings − cash)/total assets > 45%, or any of the event tokens above (interest-cover rule removed
  2026-12-17, see §10).
- `bank`, `insurer`, `divfin`: NPAT < 0, or equity/assets falls by more than 25% year on year, or an
  `administration` event token.
Outputs per company and origin: P(breach within 1 and 2 years), distance to distress (median path's headroom to the
nearest threshold in units of its sample spread), the 1-in-100 path, and the joint scenario matrix.

## 6. Labels (realised outcomes)

**Distress onset** for company *i* in fiscal year *t+h* (*h* = 1, 2): the realised frame for *t+h* (as first
reported) meets the §5.4 breach rule for its group, or a qualifying event (`administration`, `covenant`,
`going_concern`) is announced during fiscal year *t+h*, and the company was **not** in breach at origin *t*.
Companies in breach at the origin are excluded from that origin's at-risk set and reported separately.
**Severe distress**: `administration`, or a lender-driven recapitalisation listed in `distress_cases.csv`.
A company-origin with no realised frame for *t+h* is labelled from events only and flagged.

## 7. Evaluation protocol

- **Walk-forward origins** FY2012–FY2023 (annual). At each origin the model is fine-tuned only on frames public by
  the origin (SEC pretraining checkpoint likewise restricted by filed date) and scores every company in the
  at-risk set.
- **Benchmarks**, each walk-forward and point-in-time:
  1. Current leverage rank (net debt/EBITDA; equity/assets for financials).
  2. Accounting scorecard: logistic regression on the current-year §5.2 features, refit at each origin.
  3. Altman Z''-score (book-equity version, no market inputs).
  4. Structural-lite: the company's own historical changes resampled onto today's balance sheet (the approach of
     the prior structural model).
- **Primary metrics** (24-month horizon): AUC pooled and within origin, Brier score vs base rate, calibration
  (predicted vs realised by decile), top-decile capture.
- **Generative metrics**: CRPS and 80%/95% interval coverage for revenue growth, EBITDA margin and net debt/EBITDA
  one and two years ahead; tail coverage of realised falls.
- **Case studies**: every severe distress case — score path over the 3 years before onset and rank within the
  universe.
- **Decision rule for the pitch** (fixed now): v1 "passes" if its 24-month AUC exceeds benchmark 1 and its Brier
  score is below the base-rate Brier score, with interval coverage within ±10 points of nominal. Results are
  reported whether or not it passes.

## 8. Operations (to be measured and reported)

Wall-clock and cost for: document refresh, extraction per report, pretraining, fine-tuning, scoring. Refresh
cadence: after each reporting season (Feb/Mar and Aug/Sep), retrain fine-tuning; quarterly macro update.
Promotion gate: a retrained model replaces the current one only if it is no worse on the frozen §7 metrics.

## 9. Known limitations (v1)

Annual frequency only; current-constituent universe plus verified distress cases (residual survivorship bias);
headline-based event classification; statutory figures (no company "underlying" adjustments); US→ASX domain shift
in pretraining; financials use simplified breach rules.

## 10. Change log
- 2026-12-16: v1 frozen.
- 2026-12-16 (before any model output was compared with outcomes; prompted by label composition, not scorer
  results): (a) the non-financial EBITDA ≤ 0 and interest-cover rules, and the REIT cover rule, apply only when the
  company has net debt (borrowings > cash) — 66 of 109 EBITDA ≤ 0 breaches were net-cash pre-profit companies, which
  is not lender distress (their distress is captured by going-concern events); (b) EBIT and EBITDA add back
  `impairment_expense`, matching lender covenant definitions — statutory EBIT made impairment years look like
  earnings collapses (e.g. EVN FY2016 cover 0.49 with a 27% EBITDA margin). Effect on labels: share of company-years
  in breach 20.1% → 13.3%; 2-year onset rate among at-risk origins 24% → 13.4%. The label is reported as
  "covenant-level financial stress"; administrations and lender-driven recapitalisations are reported separately as
  severe distress.
- 2026-12-17 (before any model output was compared with outcomes): removed the REIT interest-cover < 2.0x rule.
  Statutory REIT EBIT includes fair-value movements on investment property (e.g. DXS FY2024 EBIT margin −95%),
  which lender interest-cover covenants exclude; revaluations are not an extracted field, so the rule labelled
  revaluation years as distress (48 of 59 REIT breaches). REITs are now in breach on gearing > 45% or distress events.
- 2026-12-17: extraction audit added — 120 randomly sampled extracted values re-read from the cited page by a
  stronger model (`audit_set=random_model` in `data/asx/extract_audit.csv`), in addition to the 73-value manual
  development audit.
