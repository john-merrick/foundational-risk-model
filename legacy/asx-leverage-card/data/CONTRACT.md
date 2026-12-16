# Fundamentals data contract (v2: half-yearly)

One file set per company in `data/raw/`:

- `{TICKER}.csv`: fundamentals, one row per reporting period
- `{TICKER}_meta.json`: debt profile and definitions at the latest balance date
- `{TICKER}_notes.md`: documents used (URLs), definitions, restatements, ambiguities

Source documents go in `data/sources/{TICKER}/`. Only **fundamental** data from company filings (annual reports, interim/half-year reports, Appendix 4D/4E, results presentations, company-published financial history files). **No** share prices, market capitalisation, multiples or volatility.

## CSV header (exact)

```
ticker,fiscal_year,period,period_end,revenue,ebitda_underlying,ebit_underlying,ebit_statutory,d_and_a,net_finance_costs,lease_interest,npat_statutory,operating_cash_flow,capex,dividends_paid,net_debt_excl_leases,lease_liabilities,cash,undrawn_facilities,total_equity,shares_outstanding_m,structural_break,source
```

## Periods

- `period` is `H1`, `H2` or `FY`. For each `fiscal_year` provide **either** an `H1` and an `H2` row **or** a single `FY` row, never both.
- Target: half-years (`H1`/`H2`) from fiscal year 2015 through the latest reported period; `FY` rows for FY2012–FY2014 (or halves if easily available). If the latest reported period is an H1 (e.g. December year-end companies that reported H1 2026 in August 2026), include that `H1` row alone for the final fiscal year.
- `fiscal_year`: the calendar year in which the fiscal year ends (FY ending 30 June 2026 -> 2026; year ending 31 Dec 2025 -> 2025; year ending 30 Sep 2026 -> 2026). `period_end`: YYYY-MM-DD of the period end.
- **Flow items** (revenue, EBITDA, EBIT, D&A, finance costs, lease interest, NPAT, operating cash flow, capex, dividends paid) are amounts **for that period only** (6 months for H1/H2, 12 months for FY).
- **H2 flows = FY − H1** unless the company reports the second half directly. Use H1 and FY on the same (restated) basis; say "H2 derived FY−H1" in `source`.
- **Balance-sheet items** (net debt, lease liabilities, cash, undrawn facilities, equity, shares) are **at period_end**. For `H2` that is the full-year balance sheet.

## Fields

All money in A$ millions (if a company reports in another currency, convert at the company-disclosed rate and say so; avoid such companies where possible). Numbers only: no commas or `$`, negatives with a leading `-`. Leave a field blank rather than guess. Never fabricate or interpolate.

| Field | Rule |
|---|---|
| revenue | Headline revenue, defined consistently across all periods; state the definition in notes |
| ebitda_underlying / ebit_underlying | Company's underlying (before significant items) figures; if none, statutory continuing-operations figures, stated in notes. EBIT **before** net finance costs; post-AASB 16, lease interest sits in finance costs (if the company reports EBIT after lease interest, add it back and say so) |
| ebit_statutory | Statutory EBIT (before finance costs) |
| d_and_a | Depreciation and amortisation, positive; consistent with EBITDA − EBIT where possible |
| net_finance_costs | Total net finance costs incl. lease interest, positive = cost |
| lease_interest | Interest on lease liabilities, positive; blank before AASB 16 |
| npat_statutory | Statutory NPAT attributable to shareholders |
| operating_cash_flow | Net cash from operating activities |
| capex | Payments for PP&E and intangibles, positive |
| dividends_paid | Cash dividends paid to the company's shareholders in the period, positive |
| net_debt_excl_leases | Interest-bearing borrowings minus cash, **excluding** lease liabilities (positive = net debt, negative = net cash) |
| lease_liabilities | Total lease liabilities; blank before AASB 16 unless disclosed |
| undrawn_facilities | Undrawn committed facilities if disclosed (often only annually; blank otherwise) |
| total_equity | Total equity |
| shares_outstanding_m | Ordinary shares on issue at period end, millions |
| structural_break | `1` on the **first** period whose figures are not comparable with the same period a year earlier because of a demerger, major acquisition or divestment, or accounting change (e.g. first AASB 16 period); else `0`. Explain in notes |
| source | Short citation, e.g. `1H FY2024 Appendix 4D p.3; FY2024 AR p.88` |

Prefer the most recent restated figures (later reports' comparatives) and note restatements.

## Meta JSON

```json
{"ticker": "...", "name": "...", "sector": "GICS sector / industry", "fy_end_month": 6,
 "revenue_definition": "...", "ebit_definition": "...", "latest_balance_date": "YYYY-MM-DD",
 "gross_debt_excl_leases": null, "debt_maturing_within_12m": null, "debt_maturing_within_24m": null,
 "floating_rate_share_after_hedging": null, "floating_rate_share_source": "...",
 "structural_breaks": [{"fiscal_year": 2020, "period": "H1", "description": "..."}],
 "data_caveats": ["..."]}
```

Debt maturity and floating-rate share come from the latest annual report's borrowings and financial risk notes; use `null` if not disclosed.

## Quality checks before finishing

- The CSV parses with the exact header; each fiscal year has {H1, H2} or {FY}; every row has a source.
- `ebitda_underlying − d_and_a ≈ ebit_underlying` (flag mismatches in notes).
- H1 + H2 = reported FY for revenue and underlying EBIT.
- Values are in plausible ranges; seasonality looks sensible.

## Optional: lease cash flows (`{TICKER}_leases.csv`)

Needed for the lease-free ("bank basis", frozen-GAAP) covenant measure. One row per period in `{TICKER}.csv`
from the first AASB 16 period onward (same `fiscal_year`, `period`, `period_end`).

```
ticker,fiscal_year,period,period_end,lease_principal_paid,lease_interest_paid,source
```

- `lease_principal_paid`: cash repayment of lease liabilities in the period (financing cash flows, "payment of lease liabilities / principal portion"), positive, A$m.
- `lease_interest_paid`: cash interest on lease liabilities in the period, positive; blank if not separately disclosed (the model then uses `lease_interest` from the main file).
- H2 = FY − H1 as in the main file. Leave blank rather than guess.
- Where only full-year figures are disclosed for a year reported in halves, add an extra `FY` row for that year (keep the blank H1/H2 rows). It is used for the fiscal-year and H2 trailing-twelve-month totals only. If no lease cash data is available, principal is estimated at `lease_principal_rate` × lease liabilities and flagged.

## Optional: input costs (`{TICKER}_inputs.csv`)

A single major input-cost line reported in the income statement or segment notes (e.g. Qantas fuel, BlueScope raw materials), for every period in `{TICKER}.csv`.

```
ticker,fiscal_year,period,period_end,input_cost,source
```

- `input_cost`: expense for the period, positive, A$m, on the same scope (continuing operations, underlying where applicable) as `revenue` and `ebit_underlying` in the main file, so that `revenue − ebit_underlying − input_cost` is the remaining operating cost base.
- Record the line's name and definition in `{TICKER}_meta.json` under `"input_cost": {"name": "...", "definition": "...", "hedging": "..."}` and in the notes.

# v3 additions: generative-model inputs

All files below are optional per company but requested for all 13 test companies. Same rules: fundamentals
from company filings only, cite every row, leave blank rather than guess, H2 = FY − H1 for flows.

## Operating KPIs (`{TICKER}_kpis.csv`), long format

```
ticker,fiscal_year,period,period_end,kpi,value,unit,kind,basis,source
```

- One row per (period, kpi). Same periods as `{TICKER}.csv` (`H1`/`H2`/`FY`); add an `FY` row for a year
  reported in halves only if half values are not disclosed (as for leases).
- `kpi`: snake_case id from the company's KPI list in `data/kpi_catalog.md` (add new ids there if needed).
- `kind`: `volume` (physical/transaction quantity), `price` (realised price, yield, ARPU, margin per unit),
  `growth` (company-reported % growth, e.g. comparable sales), `stock` (point-in-time count, e.g. stores,
  subscribers, work in hand), `mix` (segment revenue or share).
- `unit`: e.g. `m`, `bn`, `kt`, `ML`, `A$m`, `A$`, `c/RPK`, `pct`, `US$/bbl`. Percentages as numbers (3.2 = 3.2%).
- `basis`: `period` for flows over the period, `end` for stocks at period end, `yoy` for growth vs same
  period a year earlier.
- For flows that only exist as FY totals and H1, derive H2 = FY − H1 and say so; never derive rates or
  averages this way (leave H2 blank unless reported).

## Working capital (`{TICKER}_wc.csv`)

```
ticker,fiscal_year,period,period_end,trade_receivables,inventories,trade_payables,source
```

Balance-sheet values at period end, A$m (trade and other receivables / inventories / trade and other payables,
current). One row per period in `{TICKER}.csv`.

## Events (`{TICKER}_events.csv`)

```
ticker,date,event_type,magnitude,unit,description,source
```

From 1 July 2011 to the latest report. `date` = ASX announcement date (YYYY-MM-DD). `event_type` one of:
`equity_raise` (placement/entitlement/SPP; magnitude = A$m raised; description incl. discount if disclosed),
`buyback`, `dividend_cut` (magnitude = % change in DPS vs prior corresponding period), `dividend_suspension`,
`dividend_reinstated`, `guidance_downgrade`, `guidance_upgrade`, `guidance_withdrawn`, `rating_downgrade`,
`rating_upgrade`, `rating_outlook_negative`, `rating_outlook_positive` (agency and new rating in description),
`covenant_waiver` (or amendment/relief), `impairment` (A$m, pre-tax), `major_acquisition`, `major_divestment`
(A$m consideration), `ceo_exit`, `cfo_exit`, `restructuring` (A$m cost). Include every equity raise, dividend
cut/suspension, rating action and covenant waiver; other types where material (≥ ~5% of revenue/assets or
flagged by the company as significant).

## Debt and hedging at the latest balance date (meta JSON additions)

```json
"debt_profile": {
  "as_at": "YYYY-MM-DD",
  "maturity_ladder": [{"fiscal_year": 2027, "amount": 0.0}],
  "committed_facilities_total": null, "drawn": null,
  "fixed_rate_share_after_hedging": null,
  "currency_mix": {"AUD": null, "USD": null},
  "covenants_disclosed": "text or null",
  "credit_rating": {"agency": "S&P", "rating": "BBB+", "outlook": "stable", "date": "YYYY-MM-DD"},
  "source": "..."
},
"input_hedging": {"pct_hedged_next_12m": null, "pct_hedged_12_24m": null, "description": "...", "source": "..."}
```

`maturity_ladder`: drawn debt excluding leases by fiscal year of maturity (A$m, face value), as disclosed in the
liquidity / borrowings note. `input_hedging` only for companies with an input-cost line.

## Macro and industry series (`data/macro/`)

See `data/macro/SPEC.md`. One CSV per series plus `data/macro/catalog.csv`.

# v4 addition: cost structure (`{TICKER}_costs.csv`)

Expenses by nature from each annual report, used to measure operating leverage from the cost base itself
(which costs move with revenue) rather than only from past revenue falls. Same rules: company filings only,
cite every row, leave blank rather than guess.

```
ticker,fiscal_year,period,period_end,total_expenses,materials,employee,occupancy,d_and_a,contracted,scope_note,source
```

- One `FY` row per fiscal year in `{TICKER}.csv` (FY2012 to the latest complete fiscal year). Half-year rows are
  not required. `period_end` as in the main file. A$m, positive.
- Take every line from the **same note or statement** (usually "Expenses" / "Profit before tax includes" /
  "Expenses by nature"), so the shares are internally consistent. Use the current-year column of that year's
  annual report (not later restatements), continuing operations.
- `total_expenses`: total operating expenses in that same note/statement before net finance costs and income tax,
  i.e. the sum the lines below are part of. If the note does not give a total, use revenue + other income − EBIT
  from the same income statement and say so in `scope_note`. Exclude separately reported significant/
  non-recurring items (impairments, restructuring, gains/losses on disposal) from the total and from every line
  where the filing allows; record what was excluded in `scope_note`.
- `materials`: cost of goods sold / raw materials and consumables used / purchases incl. change in inventories /
  fuel / cost of sales of goods. For retailers presenting expenses by function, "cost of sales" counts here
  (state it in `scope_note`).
- `employee`: employee benefits expense (wages, salaries, superannuation, share-based payments, other on-costs).
- `occupancy`: property / occupancy expense, including rent expensed in the income statement (pre-AASB 16
  operating lease rentals; post-AASB 16 short-term, low-value and variable lease payments). Not right-of-use
  depreciation, which belongs in `d_and_a`.
- `d_and_a`: depreciation and amortisation (incl. right-of-use depreciation from FY2020), excluding impairment.
- `contracted` (v4.1): purchased services that scale with activity, disclosed as separate lines in the same note:
  subcontractor / contractor costs, contracted or outsourced services, freight, distribution and transport, waste
  disposal / tipping fees and landfill levies, commissions paid to agents, and airline "aircraft operating –
  variable" (landing, navigation, handling). Sum the qualifying lines and list them in `scope_note`. Never include
  anything already in `materials` (e.g. Telstra's goods and services purchased, retailers' cost of sales).
- Leave any line blank when it is not disclosed; never derive it from other years or segments. Lines not listed
  (contractors, marketing, freight, IT, repairs, other) are left in the total and treated as "other".
- `scope_note`: one sentence on scope and definitions for that year (statutory vs underlying, function vs nature,
  exclusions, discontinued operations, changes vs the previous year).
- `source`: document and PDF page (as in `{TICKER}_inputs.csv`).
- Check before finishing: materials + employee + occupancy + d_and_a + contracted ≤ total_expenses for every row; each share
  moves plausibly year to year (explain jumps above 10 percentage points in `scope_note`).
