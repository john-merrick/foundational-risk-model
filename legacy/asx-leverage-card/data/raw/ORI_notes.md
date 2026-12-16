# ORI (Orica Limited): fundamentals notes

- All figures are A$ millions; Orica reports in A$, so no currency conversion.
- The fiscal year ends 30 September. H1 = 1 Oct–31 Mar and H2 = 1 Apr–30 Sep; `fiscal_year` is the calendar year in which 30 September falls.
- Coverage is H1/H2 for every year FY2012–FY2026 (30 rows, latest period 2H FY2026). FY2012–FY2014 are also given as halves because Orica's compendiums report them.
- Page numbers in `source` are PDF page indices.

## Documents (saved in `data/sources/ORI/`)

Base URL `B` = `https://edge.sitecorecloud.io/oricaaustraf332-oricaxmcloud01d-productionae9b-32b6/media/project/orica/orica/documents/investor/financial-results/`. Links were collected from https://www.orica.com/en/investors/financial-results.

**Group Compendiums (`comp/`)**

These are company-published half-yearly history files. Each one gives full-year, H2 and H1 columns over 3–5 years: sales, EBITDA, D&A, EBIT, net interest, ISI, NPAT, cash flow and balance sheet. For each period the latest compendium that covers it is used, so later restatements win:

| Compendium | Path under `B` | Periods used |
|---|---|---|
| FY2026 | `2026-financial-results/orica-full-year-results-compendium-2026.pdf` (identical to ASX/weblink 03160732) | FY2022–FY2026 |
| FY2025 | `2025-financial-results/2025-fy-results-compendium.pdf` | FY2021 |
| FY2024 | `2024-financial-results/fy2024-group-compendium-4e.pdf` | FY2019–FY2020 |
| FY2022 | `2022-financial-results/2022-full-year-results-group-compendium.pdf` | FY2018; also D&A for FY2022 |
| FY2021 | `2021-financial-results/2021-full-year-results-group-compendium.pdf` | FY2017 |
| FY2020 | `2020-financial-results/2020-full-year-results-group-compendium.pdf` | FY2016 |
| FY2019 | `2019-financial-results/2019-full-year-results-group-compendium.xlsx` | FY2015 |
| FY2018 | `2018-financial-results/2018-full-year-results-group-compendium.xlsx` | FY2014 |
| FY2017 restated | `2017-financial-results/restated-2017-full-year-financial-results-group-compendium.xlsx` | FY2013 |
| FY2016 | `2016-financial-results/group-compendium-combined-september-2016.xlsx` | FY2012 |

- Other compendiums were downloaded and used only to cross-check: FY2012–FY2015 originals and the FY2015 restated version, FY2017 original, FY2022 restated, FY2023, and the half-year compendiums.
- The `.txt` files beside them are text extractions (`pdftotext -layout`, or openpyxl for xlsx).
- `/tmp/ori_parse.py` and `/tmp/ori_build.py` (not committed) parse these files and build the CSV.

**Statutory reports (`rep/`)**

| Files | Coverage | Path |
|---|---|---|
| `hyYYYY_4d.pdf` | Appendix 4D / half-year financial reports, 1H FY2013–1H FY2026 | `B/{YYYY}-financial-results/...appendix-4d.pdf` (exact names in the results archive; 2026 = `2026-financial-results/appendix-4d.pdf`) |
| `fyYYYY_4e.pdf` | Appendix 4E preliminary final reports with full financial statements and notes: FY2012–FY2020, FY2022 | `B/{YYYY}-financial-results/...appendix-4e.pdf`; FY2020 = `2020-full-year-results-preliminary-final-report.pdf` |
| `fy2021_ar.pdf` | Annual Report 2021 | https://announcements.asx.com.au/asxpdf/20211124/pdf/453c00j502j8n0.pdf (no 4E on the Orica site) |
| `fy2023_ar.pdf` | Appendix 4E and Annual Report 2023 | `B/2023-financial-results/appendix-4e-and-orica-2023-annual-report.pdf` |
| `fy2024_ar.pdf` | Annual Report 2024 | `B/2024-financial-results/2024-annual-report-including-appendix-4e.pdf` |
| `fy2025_ar.pdf` | Annual Report 2025 | `B/2025-financial-results/2025-annual-report-including-appendix-4e.pdf` |
| `fy2026_ar.pdf` | Annual Report 2026 | `.../documents/governance/2026-annual-report/1-2026-annual-report-including-appendix-4e.pdf` |
| `hyYYYY_rel.pdf` | Half-year results ASX releases, 2020–2026; source of half-year lease interest | `B/{YYYY}-financial-results/...asx-announcement.pdf` / `...asx-release.pdf` |
| `fy2026_pres.pdf` | FY2026 results presentation; debt maturity chart only | `B/2026-financial-results/fy-2026-presentationfinal.pdf` |

The FY2021 full-year ASX release link on the Orica site returns BlobNotFound. It is not needed because the FY2021 AR covers the same data.

## Basis and field definitions

**Scope.** Everything is on the whole-group basis: continuing plus discontinued operations for the time Orica owned them.
- This is the "Total ... – Orica Group" line in the compendiums.
- The five-year statistics state the same basis: "Results include continuing and discontinued operations".
- It ties to statutory NPAT, cash flow and net debt.
- Discontinued operations: Chemicals (to 27 Feb 2015) and Minova (to 28 Feb 2022).

**Fields**
- **revenue**: "Total Sales – Orica Group" (external sales revenue; excludes other income).
- **ebitda_underlying / ebit_underlying**: company "EBITDA" and "EBIT", meaning before individually significant items (ISI; "individually material items" before FY2018).
  - EBIT is profit before financing costs and income tax.
  - After AASB 16, lease interest sits in net financing costs, so EBIT is already before lease interest. No add-back is needed.
- **ebit_statutory**: EBIT + gross ISI before tax.
  - Orica's ISIs (impairments, write-downs, environmental provisions, restructuring, litigation, gains on disposal) all sit above financing costs.
  - Checks: FY2019 income statement "Profit from operations" 468.8 = 664.7 − 195.9; FY2018 242.8 = 618.1 − 375.3.
  - In years with discontinued operations this is a group figure, not the continuing-only income-statement line.
- **d_and_a**:
  - FY2012–FY2022: "Total Depreciation and Amortisation – Orica Group".
  - FY2023–FY2026: EBITDA − EBIT, because the newer compendiums dropped the D&A row. FY2026 = 516.8, which matches AR note 6 "depreciation and amortisation 516.8".
  - EBITDA − D&A = EBIT to within 0.1 in every row.
- **net_finance_costs**: compendium "Net Interest" = financial expenses − financial income (statutory and group).
  - It includes unwinding of discount on provisions and, from FY2020, lease interest.
  - Check: FY2026 = 214.4 = 193.4 excl. lease interest + 21.0 lease interest (AR note 6/9).
- **lease_interest** (FY2020 onward):
  - FY values come from the 4E/AR (lease interest 12.6, 12.3, 11.8, 15.5, 18.6, 21.7, 21.0 for FY2020–FY2026).
  - H1 values come from the half-year results releases (6.0, 6.2, 5.7, 6.4, 8.7, 10.5, 10.3). 1H FY2020 is the pcp column of the 1H FY2021 release.
  - H2 = FY − H1.
- **npat_statutory**: "NPAT & Individually Significant Items" (attributable to Orica shareholders; matches the income statement).
- **operating_cash_flow**: net cash from operating activities.
- **capex**: "Capital expenditure" cash-flow line = payments for PP&E + payments for intangibles (checked against the statutory cash flow, e.g. FY2026 461.6 + 44.7 = 506.3). It is not the accruals-basis "Total Capital Expenditure" shown from FY2020.
- **dividends_paid**: "Dividends paid – Orica ordinary shares" from the statutory cash flow statement (cash, net of DRP). H1 comes from the 4D and FY from the 4E/AR; H2 = FY − H1. The compendium "Dividends paid" line adds non-controlling-interest dividends and is not used.
- **net_debt_excl_leases**: interest-bearing liabilities (excluding lease liabilities, including overdrafts) less cash and cash equivalents, which is Orica's own "net debt".
  - To FY2019 it is the compendium "Net Interest Bearing Liabilities"; finance leases were immaterial ($0.4m at Sep 2019).
  - From FY2020 it is that line, which includes leases, minus lease liabilities. This equals the 4D/4E "Net debt – excluding lease liabilities".
  - 30 Sep 2021 = 1,479.0: group figure incl. Minova held-for-sale (five-year statistics, FY2021 AR p.179). Continuing only it was 1,521.4.
- **lease_liabilities**: current + non-current lease liabilities from the 4D/4E net debt reconciliations.
  - Blank before FY2020: AASB 117 finance leases of $0.3–0.4m were inside borrowings.
  - Sep 2021 = 260.4 includes held-for-sale Minova leases of 9.6.
- **cash**: cash and cash equivalents. Overdrafts are shown separately in pre-2020 compendiums and included in net debt. Sep 2021 = 593.7 includes Minova cash of 42.7.
- **undrawn_facilities**: "Amount of facilities unused" for committed standby and loan facilities, disclosed in every 4D and 4E. Uncommitted overdraft facilities are excluded. FY2012–FY2014 year-end values come from the pcp columns of the following 4D, because the 4E text extraction of that line is garbled.
- **total_equity**: Net assets including non-controlling interests.
- **shares_outstanding_m**: ordinary shares on issue at period end, from the contributed-equity notes of the 4D/4E/AR (e.g. 463,542,526 at 30 Sep 2026).
- **H2 flows**: the compendium reports the September half-year directly. For revenue, EBITDA, EBIT, NPAT and OCF, H1 + H2 = FY exactly (checked for all 15 years). Only dividends_paid and lease_interest are derived as FY − H1.

## Structural breaks (flag = 1)

| Period | Event |
|---|---|
| 2H FY2015 | Chemicals business sold 27 Feb 2015 (FY2014: $1,145m sales, $67.2m EBIT; in 1H FY2015 for 5 months: $497.4m / $8.3m). First half without Chemicals. |
| 1H FY2020 | AASB 16 adopted 1 Oct 2019, modified retrospective with no restated comparatives. $254.1m of lease liabilities recognised. Lease costs moved from EBITDA to D&A and interest. |
| 2H FY2020 | Exsa (Peru) acquired from 30 Apr 2020, adding 98kt AN volume in 2H FY2020 and $155m of assumed debt. |
| 2H FY2022 | Minova sold 28 Feb 2022 (FY2021 $474.3m sales, $22.0m EBIT; 1H FY2022 $231.1m / $14.7m). Same half: $681.7m share issue proceeds. |
| 2H FY2024 | Terra Insights (29 Feb 2024; one month in 1H FY2024) and Cyanco (30 Apr 2024, $973.1m) acquired. New segments: Specialty Mining Chemicals and Digital Solutions. 1H FY2024 equity and shares already reflect the capital raise for these deals. |

The task brief listed Exsa as an FY2019 break. The filings show the acquisition completed on 30 April 2020, so the break is in 2H FY2020. Other events were not flagged as structural breaks:
- the China joint-venture formation in FY2019 (gain of $50.2m);
- small bolt-ons;
- the FY2024 segment restructure, which did not change group totals.

## Restatements adopted (latest figures used)
- **FY2020**, restated in the FY2021 AR for the IFRIC SaaS/cloud-computing agenda decision:

  | Item | Originally reported | Restated |
  |---|---|---|
  | EBIT | 604.5 | 613.7 |
  | Net interest | 149.6 | 159.0 |
  | ISI | −170.4 | −293.1 |
  | OCF | 277.4 | 144.7 |
  | Capex | 524.1 | 391.4 |
  | Equity at 31 Mar 2020 | 3,741.0 | 3,536.1 |

  - The 30 Sep 2019 balance sheet was also restated (net assets 3,025.4 → 2,866.8).
  - The FY2019 P&L was not restated, so FY2019 capitalised SaaS spending that FY2020+ expenses.
- **1H FY2025 EBIT**: 472.3 → 488.1 ($15.8m of litigation costs reclassified to ISI; 1H FY2026 4D note). Statutory profit is unchanged.
- **FY2013**: restated in FY2014 for AASB 119/AASB 11: sales 6,898.1 → 6,885.2; EBIT 984.8 → 968.1; net assets 3,994.1 → 4,009.9.
- **Segments**: the FY2016 and FY2024 segment restructures restated segment splits only, not group totals.

## Quality checks
- The CSV has the exact v2 header and 30 rows. Every fiscal year has exactly {H1, H2}, and every row has a source.
- H1 + H2 = FY for revenue, EBITDA, EBIT, NPAT and OCF, all within 0.1, in every year. Examples:

  | Year | Revenue | EBIT |
  |---|---|---|
  | FY2026 | 3,884.2 + 4,379.3 = 8,263.5 | 512.0 + 544.9 = 1,056.9 |
  | FY2012 | 3,290.7 + 3,383.4 = 6,674.1 | 418.7 + 603.9 = 1,022.6 |

- EBITDA − D&A = EBIT in every row.
- **Seasonality**: H2 usually carries higher EBIT. Operating cash flow is heavily H2-weighted because of working-capital seasonality (e.g. 1H FY2023 OCF 1.5 vs 2H 897.2; 1H FY2022 −156.7).
- **Cross-checks against Orica's own figures**:
  - Net debt excl. leases matches the five-year statistics for FY2017–FY2025.
  - Leverage: FY2026 net debt 2,145.7 / pre-AASB16 EBITDA 1,470.9 = 1.46x, as reported.
  - Gearing and interest cover are consistent.

## Ambiguities / caveats
- **Group basis**: revenue and EBIT fall mechanically at the Chemicals and Minova exits; see the structural breaks. On a continuing-only basis:
  - FY2014 restated continuing sales were 5,721.5 and EBIT 862.5 (FY2015 restated compendium).
  - FY2021 continuing sales were 5,207.9 and EBIT 404.6.
- **Very large ISIs** make statutory EBIT and NPAT volatile:

  | Period | Pre-tax ISI | Nature |
  |---|---|---|
  | 2H FY2012 | −367.2 | Minova goodwill write-down |
  | 2H FY2015 | −1,884.4 | |
  | 1H FY2018 | −340.1 | |
  | FY2019 | −195.9 | |
  | FY2020 | −293.1 | |
  | FY2021 | −453.9 | |
  | FY2022 | −274.0 | |
  | 1H FY2024 | +166.8 | gains |
  | 1H FY2025 | −330.5 | litigation |
  | FY2026 | −358.7 | |

- **Undrawn facilities**: these are committed facilities, unused at the balance date. Total liquidity (cash plus undrawn) is cited by Orica (e.g. $2,329m at Sep 2026).
- **Debt maturity (meta)**: a 12–24 month principal maturity is not disclosed, so `debt_maturing_within_24m` is null. Within 12 months is the carrying value of current interest-bearing liabilities excl. leases: $448.8m at 30 Sep 2026 (USPP bonds $423.4m, CEFC $22.5m repaid in Oct 2026, other $2.9m).
- **Floating-rate share after swaps**: 47% (FY2026 AR note 9(a)).

## v3 additions: KPIs, working capital, events, debt profile

**Files**: `ORI_kpis.csv`, `ORI_wc.csv`, `ORI_events.csv`; meta key `debt_profile`.

- **`an_volume_kt`**: Orica's "SALES - AN Tonnes" Total Continuing Operations row in the results compendia (AN prill/solution + bulk & packaged emulsion; this is also Orica's "explosives volume", so `explosives_volume_kt` is not filled separately). Each half is taken from the latest compendium covering it, and both halves are company-reported (no derivation).
  - H1 FY2013 and H2 FY2013 come from the FY2014 compendium on a **different, pre-restatement basis** (Mining Services incl. "OMS Other"; FY2014 on that basis is 3,864.6 vs 3,776.7 restated).
  - **Gaps**:
    - FY2012 halves: not in any compendium/report on file.
    - H2 FY2024–FY2026: from FY2024 Orica stopped disclosing AN/emulsion tonnes. Segments were reorganised into Blasting Solutions / Specialty Mining Chemicals / Digital Solutions, and only % changes and sodium-cyanide charts are given.
  - Region-level 4E/release tables reconcile to the compendium totals (e.g. FY2021 1,745 + 1,013 + 929 + 406 = 4,093.5 vs 4,093.5).
- **Segment EBIT** (`ebit_*`, A$m): current three-segment structure, H1 FY2023–H2 FY2026, from the FY2026 compendium (restated). Earlier regional segment EBIT (APA, North America, LatAm, EMEA, Minova) is not included because of structural changes.
- **`revenue_per_tonne`**: not reported by Orica (blank).
- **Working capital**: the compendium "Trade Working Capital" block (Inventories, Trade Receivables, Trade Payables) at each Mar/Sep balance date. These are **trade** items only (not "trade and other"), which is Orica's own definition. Values come from the newest compendium containing the date. All 30 periods are filled.
- **Events**:
  - Covered: Chemicals sale (19 Nov 2014); $400M buy-back (2 Mar 2015, cancelled 18 Nov 2015); Aug 2015 outlook downgrade; DPS cuts vs pcp (May 2016, Nov 2016, Nov 2017, May 2018, May 2020, Nov 2020, May 2021); Exsa acquisition with $500M placement + $17.3M SPP (Feb–Mar 2020); Feb 2021 trading downgrade and CEO exit; S&P outlook negative (2 Mar 2021) and back to stable (Dec 2022); Cyanco with $400M placement + $65M SPP (Feb–Mar 2024); individually significant items ≥ ~A$190M pre-tax (recorded as `impairment` with the full ISI amount, composition described where disclosed).
  - Dates are results-release dates where a media release date exists; otherwise the directors' dividend-declaration date in the 4D/4E.
  - **Gaps**:
    - S&P BBB+→BBB downgrade ("on revised criteria", c. 2013–2014) not dated.
    - Moody's history not collected.
    - Terra Insight and Axis acquisitions not listed (below materiality).
    - Placement discounts not stated in completion releases.
    - The Exsa consideration (A$302M) is from press (SMH).
- **Debt profile** (30 Sep 2026): Orica does not disclose drawn debt by maturity year. Only undiscounted principal+interest buckets are given, plus an unlabelled chart. The ladder therefore only has FY2027 = current borrowings 448.8 (fixed-rate bonds 423.4 + CEFC 22.5 + other 2.9). Fixed share is 53% after swaps. Currency mix is not usable (null). Covenant thresholds (gearing <57.5%, interest cover >2.0x) are per S&P's Mar 2021 research update.

## Cost structure (contract v4)

File: `ORI_costs.csv`, one FY row per fiscal year FY2012–FY2026 (FY ends 30 September; `period_end` = 30 Sep). A$m.

**Basis**
- Every row uses the statutory income statement, which is presented by nature, from that year's own report (`rep/fyYYYY_4e.pdf` or `rep/fyYYYY_ar.pdf`), current-year column.
- These are **continuing operations** per the contract. This differs from the whole-group basis of `ORI.csv`:
  - Chemicals is excluded from FY2015 (FY2012–FY2014 statements were whole group, because nothing was then classified as discontinued).
  - Minova is excluded from FY2021.
- Page numbers are PDF page indices.
- FY2018: the 4E text layer is font-garbled, so the income statement (p.51) and the ISI table (p.60) were read by OCR. They agree exactly with the FY2018 comparatives in the FY2019 4E.

| FY | Source | Total | Mat. | Emp. | Occ. | D&A | Mat/Emp/Occ/D&A % |
|---|---|---|---|---|---|---|---|
| 2012 | FY2012 Appendix 4E p.3 income statement | 5,756.4 | 3,258.1 | 1,114.2 | 67.0 | 251.4 | 56.6/19.4/1.2/4.4 |
| 2013 | FY2013 Appendix 4E p.3 income statement | 5,984.0 | 3,307.8 | 1,246.6 | 66.9 | 284.4 | 55.3/20.8/1.1/4.8 |
| 2014 | FY2014 Appendix 4E p.37 income statement | 5,956.7 | 3,276.5 | 1,266.6 | 68.2 | 300.8 | 55.0/21.3/1.1/5.0 |
| 2015 | FY2015 Appendix 4E p.35 income statement | 5,051.1 | 2,671.9 | 1,135.1 | 53.8 | 292.7 | 52.9/22.5/1.1/5.8 |
| 2016 | FY2016 Appendix 4E p.49 income statement | 4,536.3 | 2,272.2 | 1,092.5 | 41.1 | 265.9 | 50.1/24.1/0.9/5.9 |
| 2017 | FY2017 Appendix 4E p.51 income statement | 4,492.4 | 2,229.1 | 1,051.1 | 46.1 | 261.2 | 49.6/23.4/1.0/5.8 |
| 2018 | FY2018 Appendix 4E p.51 income statement (OCR) | 4,817.9 | 2,453.9 | 1,149.5 | 69.6 | 266.9 | 50.9/23.9/1.4/5.5 |
| 2019 | FY2019 Appendix 4E p.51 income statement | 5,268.3 | 2,744.3 | 1,250.2 | 78.4 | 276.4 | 52.1/23.7/1.5/5.2 |
| 2020 | FY2020 Appendix 4E p.46 income statement | 5,059.3 | 2,578.1 | 1,241.8 | – | 351.3 | 51.0/24.5/–/6.9 |
| 2021 | FY2021 AR p.110 income statement | 4,883.4 | 2,449.8 | 1,111.2 | – | 358.1 | 50.2/22.8/–/7.3 |
| 2022 | FY2022 Appendix 4E p.40 income statement | 6,604.2 | 3,909.5 | 1,223.7 | – | 385.8 | 59.2/18.5/–/5.8 |
| 2023 | FY2023 AR p.117 income statement | 7,278.7 | 4,226.5 | 1,423.6 | – | 392.5 | 58.1/19.6/–/5.4 |
| 2024 | FY2024 AR p.61 income statement | 6,920.1 | 3,608.6 | 1,556.7 | – | 431.9 | 52.1/22.5/–/6.2 |
| 2025 | FY2025 AR p.55 income statement | 7,250.0 | 3,707.9 | 1,640.2 | – | 498.9 | 51.1/22.6/–/6.9 |
| 2026 | FY2026 AR p.57 income statement | 7,265.5 | 3,835.3 | 1,702.4 | – | 516.8 | 52.8/23.4/–/7.1 |

**Definitions**
- **total_expenses**: the sum of the statement's expense lines, before the equity-accounted share and net financing costs, and excluding individually significant/material items (ISIs).
  - It reconciles to the statement "Total" every year, e.g. FY2015 5,051.1 + impairments 1,890.9 − associates 39.0 = 6,903.0.
  - FY2026 also reconciles: the sum of lines 7,646.0 − ISIs 380.5 = 7,265.5.
- **materials**:
  - FY2012–FY2014: "raw materials and consumables used and finished goods purchased for resale" + change in inventories.
  - From FY2015: the single line "raw materials and inventories".
- **employee**:
  - FY2012–FY2014: share-based payments + other employee benefits expense.
  - From FY2015: employee benefits expense.
- **occupancy**: "lease payments – operating leases" (FY2012–FY2019). This covers all leased asset classes, not only property.
- **d_and_a**:
  - FY2012–FY2014: depreciation + amortisation.
  - From FY2015: the combined line.
  - Includes right-of-use depreciation from FY2020.

**Exclusions (ISIs)**
- Separately presented ISI and impairment lines are excluded every year: goodwill impairment FY2012/FY2013; FY2015 impairments 1,890.9; FY2016 Chile 21.3; FY2017 0.1; FY2018–FY2025 every ISI line (gains as well as costs). Amounts are in `scope_note`.
- FY2018 and FY2019 restructuring (35.2 / 21.5) was not a separate line. FY2019 4E note 1(e) fn 2 states it sat in employee benefits, so it is removed from employee and from the total.
- FY2026 reclassified the statement so that ISIs are embedded. Per note 3(c) (p.68):
  - CF Industries disruption 42.0 is removed from materials and from the total.
  - Litigation 274.6 and Nelson Brothers transaction costs 4.1 sit in purchased services/other and are removed from the total.
  - Restructuring 59.8 is spread over employee, materials and other without amounts, so it is removed from the total only. Employee and materials therefore still contain an undisclosed part of it.

**Blanks**
- `occupancy` is blank for FY2020–FY2026.
- With AASB 16 the operating-lease line disappeared, and the statement shows no short-term/low-value lease expense line.

**Year-to-year moves**: no share moves by more than 10 pp.
- Largest: materials +9.0 pp in FY2022 (raw materials and inventories 2,449.8 → 3,909.5 while employee costs rose only 10%) and −6.0 pp in FY2024 (4,226.5 → 3,608.6).
- FY2015 is the first continuing-only year (Chemicals out). The materials share fell 2.1 pp that year.

### Contracted services (v4.1)

- `contracted` = "Outgoing freight" on the face of the same income statement, every year FY2012–FY2026. No new pages. FY2018 is from the OCR of 4E p.51 (280.9, matching the FY2019 comparative).
- "Purchased services" (FY2012–FY2020) and "Purchased services and other expenses" (from FY2021) are not included. They are a broad, undefined mix; from FY2021 they are merged with other expenses, so including them would break the series. They stay in other.
- FY2026: the note 3(c) ISIs sit in raw materials, employee and purchased services/other, not in outgoing freight, so freight needs no adjustment.
- FY2012–FY2014 include Chemicals (whole group); FY2015 is continuing only (323.4 → 255.8).
- Share of total: 5.3% (FY2012) → 5.0% (FY2026), range 4.7–6.2%. No move above 10 pp.
