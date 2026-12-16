# ASX leverage cards (prototype)

Operating and financial leverage cards for ASX200 companies built **only from reported fundamentals**:
no share prices, market values or volatility.

Sample (13): Wesfarmers (WES), BlueScope (BSL), Qantas (QAN), JB Hi-Fi (JBH), Woolworths (WOW), Telstra (TLS),
Sonic Healthcare (SHL), Cleanaway (CWY), Downer (DOW), Ampol (ALD), Orica (ORI), Treasury Wine Estates (TWE),
Flight Centre (FLT). Financials and REITs are out of scope (different leverage mechanics).

```bash
uv sync
uv run leverage-card                 # every data/raw/*.csv -> output/{TICKER}.html, .json, index.html
uv run leverage-card --tickers WES QAN
uv run pytest
```

## Data

`data/CONTRACT.md` defines the files each company needs in `data/raw/`:

- `{TICKER}.csv`: one row per reporting period. Half-years (`H1`/`H2`) from FY2015, with `FY` rows allowed for earlier years. Flows are for the period, the balance sheet is at period end, and H2 flows are FY − H1 on the same restated basis. Every row cites its source documents.
- `{TICKER}_meta.json`: debt maturities, floating-rate share, sector and definitions at the latest balance date.
- `{TICKER}_notes.md`: document URLs, definitions, restatements and gaps.
- Optional `{TICKER}_leases.csv`: lease principal and lease interest paid from the cash-flow statement, per period (full-year rows allowed where halves are not disclosed, e.g. TWE). All 13 companies have one.
- Optional `{TICKER}_inputs.csv` plus an `input_cost` meta key: a company-reported input expense line (Qantas fuel; BlueScope raw materials and consumables). These are reported costs, not commodity prices.

Periods whose figures are not comparable with a year earlier (demergers, large acquisitions, AASB 16 adoption, changes in the underlying definition) are flagged `structural_break=1`. Changes spanning a break are excluded from estimation. Source documents are kept in `data/sources/{TICKER}/` (git-ignored).

## Method

1. **Views** (`data.py`):
   - Complete fiscal years: summed halves with the year-end balance sheet.
   - Trailing-twelve-month (TTM) position at every period end. The card starts from the latest TTM, e.g. Ampol's TTM to June 2026.
   - Year-on-year observations for estimation. Each half is compared with the same half a year earlier, which removes seasonality and roughly doubles the sample versus annual data. Years with only FY data contribute annual changes.
2. **Cost elasticity** (`elasticity.py`): Bayesian regression of Δln(cost base) on Δln(revenue) with a separate slope for falling revenue (sticky costs), Gibbs-sampled with weak priors (`config.py`). The cost base is revenue − EBIT, or that less the input line where one is reported; the input line gets its own elasticity γ. Every downstream metric carries the posterior.
3. **Robustness:** the elasticities are re-fitted without FY2020–FY2023 (COVID collapse, rebound and emergency cost actions). The card flags when downside operating leverage moves by more than 1.5x.
4. **Static leverage** (`metrics.py`): revenue shocks move other costs by (1 + shock)^ε and the input line by (1 + shock)^γ. Input price shocks raise the input line at unchanged volume, with 0%, 50% (default) or 100% recovered in revenue. D&A, lease cash and net debt are held at the latest balance date.
5. **Two covenant bases:** reported (net debt incl. leases / EBITDA, EBIT / net finance costs) and bank (frozen GAAP, lease-free): net debt excl. leases / EBITDAaL, where EBITDAaL = EBITDA − lease principal − lease interest paid, and interest cover excluding lease interest. Both use 3.0x proxies.
6. **Simulation** (`simulate.py`): 2-year illustrative Monte Carlo from the latest TTM position. Revenue growth is block-bootstrapped from complete fiscal years, with COVID-episode blocks down-weighted to 5%. Where an input line exists, its price change is drawn from the same years, so input inflation keeps its historical co-movement with revenue. Cost response comes from the posterior, and cash flows feed net debt. Tracks both covenant bases. Runs with and without a management response playbook.
7. **Rendering** (`render.py`, `charts.py`): a self-contained HTML card and JSON summary per company, plus a sector-sorted comparison page.

All judgment calls (proxy covenants, default floating share, tax rate, lease cash, episode years, playbook rules) are in `src/leverage_card/config.py`.

## Reading the results

- **ε ≥ ~1 means the downside is not identified.** If costs have historically fallen one-for-one with revenue (Ampol, Orica, Downer, Telstra), the revenue swings were mostly price pass-through or divestments, not volume. DOL near zero then says nothing about a volume-led downturn, and the card flags it.
- **COVID sensitivity.** Sonic, BlueScope, Wesfarmers, Telstra and Qantas estimates change materially without FY2020–23; check the sensitivity row on the card.
- **Reported vs bank leverage.** Reported net debt / EBITDA includes lease liabilities. Bank-basis leverage removes leases from debt and rent-equivalent lease cash from EBITDA; lease-heavy retailers look much less levered on it (Woolworths 2.5x reported vs 0.9x bank). Lumpy lease buyouts (Qantas FY2023–24 aircraft) temporarily depress EBITDAaL.
- **Input γ includes price co-movement.** Qantas fuel rises faster than revenue (γ ≈ 1.3–1.4) because fuel prices and fares move together; the price-shock table isolates a pure input price rise.
- **Client-cash businesses.** Flight Centre's cash includes client money, so its net debt is structurally negative and seasonal.
- **Balance-sheet-only acquisitions.** Ampol's EG Australia acquisition (30 June 2026) is in the latest balance sheet but not yet in TTM earnings, which inflates its current leverage.

## Limitations

- **One input line at most, and only for Qantas and BlueScope.** No segment-level cost structures. BlueScope's raw-materials line is not netted for inventory changes, and before FY2018 it includes small businesses outside reported revenue. Hedging is described, not modelled.
- **Covenants are not disclosed,** so the 3x thresholds are proxies.
- **Underlying figures are company-defined.** Definitions change over time; see each notes file. A few values are derived or estimated where filings are incomplete; this is documented per company.

## Structural risk score (`src/leverage_card/structural/`)

```
uv run python -m leverage_card.structural.cli score         # today's scores -> output/structural/risk_scores.csv
uv run python -m leverage_card.structural.cli reliability   # point-in-time 2017H1–2026H1 + monthly (~30 s) + report
uv run python -m leverage_card.structural.cli report        # rebuild output/structural/structural_report.html
```

The headline risk score. Measured components per company at each reporting date, no forecast drivers:

1. **Operating leverage**: downside cost elasticity from the company's own half-years with revenue down ≥ 2% year on
   year (Σ dc·dr / Σ dr²), blended with the elasticity implied by its cost base (6 observations-equivalent): shares of
   materials and contracted services (variability 1.0), employee costs (0.5), occupancy (0), D&A (0) and other costs
   (0.5) in the latest annual expense note (`data/raw/{TICKER}_costs.csv`, contract v4/v4.1). Without an expense note
   the sector's downturns are the prior (3 observations-equivalent). Downside DOL = (revenue − elasticity × costs) / EBIT.
2. **Financial leverage**: breakeven revenue fall R* to bank leverage 3.0x (or EBITDAaL ≤ 0), bank cover 3.0x or
   EBIT ≤ 0, with D&A, lease cash, net debt and interest held at today's values.
3. **Environment**: one official market series per company (`data/structural/market_map.csv`, with reasons and
   caveats), every historical 6/12/24-month window since 1990, mixed 50/50 with a **tail library** of 68 official
   activity and price series from Australia, the US and the UK (Federal Reserve G.17, US Census, World Bank Pink
   Sheet, ONS; from 1960 where available; `data/tails/`, refetch with
   `uv run --with openpyxl python data/tails/fetch_tails.py`). Library windows are standardised by their own
   series' typical swing and rescaled to the company's market, so a market can suffer a fall it has not had yet.
   Scaled by the company's revenue sensitivity β: its own slope weighted by how much its market moved in the sample
   (Σ squared market deviations) against a prior β = 1 worth 6 typical market years (locked rule); plus its own
   trend and past idiosyncratic shocks.
4. **Margin squeeze** (`margin.py`; companies whose latest expense note has materials ≥ 50% of costs): breakeven gross-
   profit fall S* at unchanged revenue; environment = annual changes in the company's gross margin mixed 50/50 with a
   spread library of official price ratios (refining cracks, steel vs iron ore, urea vs gas; `data/tails/spreads.csv`).

Through-the-cycle score = 1 − (1 − P(revenue fall ≥ R*)) × (1 − P(margin fall ≥ S*)). **Distance to distress** = the
nearer channel's (expected 2-year change − the fall to its breakeven) in units of its typical 2-year swing: a continuous
ranking of every company. Current-environment score reweights the own-market revenue part by today's scenario weights.
The report tests each component (EBIT after actual revenue falls; realised revenue and margin falls vs the predicted
distributions), the score and distance to distress against actual distress onsets, the library weight and β rule
(sensitivity), and compares the revenue channel alone and the generative versions on the same company-origins.

The generative model below is kept for reference; it is not the headline score.

## Generative risk model (prototype, `src/leverage_card/gen/`)

```
uv run python -m leverage_card.gen.cli panel      # training panels and target coverage
uv run python -m leverage_card.gen.cli backtest   # rolling-origin backtests vs benchmarks
uv run python -m leverage_card.gen.cli score      # risk scores + scenario matrix -> output/gen/
```

**Structure.** ScenarioFlow-style conditional flow matching in two layers, stress scenarios, then a coded
accounting engine:

1. **Macro nowcast and generator** (`macro.py`): 59 quarterly drivers from 1990 (ABS, RBA, BITRE, petroleum
   statistics, Medicare, FRED/EIA, worldsteel, ONS, Stats NZ; `data/macro/`), year-on-year changes. The panel is
   rebuilt from observations published by a given date (`build_panel(as_of=...)`); an incomplete quarter uses the
   months available, so the view updates monthly. The normal-regime generator is trained with stress quarters
   excluded.
2. **Stress scenarios** (`scenarios.py`): demand recession, travel shock, commodity bust, rate shock and housing
   bust, each defined by a rule on one indicator. Past episodes are replayed with weights = P(active within a
   year | the indicator's current state) from the history before the date (total capped at 0.9).
3. **Company generator** (`company.py`): location = deterministic ridge head (sector exposures to the generated
   macro and industry drivers, heavily penalised company adjustments, sector loadings on own lags and state);
   spread and shape = a flow residual across companies, median-centred at each step. Targets: revenue growth,
   EBIT-margin change, input-cost growth, primary volume and price KPI growth (`data/kpi_catalog.md`), centred on
   each company's own median with pooled scales; residual noise scaled by the geometric mean of own and pooled
   scales.
4. **Calibration** (`backtest.fit_kappa`): spread multiplier κ per sector and horizon, shrunk to the pooled value,
   recency-weighted (half-life 2 years), stress halves excluded, fitted on outcomes reported before the date.
5. **Engine** (`engine.py`): statements by identity, coded financing rules, bank-basis covenants, events.
   Headline distress = bank leverage ≥ 3.0x (or EBITDAaL ≤ 0), bank cover ≤ 3.0x, or TTM EBIT ≤ 0.
   `risk_score` = P(onset within 24 months) for a company not in distress now (also 6 and 12 months),
   mixed over the normal regime and the scenarios; `scenarios.npz` holds the joint per-path outcomes.

Training settings (macro 300 / company 100 flow-matching steps, exposure penalty, residual shrinkage) were
selected on the earliest origins only (macro 2007–2011, company 2017–2018).

### Reliability report

```
uv run python -m leverage_card.gen.cli reliability   # point-in-time + monthly diagnostics, 2017H1–2026H1 (~6.5 min) + report
uv run python -m leverage_card.gen.cli report        # rebuild the report from saved diagnostics
```

Writes `output/gen/reliability/reliability_report.html` and its tables (`diagnostics.csv`, `monthly.csv`,
`drivers.csv`, `kappa.csv`, `scenarios.csv`, `onsets.csv`, `discrimination.csv`, `lead_times.csv`,
`company_reliability.csv`). The report compares against the previous version's tables in
`output/gen/reliability_v1/`.

**Read before using the scores.** Over 185 company-origins there are 12 onset observations from three episodes
(ALD 2024, FLT and QAN in the pandemic). The pandemic onsets were not anticipated (scores ≈ 0 before 2020;
no travel-shock precedent existed), so the pooled 24-month AUC is 0.43; on windows not spanning 2020H1 it is
0.95 vs 0.78 for current bank leverage, which is essentially the single ALD episode. Mean score 16% vs a 6% onset
rate. Backtests use today's restated figures and unrevised macro vintages.
