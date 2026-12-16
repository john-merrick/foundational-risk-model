# TLS (Telstra) — fundamentals notes

Coverage: FY2012–FY2014 as `FY` rows; H1/H2 from 1H FY2015 (Dec-2014) to 2H FY2026 (Jun-2026). Telstra has a 30 June year end; the latest reported period is FY2026, released Aug-2026. All amounts are A$ millions; shares are in millions (exact issued counts).

## Documents (`data/sources/TLS/`)
Telstra investor centre (https://www.telstra.com.au/aboutus/investors/financial-results and .../reports). `*_tables.xls(x)` are Telstra's "Financial tables" / "Results supporting material" workbooks. `*_results.pdf` are the half-year and full-year financial results (Appendix 4D/4E with OFR, the guidance versus reported results schedule and the financial statements). `.txt` files are `pdftotext -layout` extracts.

| File | URL |
|---|---|
| TLS_FY26_tables.xlsx | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf-i/financial-tables-fy26.xlsx |
| TLS_1H26_tables.xlsx | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf-i/financial-tables-1h26.xlsx |
| TLS_FY25_tables.xlsx | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf-i/financial-tables-FY25.xlsx |
| TLS_1H25_tables.xlsx | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf-i/financial-tables-1h25.xlsx |
| TLS_FY24_tables.xlsx | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf-i/financial-tables-fy24.xlsx |
| TLS_1H24_tables.xlsx | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf-i/financial-tables-1h24.xlsx |
| TLS_FY23_tables.xlsx | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf-h/FY23-financial-tables.xlsx |
| TLS_1H23_tables.xlsx | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf-h/Financial%20Tables%201H23%20v1.xlsx |
| TLS_FY22_tables.xlsx | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf-g/FY22-Financial-Tables.xlsx |
| TLS_1H22_tables.xlsx | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf-g/1H22%20Financial%20Tables%20-%20Final.xlsx |
| TLS_Restatement_0122.xlsx | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf-g/TLS-Restatement-0122-Financial-detail.xlsx |
| TLS_FY21_tables.xlsx | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf-g/FY21-results-supporting-material.xlsx |
| TLS_1H21_tables.xlsx | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf%20F/1H21-Results-Supporting-Material.xlsx |
| TLS_FY20_tables.xlsx | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf%20F/FY20-Results-Supporting-Material.xlsx |
| TLS_1H20_tables.xlsx | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf%20F/1H20-Results-Supporting-Material.xlsx |
| TLS_FY19_tables.xlsx | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf%20F/FY19-Results-Supporting-Material.xlsx |
| TLS_1H19_tables.xlsx | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf%20F/1H19-Results-Supporting-Material.xlsx |
| TLS_AASB15_9_restatements.xlsx | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf%20F/AASB%2015%20and%20AASB%209%20historical%20restatements.xlsx |
| TLS_FY18_tables.xlsx | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf%20F/FY18-Results-Supporting-Material.xlsx |
| TLS_1H18_tables.xlsx | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf%20F/1H18-Results-Supporting-Material.xlsx |
| TLS_FY17_tables.xlsx | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf%20F/FY17-Results-Supporting-Material.xlsx |
| TLS_1H17_tables.xlsx | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf%20F/1H17-Results-Supporting-Material.xlsx |
| TLS_FY16_tables.xlsx | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf%20F/FY16-Financial-Tables.xlsx |
| TLS_1H16_tables.xls | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf%20D/1H16-Results-Supporting-Material.xls |
| TLS_FY15_tables.xlsx | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf%20D/Full-Year-2015-financial-results-supporting-material.xlsx |
| TLS_1H15_tables.xls | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf%20D/Half-Year-2015-financial-results-supporting-material.xls |
| TLS_FY14_tables.xls | https://www.telstra.com.au/content/dam/tcom/about-us/investors/doc/2014-FYR-supporting-material-updated.xls |
| TLS_1H14_tables.xls | https://www.telstra.com.au/content/dam/tcom/about-us/investors/doc/2014hy-supporting-material.xls |
| TLS_FY13_tables.xls | https://www.telstra.com.au/content/dam/tcom/about-us/investors/doc/2013-full-year-results-supporting-material.xls |
| TLS_FY12_tables.xls | https://www.telstra.com.au/content/dam/tcom/about-us/investors/doc/2012-full-year-results-supporting-material.xls |
| TLS_FY26_results_AR.pdf | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf-i/telstra-financial-results-and-annual-report-for-the-year-ended-30-jun-2026.pdf |
| TLS_1H26_results.pdf | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf-i/telstra-financial-results-for-the-half-year-ended-31-dec-2025.pdf |
| TLS_FY25_results.pdf | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf-i/telstra-financial-results-for-the-full-year-ended-30-jun-2025.pdf |
| TLS_1H25_results.pdf | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf-i/telstra-financial-results-for-the-half-year-ended-31-dec-2024.pdf |
| TLS_FY24_results.pdf | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf-i/financial-results-for-the-full-year-ended-30-june-2024.pdf |
| TLS_1H24_results.pdf | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf-i/financial-results-for-the-half-year-ended-31-december-2023.pdf |
| TLS_FY23_results.pdf | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf-h/TLS23_17%20Results%20for%20FY23.pdf |
| TLS_1H23_results.pdf | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf-h/Financial%20results%20for%20the%20half%20year%20ended%2031%20Dec%202022.pdf |
| TLS_FY22_results.pdf | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf-g/TLS-Financial-results-for-the-full-year-ended-30-June-2022.pdf |
| TLS_1H22_results.pdf | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf-g/Telstra%201H%20FY22%20Results.pdf |
| TLS_FY21_results.pdf | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf-g/120821-Financial-results-for-the-full-year-ended-30-June-2021.pdf |
| TLS_1H21_results.pdf | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf%20F/110221-Financial-results-for-the-half-year-ended-31-December-2020.pdf |
| TLS_FY20_results.pdf | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf%20F/130820-Financial-results-for-the-full-year-ended-30-June-2020.pdf |
| TLS_1H20_results.pdf | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf%20F/130220-Financial-results-for-the-half-year-ended-31-December-2019.pdf |
| TLS_FY19_results.pdf | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf%20F/150819-Financial-results-for-the-full-year-ended-30-June-2019.pdf |
| TLS_1H19_results.pdf | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf%20F/140219-Financial-results-for-the-half-year-ended-31-December-2018.pdf |
| TLS_FY18_results.pdf | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf%20F/160818-Full-Year-Stat-Accounts-2018.pdf |
| TLS_1H18_results.pdf | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf%20F/150218-Financial-results-for-the-half-year-ended-31-December-2017.pdf |
| TLS_FY17_results.pdf | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf%20F/170817-Full-Year-Stat-Accounts-2017.pdf |
| TLS_1H17_results.pdf | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf%20F/160217-Financial-Results-1H17.pdf |
| TLS_1H16_results.pdf | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf%20D/Financial-results-for-the-half-year-ended-31-December-2015.pdf |
| TLS_FY15_results.pdf | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf%20D/telstra-financial-results-and-annual-report-year-ending-30-June-2015.pdf |
| TLS_1H15_results.pdf | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf%20D/financial-results-for-half-year-ended-31-December-2014.pdf |
| TLS_FY14_results.pdf | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf%20A/fin-results-annual-report-2014.pdf |
| TLS_1H14_results.pdf | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf%20A/half-year-2014.pdf |
| TLS_FY13_results.pdf | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf%20A/results-annual-report-2013.pdf |
| TLS_FY12_results.pdf | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf%20A/2012fy-results.pdf |
| TLS_AR_2016.pdf | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf%20F/FY16-Annual-Report.pdf |
| TLS_AR_2026.pdf | https://www.telstra.com.au/content/dam/tcom/about-us/investors/pdf-g/telstra-annual-report-2026.pdf |

The main inputs are:
- **P&L halves**: the "5 Year summary P&L" in TLS_FY18_tables (1H14–2H18 continuing, pre-AASB15), the AASB 15 restatement workbook (1H18/2H18 restated), "Historical smry P&L" in TLS_FY19/FY26_tables, and each period's "Fin Ongoing" sheet (current and PCP columns).
- **Cash flow / balance sheet**: each period's workbook. Dec-14 comes from the 1H15 Results PDF (note Table D net debt, balance sheet).
- **Underlying EBITDA**: the guidance versus reported results schedules in each results PDF, the Segment / product-profitability sheets (FY20+), and TLS_Restatement_0122.xlsx (FY20/FY21 halves).
- **Lease interest, undrawn facilities, shares, debt maturities, fixed/floating**: the financial-statement notes in the results PDFs and the FY26 Financial Report.

## Field definitions
- **revenue**: reported *Total income (excluding finance income)* = revenue + other income, continuing operations, as restated in the latest later report. Telstra's headline "underlying income" (FY20+) is **not** used, because it is unavailable before FY20.
  - Total income includes one-off nbn DA & connection income: 1H20 1,039; 2H20 965; 1H21 658; 2H21 392; 1H22 203; 2H22 175; 1H23 46; 2H23 26; nil from FY24.
  - Before FY20 the one-off PSAA/infrastructure receipts sit mostly in "other income": 1H15 294, 2H15 290, 1H16 513, 2H16 626, 1H17 897, 2H17 1,295, 1H18 1,582 (AASB15), 2H18 1,411, 1H19 1,212, 2H19 1,336.
- **ebitda_underlying**:
  - **FY19–FY26**: Telstra "Underlying EBITDA" = reported EBITDA excluding net one-off nbn DA receipts less nbn net C2C, restructuring costs and other guidance adjustments (M&A, impairments, spectrum, Pitt St sale-and-leaseback, etc.).
    - FY19: 1H 4,258+90+328−752 = 3,924; FY 7,984+1,382−1,613 = 7,753. This excludes Telstra's pro-forma "+450 lease" adjustment, which only made FY19 comparable with FY20.
    - FY20/FY21: Telstra's management figure deducted mobile-handset ROU depreciation inside EBITDA. It is added back so the series stays on the statutory AASB16 basis: 1H20 3,875+294 = 4,169; FY20 7,409+494 = 7,903; 1H21 3,324+113 = 3,437; FY21 6,689+194 = 6,883. Each reconciles to reported EBITDA plus the adjustments in the schedule.
    - FY22–FY26 are the Segment-sheet "Underlying" EBITDA: 1H22 3,495 / FY22 7,251; 1H23 3,895 / 7,950; 1H24 4,016 / 8,243; 1H25 4,248 / 8,621; 1H26 4,472 / 8,918. From FY26 Telstra's headline measure is Underlying EBITDAaL (8,341), which is not used.
  - **FY12–FY18**: Telstra did not publish "underlying EBITDA"; its "guidance basis" mixed in wholesale-price (FAD/MTA) assumptions, Autohome and the trading of acquired entities. The field is therefore reported continuing EBITDA plus only the significant items Telstra adjusted for in its audited guidance-vs-reported schedules:
    - FY12: +40 LMobile impairment/loss, +130 TelstraClear impairment → 10,404.
    - FY13 (restated): +127 TelstraClear loss on disposal → 10,295.
    - FY14: −561 CSL gain, +98 Octave FCTR write-off, +12 Sequel impairment → 10,684.
    - 1H15: +10 CSL indemnity, −27 Octave gain → 5,207. FY15: +15 CSL, −27 Octave → 10,521.
    - 1H16: no item → 5,273. FY16: +246 Ooyala impairment → 10,711, which equals Telstra's FY16 guidance basis shown in the FY17 report.
    - 1H17: +165 restructuring → 5,354. FY17: +439 restructuring, +77 Health impairment → 11,195, which matches Telstra's summary.
    - 1H18 (AASB15 restated): +273 Ooyala impairment, +6 Foxtel, +134 restructuring → 5,509. FY18: +30 asset impairment, +297 Ooyala, −242 Foxtel fair-value gain, +286 restructuring → 10,568. Both equal Telstra's FY19-basis restated guidance figures.
    - **These pre-FY19 values include net one-off nbn receipts** (rounded disclosures: ~$1.0bn 1H18, ~$1.8bn FY18; FY18 guidance had anticipated $1.4–1.9bn).
- **ebit_underlying**: derived as ebitda_underlying − d_and_a. Telstra reports no underlying EBIT, and its adjustments sit at the EBITDA level.
- **ebit_statutory**: reported EBIT (continuing, restated).
- **d_and_a**: reported depreciation and amortisation. From FY20 it includes ROU depreciation (FY26: ROU 577 + PP&E/intangibles 4,262 = 4,839).
- **net_finance_costs**: reported net finance costs. From FY20 they include interest on lease liabilities.
- **lease_interest**: "Interest expense on lease liabilities" from the finance-cost notes: 1H20 59, FY20 109, 1H21 43, FY21 83, 1H22 41, FY22 78, 1H23 42, FY23 99, 1H24 55, FY24 111, 1H25 54, FY25 130, 1H26 75, FY26 153. Pre-FY20 finance-lease interest (~$10–20m a year) is left blank.
- **npat_statutory**: profit attributable to equity holders of the Telstra Entity, including discontinued operations.
- **operating_cash_flow**: net cash provided by operating activities.
- **capex**: payments for PP&E + payments for intangible assets (cash, including spectrum).
- **dividends_paid**: dividends paid to equity holders of the Telstra Entity, excluding NCI.
- **net_debt_excl_leases**: Telstra-reported net debt (borrowings + net hedging derivatives − cash) less total lease liabilities from FY20.
- **lease_liabilities**: current + non-current AASB16 lease liabilities (FY20+).
- **cash**: cash and cash equivalents.
- **undrawn_facilities**: unused committed bank facilities at 30 June, H2/FY rows only: FY12 759, FY13 662, FY14 559 (cash standby facilities); FY15 1,995; FY16 1,700; FY17 3,000; FY18 3,000; FY19 3,200; FY20 3,830; FY21 2,500; FY22 3,786; FY23 2,695; FY24 2,476; FY25 3,645; FY26 3,215.
- **total_equity**: total equity including NCI.
- **shares_outstanding_m**: issued fully paid ordinary shares.
  - 12,443.074 (FY12–FY14).
  - 12,225.656 after the Oct-2014 $1bn off-market buy-back of 217.4m shares (Dec-14 to Jun-16).
  - 11,893.298 after the Nov-2016 off-market buy-back (Dec-16 to Jun-21).
  - 11,751.121 (Dec-21) and 11,554.427 (Jun-22 to Dec-24) after the FY22 on-market buy-back.
  - 11,385.029 (Jun-25), 11,254.937 (Dec-25) and 11,139.136 (Jun-26) during the FY25/FY26 on-market buy-backs.
  - Dec-17 to Dec-20 counts are taken as unchanged: the June counts are identical FY17–FY21 and Telstra issued no shares.

## Restatements used (latest restated figures preferred)
- **FY13**: restated in the FY14 report for Sensis as a discontinued operation and revised AASB119. Total income 25,980 → 24,776; EBITDA 10,629 → 10,168. FY12 is **not** restated and includes Sensis.
- **FY15**: restated in FY16 for Autohome (discontinued). Total income 26,607 → 26,112; EBITDA 10,745 → 10,533. 1H15 halves come from the FY18 workbook's 5-year summary (12,799 vs 13,014 originally reported), and 1H16 likewise (13,802 vs 14,194).
- **FY18**: restated for AASB15/AASB9 (FY19 report and restatement workbook). Total income 29,042 → 28,841; EBITDA 10,121 → 10,197; NPAT attributable 3,563 → 3,591; 1H18 1,703 → 1,713; equity Jun-18 15,014 → 14,556 and Dec-17 14,347 → 13,953.
- **Jun-21 / Jun-22 equity**: restated +139 (prepaid contract liability correction, FY23 note 1.7). The FY22 income statement was not restated.
- **FY22 product reporting framework** (Jan-2022 restatement workbook) changed only the product split, not group totals.

## NBN-related items
- **Net one-off nbn receipts** are excluded from ebitda_underlying from FY19: 1H19 752, 2H19 861, 1H20 788, 2H20 748, 1H21 520, 2H21 282, 1H22 125, 2H22 108, 1H23 26, 2H23 11, nil from FY24. Before FY19 they are included (see structural break FY2019 H1). This produces the large step-down in 1H19 (3,924 vs 5,509 in 1H18).
- **Recurring nbn infrastructure income** (ISA / "NBN recurring", e.g. FY26 1,129) and nbn commercial works remain in revenue and underlying EBITDA.
- Telstra estimated the cumulative recurring "nbn headwind" at ~$1.7bn of EBITDA by FY19, about 50% of the way through the expected impact (FY19 Results). This is economic erosion, not an accounting break.
- **Restructuring costs** excluded (T22 and later programmes): 1H17 165, FY17 439, 1H18 134, FY18 286, 1H19 328, FY19 801, 1H20 183, FY20 246, 1H21 60, FY21 211, 1H22 22, FY22 71, 1H23 44, FY23 91. From FY24 they are within total guidance adjustments (reported − underlying EBITDA: 1H24 −9, FY24 −715, 1H25 0, FY25 −14, 1H26 −23, FY26 −96).

## InfraCo / restructure
- Telstra InfraCo became a standalone internal business unit (FY20/21). The towers business (Amplitel) was 49% sold in 1H22 to a consortium for $2,883m of proceeds, valuing it at $5.9bn: it is still consolidated, NCI and equity rose, and net debt fell (Dec-21 net debt excl. leases 9,709).
- The legal restructure made Telstra Group Limited the new head entity on 31-Oct-2022 (scheme of arrangement; 1:1 share swap, 11,554,427,353 shares). None of these changes the consolidation scope, so none is flagged as a structural break; NCI dividends rise afterwards.

## Structural breaks (flag = 1)
- **FY2013 FY**: FY13 restated ex-Sensis; FY12 includes Sensis (~$1.5bn income); TelstraClear sold Oct-2012.
- **FY2015 H1**: CSL New World sold May-2014 (FY14 revenue $1,045m) and Sensis deconsolidated. FY15+ restated ex-Autohome whereas the FY14 row includes it.
- **FY2016 H1**: Pacnet acquisition (Apr-2015); global connectivity income 1H15 373 → 1H16 714.
- **FY2018 H1**: AASB15/AASB9 restatement of FY18 (FY17 not restated).
- **FY2019 H1**: ebitda_underlying definition switches to Telstra "Underlying EBITDA", which excludes net one-off nbn receipts.
- **FY2020 H1**: AASB16 adopted prospectively. Reported EBITDA rose ~ $0.9bn from operating-lease reclassification, lease liabilities are now on balance sheet, and lease interest is in finance costs.
- **FY2023 H1**: Digicel Pacific acquisition (Jul-2022; FY23 income $719m).

## Quality checks
- The CSV has the exact v2 header. FY2012–FY2014 are FY rows; FY2015–FY2026 are H1+H2 pairs; every row has a source.
- H1 + H2 = reported FY for revenue, ebitda_underlying and ebit_underlying by construction, since H2 = FY − H1 on the same restated basis. FY totals match the published FY figures above.
- ebitda_underlying − d_and_a = ebit_underlying exactly (derived); no mismatches.
- Cross-checks performed:
  - Telstra net debt minus lease liabilities reconciles with borrowings + leases + derivatives (e.g. Dec-25: 15,730 + 3,022 + 216 − 732 = 18,236 gross debt).
  - FY19/FY20/FY21 underlying reconciliations sum exactly to Telstra's schedules.
  - FY16 (10,711), FY17 (11,195) and FY18 (10,568) match Telstra's own guidance-basis figures.
- Seasonality is mild (telco). The 2H24 statutory EBIT dip (1,275) reflects ~$0.7bn restructuring/impairment guidance adjustments; underlying EBIT is 1,981.

## Gaps / ambiguities
- Undrawn facilities are not disclosed at half-years (H1 blank).
- Pre-FY20 lease data is blank; finance leases are in net debt.
- Pre-FY19 net one-off nbn receipts are not disclosed precisely per half, so no consistent ex-nbn series is possible before FY19.
- The FY16 full-year "Financial results" PDF was not on the site under the expected name. FY16 data come from the FY16 Financial Tables workbook, the FY16 Annual Report (TLS_AR_2016.pdf) and FY17 comparatives.

## v3 additions: KPIs, working capital, events, debt profile
Page references `p.N` are PDF page indices (form-feed count of the text extract). Workbook references give sheet and 1-based row.

### KPIs (`TLS_kpis.csv`)
- **Sources.** Half-year values come from the "Stat data" / "Physicals" sheets of each results Financial Tables workbook. The current-period column is used, so values are as first reported. The exception is 1H15: its workbook has no statistical sheet, so 1H15 comes from the Dec-14 column of the FY15 workbook. FY12–FY13 values are year-ended (FY12: year to Jun-12). The FY14 workbook has only half-year ARPU, so FY14 ARPUs come from the FY15 three-year KPI sheet (FY Jun-14 column).
- **mobile_postpaid_handheld_services_k.** Retail postpaid handheld SIOs at period end. Belong mobile is included from FY18. The 1H17 value as first reported (7,555k) was restated to 7,480k in the FY17 pack; the first-reported value is kept.
- **mobile_postpaid_handheld_arpu.** A$ per month.
  - FY12–FY18 use "Postpaid handheld (incl. MRO)".
  - From 1H19 the series is "Postpaid handheld" on the AASB 15 basis. This is a definition break: the FY19 pack restates Jun-18 to 56.22, against 57.67 on the old basis.
  - FY14 = 58.7, against 1H15 = 62.22 in the FY15 pack (MRO basis change within FY15).
- **fixed_retail_data_services_k / fixed_retail_data_arpu.** These are new ids. Telstra does not publish an nbn-only ARPU, so this is the closest consistent retail fixed broadband series. Definition breaks:
  - FY12: "Fixed broadband SIOs – retail" and "Fixed retail broadband (incl. h/ware)" ARPU.
  - FY13: ARPU redefined as "Fixed broadband". The FY13 pack shows FY12 at 49.93, not 53.64.
  - FY14–FY18: "Fixed data SIOs – retail" / "Fixed data" ARPU. From FY18 retail includes retail nbn only; wholesale nbn moved out.
  - FY19–FY20: "Retail bundles and standalone data" (includes nbn and Belong fixed). ARPU jumps from about 53 to about 76 in 1H19 because bundle revenue is now included.
  - FY21 onward: "C&SB bundles and standalone data". 1H21 restates Jun-20 to 3,709k, against 3,786k as first reported.
- **nbn_connections_k.** Total Telstra nbn connections, taken from narrative text in the results reports. It is available only for 2H15, 1H16, 1H17–2H21. FY20 (3.2m), 1H21 (3.4m) and FY21 (3.5m) are rounded to 0.1m in the source.
- **Gaps:**
  - `nbn_connections_k`: FY12–1H15 (pre-scale, not reported); 2H16 (FY16 results report not available, and the AR16 extract has no figure); FY22 onward (no longer reported; Telstra reports C&SB SIOs instead).
  - `nbn_arpu`: not disclosed in any period; use `fixed_retail_data_arpu`.

### Working capital (`TLS_wc.csv`)
- Current "Trade and other receivables" (from FY19, "… and contract assets"), current inventories and current "Trade and other payables" come from the workbook balance sheets.
- 1H15 comes from the 1H15 results PDF balance sheet, because the 1H15 workbook has no balance sheet.

### Events (`TLS_events.csv`)
- Included:
  - S&P downgrade from A to A- on 2018-05-28. Moody's has been A2 throughout; no Moody's action in the window.
  - Dividend cuts: 1H18 and 2H18, 15.5c → 11c (−29.0%); 1H19 and 2H19, 11c → 8c (−27.3%, including a 3c special).
  - Sensis (70%), CSL New World and Autohome divestments; Amplitel 49% sale ($2.8bn); Digicel Pacific acquisition.
  - Buy-backs: FY14 $1bn, FY16 $1.5bn, 1H25 $750m.
  - Ooyala impairments; Sensis goodwill impairment; restructurings (FY17, T22 FY19, FY24); CEO changes.
- Dates are ASX results dates, or completion/effective dates where the announcement date is not in the filings (stated in each description). Amplitel (2021-06-24) and Digicel (2021-10-25) dates are ASX announcement dates from market reports, cited against the filing that describes the deal.
- No equity raises, covenant waivers or dividend suspensions occurred.
- Not included: the Amplitel/InfraCo $1.35bn buy-back (FY22) appears only in the Amplitel description; the FY26 $1.25bn on-market buy-back is not separately listed.

### Debt profile (meta `debt_profile`)
- As at 30 June 2026 (FY26 Financial Report).
- The maturity ladder is undiscounted contractual principal, pre-hedge. Only buckets of <1y, 1–2y, 2–5y and >5y are disclosed, so the 2–5y and >5y entries are ranges.
- Fixed share after hedging is 62.9% (post-hedge fixed $9,753m / $15,512m).
- Committed bank facilities are $5,346m, of which $2,131m is used.
- `input_hedging` is not applicable.


## Cost structure (contract v4)
File: `TLS_costs.csv`. Each row is the FY2012–FY2026 full-year statutory financial report. FY2012–FY2015 and FY2017–FY2025 come from the `TLS_FY*_results.pdf` packs, FY2016 from `TLS_AR_2016.pdf` and FY2026 from `TLS_FY26_results_AR.pdf`. Continuing operations, current-year column as first reported, A$m.

Telstra classifies expenses by nature on the face of the income statement (labour, goods and services purchased, other expenses, D&A, plus net impairment losses on financial assets from FY2019). The expenses note (note 7 to FY2015, note 2.3 from FY2016) breaks these lines down. Every figure comes from the income statement and that note.

- **total_expenses** = labour + goods and services purchased + net impairment losses on financial assets (FY2019+) + other expenses + D&A, minus the exclusions below. Share of JV/associate results, finance costs and tax are not included.
- **Exclusions**, applied to both the total and the line concerned:
  - **Employee redundancy**, disclosed every year in the note. Removed from labour as restructuring: 162, 189, 251, 113, 166, 313, 163, 642, 157, 253, 80, 80, 324, 114 and 206 for FY2012–FY2026. FY2019 (T22) and FY2024 (enterprise reset) are the large years.
  - **Non-current-asset impairments in other expenses.** To FY2015 the note itemises them; inventory and trade-receivable impairments stay in as operating costs. For FY2016–FY2018 only the goodwill / other non-current-asset amounts named in the note text are removed (246 / 64 / 327); the receivables part of the impairment line stays in. From FY2019 the whole line "impairment losses (excluding net losses on financial assets)" is removed.
  - **Disposal losses:** FY2013 TelstraClear net loss on disposal (127) and FY2019 Ooyala sale loss (85).
- **materials** = total "goods and services purchased" as reported. This covers cost of goods sold (handsets, devices), network payments to other carriers / nbn and other purchased goods and services. Cost of goods sold and network payments count only because Telstra reports them inside goods and services purchased; nothing is added from other lines.
- **employee** = labour less employee redundancy. Labour includes salaries, on-costs, superannuation (defined contribution and benefit), share-based payments and, from FY2013, labour substitution (contractor) costs.
- **occupancy** = "rental expense on operating leases" to FY2019; this includes network site, duct and property leases. FY2020–FY2023 use "expenses relating to lease arrangements" (AASB 16 residual short-term, low-value and variable leases).
- **d_and_a** = income-statement D&A (depreciation of PP&E + amortisation of intangibles, plus right-of-use depreciation from FY2020). FY2026 shows it as two lines (ROU 577 + PP&E/intangibles 4,262).

Blanks: `occupancy` is blank for FY2024–FY2026. Note 2.3 stopped showing a lease-expense line, and the lease note does not give an expensed short-term/low-value amount, so nothing is entered.

Year-to-year moves (no share moves more than 10 pp):
- FY2012 → FY2013: employee 20.2% → 24.0%. From FY2013, Telstra reclassified labour substitution costs (906 in FY2012) from other expenses into labour. FY2012 is kept as first reported.
- FY2019 → FY2020 (AASB 16): occupancy 5.9% → 1.2% and D&A 18.8% → 24.3%.
- FY2021 → FY2022: occupancy falls from 214 to 21 as lease arrangements moved on balance sheet (note 2.3).
- FY2013 figures are as reported in the FY2013 report, including Sensis. TLS.csv uses the FY2014 ex-Sensis restatement for FY2013, so FY2013 totals here are larger than the main-file basis.

Latest year (FY2026): materials 41.3%, employee 19.0%, occupancy blank, D&A 25.5%. Other expenses (service contracts, G&A, promotion) make up the rest.

| FY | Source (PDF pages) |
|---|---|
| 2012 | TLS_FY12_results.pdf p.61 (Income Statement); p.92 (note 7 Expenses) |
| 2013 | TLS_FY13_results.pdf p.77 (Income Statement); p.108 (note 7 Expenses) |
| 2014 | TLS_FY14_results.pdf p.73 (Income Statement); p.105 (note 7 Expenses) |
| 2015 | TLS_FY15_results.pdf p.73 (Income Statement); p.101 (note 7 Expenses) |
| 2016 | TLS_AR_2016.pdf p.40 (Income Statement); p.47 (note 2.3 Expenses) |
| 2017 | TLS_FY17_results.pdf p.67 (Income Statement); p.81 (note 2.3 Expenses) |
| 2018 | TLS_FY18_results.pdf p.57 (Income Statement); p.71 (note 2.3 Expenses) |
| 2019 | TLS_FY19_results.pdf p.71 (Income Statement); p.98 (note 2.3 Expenses) |
| 2020 | TLS_FY20_results.pdf p.81 (Income Statement); p.108 (note 2.3 Expenses) |
| 2021 | TLS_FY21_results.pdf p.74 (Income Statement); p.96 (note 2.3 Expenses) |
| 2022 | TLS_FY22_results.pdf p.87 (Income Statement); p.110 (note 2.3 Expenses) |
| 2023 | TLS_FY23_results.pdf p.86 (Income Statement); p.111 (note 2.3 Expenses) |
| 2024 | TLS_FY24_results.pdf p.80 (Income Statement); p.106 (note 2.3 Expenses) |
| 2025 | TLS_FY25_results.pdf p.88 (Income Statement); p.111 (note 2.3 Expenses) |
| 2026 | TLS_FY26_results_AR.pdf p.86 (Income Statement); p.110 (note 2.3 Expenses) |

### Contracted services (v4.1)

- `contracted` = "Service contracts and other agreements" in the other-expenses block of the same expenses note already cited (note 7 to FY2015, note 2.3 from FY2016); no new pages. It is Telstra's outsourced-services line (includes labour substitution: contractors and agency staff). No significant items sit in it.
- Commissions (dealer, usage) and service fees are inside goods and services purchased, i.e. already in `materials`, so nothing else is added.
- FY2012 2,135 includes 906 of labour substitution; the FY2013 report restated the FY2012 comparative to 1,229, so the drop to 1,382 in FY2013 is a reclassification.
- Values (A$m): FY12 2,135; FY13 1,382; FY14 1,468; FY15 1,556; FY16 1,549; FY17 1,802; FY18 1,661; FY19 1,590; FY20 1,473; FY21 1,144; FY22 1,167; FY23 1,056; FY24 1,047; FY25 999; FY26 1,086 (5.7% of total expenses).
