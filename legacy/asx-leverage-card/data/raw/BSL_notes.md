# BSL (BlueScope Steel) – fundamentals notes

All figures A$ millions (BlueScope reports in A$; no currency conversion). Fiscal year ends 30 June. Coverage: FY rows FY2012–FY2014; H1 (to 31 Dec) and H2 (to 30 Jun) rows FY2015–FY2026 (24 halves). Everything comes from company filings: history files, half-year reports (Appendix 4D), annual reports and financial reports.

## Half-year method
- Revenue, underlying EBITDA/EBIT, reported EBIT, NPAT attributable, cash flows, balance sheet and shares for each half come from the company's Financial and Despatch History files, which have 1H/2H columns:
  - `hist_1h2020` for 1H FY2015–1H FY2020 (latest file carrying those halves; restated for Taharoa and Buildings ASEAN discontinued)
  - `hist_fy2026` for FY2021–FY2026
- **H2 flows = FY − H1** in every year, using the same FY values as the v1 annual file, so halves sum exactly to the FY totals. BlueScope also reports 2H directly; the derived H2 differs only by rounding (≤1 A$m). Examples: 2H FY2023 revenue 8,850 derived vs 8,851 reported; 2H FY2025 EBITDA 793 vs 794 and reported EBIT −16 vs −17; 2H FY2020 NPAT −89.3 vs −89.2.
- H1 D&A, finance costs, interest income and lease interest come from the restated comparatives in the *following* year's half-year report (1H FY2026 uses its own report). This matches the annual method (restated comparatives from the following year's AR).
  - Material restatements: 1H FY2017 finance costs 49.2 restated (Taharoa discontinued) vs 52.1 originally; 1H FY2018 D&A 186.0 vs 186.7 and finance costs 40.9 vs 41.0; 1H FY2015 finance costs 40.2 vs 40.4.
- H1 `undrawn_facilities` is the "committed (available) undrawn capacity under bank debt facilities" from the liquidity paragraph of each half-year earnings report. This is the same measure as the annual figure: e.g. 1H FY2026 report gives liquidity at 30 June 2025 of $2,834M = 1,976.4 + cash 857.6. 1H FY2026 is only given to the nearest $M (2,158).
- H1 FY2015–H1 FY2019: `net_debt_excl_leases` and `lease_liabilities` are **blank**.
  - Pre-AASB 16 finance leases sat inside "Borrowings", and the half-year reports do not disclose the finance lease balance at 31 December, so borrowings cannot be split without guessing.
  - Finance leases were 120–224 A$m at the surrounding June dates, which is material against net debt, so the company figure (which includes finance leases) was not substituted.
  - Company-reported net debt including finance leases, for reference:

    | Date | Borrowings | Cash | Company net debt |
    |---|---|---|---|
    | 31 Dec 2014 | 798.4 | 390.3 | 408.1 |
    | 31 Dec 2015 | 1,861.4 | 488.0 | 1,373.4 |
    | 31 Dec 2016 | 1,093.2 | 561.9 | 531.3 |
    | 31 Dec 2017 | 1,078.0 | 815.9 | 262.1 |
    | 31 Dec 2018 | 929.5 | 1,057.0 | −127.5 (net cash) |

  - From 1H FY2020 (AASB 16), all lease liabilities are shown separately on the balance sheet, so the H1 values are complete.
- Half-year source documents are listed below.

## Documents (saved in `data/sources/BSL/`)
Base URL: `https://www.bluescope.com/content/dam/bluescope/corporate/bluescope-com/investor/documents/`
- `hist_fy2026.pdf`: `fy2026-full-year/FY2026_BlueScope_Full_Year_Financial_and_Despatch_History_PDF.pdf` (FY2016–FY2026). p.1 headlines, p.2 segment reported, p.3 segment underlying, p.8 P&L, p.9 cash flow, p.10 balance sheet.
- `hist_fy2025.pdf`: `fy2025-full-year/2025_BlueScope_FY2025_Full_Year_Financial_and_Despatch_History_PDF.pdf` (FY2015–FY2025). Used for the FY2015 column. It agrees with the FY2026 file for FY2016+.
- `hist_1h2020.pdf`: `2020_BlueScope_1H_Results_Financial_&_Despatch_History.pdf` (FY2010–1H FY2020, same page layout, with 1H/2H columns from FY2015). Used for FY2012–FY2014 and all halves 1H FY2015–1H FY2020. It agrees with the later files for FY2015–FY2019.
- `hist_fy2017.pdf`: `2017_BlueScope_FY_Report_Financial_&_Despatch_History.pdf`. Downloaded for reference only; no values taken from it. Its pre-restatement halves differ slightly from `hist_1h2020`, e.g. 1H FY2016 underlying EBIT 244 vs 245.
- Half-year reports `hy_fyYYYY.pdf` (Appendix 4D + half-year earnings report + financial report for the half to 31 Dec of FY YYYY):
  - `{YYYY}_BlueScope_1H_Results_Appendix_4D_&_Half_Year_Report.pdf` for 2015–2017 and 2019–2023
  - `2024_BlueScope_1H_FY2024_Results_Appendix_4D_and_Half_Year_Report.pdf`
  - `1h-fy2025/2025_BlueScope_1H_FY2025_Results_Appendix_4D_and_Half_Year_Report.pdf`
  - `1h-fy2026/2026_BlueScope_1H_FY2026_Results_Appendix_4D_and_Half_Year_Report.pdf`
  - 1H FY2018: the bluescope.com file under the 2018 1H name actually contains the FY2017 Appendix 4E, so the half-year report was taken from the ASX platform: `https://announcements.asx.com.au/asxpdf/20180226/pdf/43rx3tgqjb8fy8.pdf` (26 Feb 2018). The PDF has a partly damaged xref, but the pages used (liquidity p.6, income statement p.25, segment note p.36) extracted cleanly.
- Annual reports `ar_fyYYYY.pdf`:
  - `{YYYY}_BlueScope_FY_Report_Annual_Report.pdf` for 2014–2022
  - `2012_BlueScope_FY_Report_Annual_Report_Web.pdf`
  - `2013_BlueScope_FY_Report_Annual_Report_Web.pdf`
  - `2023_bluescope_fy_report_annual_report.pdf`
  - `2024_Bluescope_full_year_annual_report.pdf`
  - `fy2025-full-year/2025_Bluescope_FY2025_Full_Year_Annual_Report.pdf`
  - `fy2026-full-year/FY2026_BlueScope_Annual_Report.pdf`
- Full financial reports `fr_fyYYYY.pdf`: `{YYYY}_BlueScope_FY_Report_Financial_Report.pdf` for 2012, 2014 and 2015. The FY2012–FY2015 annual reports leave out the borrowings and facilities notes, so these are needed. The 2013 file returned 404; FY2013 values come from comparatives in the FY2014 report.
- Page numbers in the `source` column are PDF page indices, not the printed page numbers.

## Field definitions
- **revenue**: sales revenue of *continuing businesses* from the history file's segment "Reported Sales Revenue" table (p.2).
  - BlueScope restates this for all businesses later classified as discontinued, so its scope matches underlying EBITDA/EBIT.
  - Not used: headline "Total Revenue". It includes other revenue and discontinued businesses and is not restated (e.g. FY2026 $16,691M vs $16,606M used here; FY2016 $9,203M vs $8,988M).
- **ebitda_underlying / ebit_underlying**: the company's "Underlying EBITDA/EBIT" for continuing businesses (history p.3; the FY2026 AR extended history agrees).
  - Underlying EBIT is before finance costs and tax.
  - From FY2020, interest on lease liabilities sits in finance costs, so EBIT is before lease interest. No add-back needed.
- **ebit_statutory**: the company's "Reported EBIT" group total (history p.2). It includes discontinued businesses and the items removed from underlying (impairments, North Star remeasurement gain, restructuring). Consistent with NPAT attributable.
- **d_and_a**: statutory "Depreciation and amortisation expense" (continuing operations), taken from the latest restated comparative in the following year's AR.
  - Restated vs original: FY2014 326.3 vs 327.6, FY2016 385.4 vs 388.1, FY2017 378.9 vs 380.4.
- **net_finance_costs**: statutory finance costs minus interest income. This matches BlueScope's own "net finance costs" (FY2026: 89.8 − 28.5 = 61.3, an increase of 24.1 as stated in the earnings report).
  - Finance costs use the latest restated comparative: FY2016 103.6 (FY2017 AR; restated for the Taharoa reclassification, history P&L shows 109.1), FY2014 67.8 (FY2015 FR; originally 68.2), FY2013 82.9.
  - Statutory finance costs include one-offs. Underlying finance costs per the earnings reports:

    | Year | Statutory | Underlying | Driver |
    |---|---|---|---|
    | FY2016 | 109.1 | 95.1 | |
    | FY2017 | 95.0 | 86.9 | |
    | FY2018 | 112.5 | 80.7 | early redemption of US$110M 144A notes plus write-off of borrowing costs |
    | FY2019 | 56.9 | 55.0 | |
    | FY2020 | 77.0 | 75.4 | |
    | FY2021 | 71.9 | 70.7 | |
    | FY2022 | 72.4 | 71.3 | |

    Statutory and underlying are essentially the same from FY2023.
- **lease_interest**: "Interest on lease liabilities (included in finance costs)", FY2020+.
  - Left blank pre-FY2020 under the contract, although finance-lease interest under AASB 117 was inside finance costs (FY2019: 12.3).
- **operating_cash_flow**: net cash from operating activities (history p.9).
- **capex**: payments for PP&E plus payments for intangibles (history p.9). Excludes acquisitions.
- **dividends_paid**: "Dividends paid to company's shareholders" (history p.9). FY2012–FY2014 are 0: no dividends were paid (DPS nil). Excludes dividends to minority interests.
- **net_debt_excl_leases**: current + non-current borrowings − finance lease liabilities included in borrowings (pre-FY2019) − cash and cash equivalents. Balance sheet from history p.10; finance leases from the borrowings notes.
  - BlueScope's reported net debt *includes* leases (FY2026 600.0, FY2025 28.4, FY2024 −364). Reconciliation: our figure + lease_liabilities = company net debt (FY2026 14.3 + 585.7 = 600.0; FY2019 −812.7 + 120.0 = −692.7 ≈ −693).
  - Pre-FY2016 company net debt also included finance leases. Check: FY2012 company net debt $384M = 249.5 + 134.4.
- **lease_liabilities**:
  - FY2012–FY2018: AASB 117 finance lease liabilities that sat inside "Borrowings". FY2012 134.4, FY2013 165.1, FY2014 198.5, FY2015 184.1, FY2016 223.7, FY2017 144.8, FY2018 128.0.
  - FY2019: finance leases shown as a separate line, 120.0.
  - FY2020+: AASB 16 lease liabilities (current + non-current).
- **cash**: balance-sheet cash and cash equivalents. This differs slightly from cash-flow closing cash, which is net of overdrafts.
- **undrawn_facilities**: unused *bank loan facilities* (excluding bank overdraft lines) from the lines-of-credit / financing-arrangements note.
  - The FY2013, FY2014 and FY2026 earnings reports call this "committed (available) undrawn capacity under bank debt facilities".
  - The FY2014 earnings report quotes 1,004.9 vs 1,004.7 in the FY2014 financial report note; the note value is used.
- **total_equity**: total equity including non-controlling interests (NS BlueScope Coated Products JV minority etc.).
- **shares_outstanding_m**: ordinary shares on issue at period end (history p.1).
  - FY2012 (3,349.2m) is before the 1-for-6 consolidation of 19 December 2012 (FY2013 AR).
- **npat_statutory**: net profit attributable to members of BlueScope Steel Limited.

## Structural breaks (structural_break = 1)
- **H1 FY2016**: North Star BlueScope Steel went from 50% equity-accounted to 100% owned on 31 Oct 2015 (cash outflow $987.7M).
  - FY2012–H2 FY2015 revenue excludes North Star, while underlying EBITDA/EBIT include the 50% share of its profit. FY2012–FY2014 NS underlying EBITDA was 62/67/105.
  - H1 FY2016 consolidates 2 months of North Star (revenue 187 vs 660 in H2 FY2016; FY2016 847 = 8 months). H2 FY2016 is the first full consolidated half; FY2017 the first full year. H2 FY2016 is also not comparable with H2 FY2015, but only the first affected period is flagged.
  - H1 FY2016 reported EBIT includes the gain on remeasuring the previously held 50% (other income $743.6M in 1H FY2016, partly offset by $533.8M impairments). This is excluded from underlying.
- **H1 FY2020**: AASB 16 adopted 1 July 2019 on a modified retrospective basis; comparatives not restated. Lease liabilities 515.6 at 31 Dec 2019 vs 120.0 finance leases at 30 Jun 2019.

Not flagged (documented only):
- **FY2012**: closure of export steelmaking capacity (Oct 2011), restructuring and large impairments in reported results. Underlying EBITDA was only $101M.
- **FY2013**: 1:6 share consolidation (shares field only). Sale of 50% of Coated & Building Products Asia to Nippon Steel; still consolidated, with a non-controlling interest.
- **FY2014**: acquisition of Orrcon/Fielders ($153.6M).
- **FY2022**:
  - MetalX scrap business acquired (1H).
  - Coil Coatings (Cornerstone Building Brands) acquired 28 June 2022 for ~$717M. FY2023 is the first full year: BCPNA revenue $2,980M → $3,641M, about 4% of group revenue.
- **FY2026**: sale of the 50% Tata BlueScope Steel JV interest ($166.8M; equity accounted, so no revenue effect).

## Quality checks
- ebitda_underlying − d_and_a vs ebit_underlying differs by more than 2:

  | Period | Gap (A$m) |
  |---|---|
  | FY2012 | −3.3 |
  | FY2014 | −5.3 |
  | H1 FY2015 | −2.3 |
  | H2 FY2015 | −3.7 |
  | H1 FY2016 | −6.9 |
  | H2 FY2016 | +2.5 |
  | H2 FY2024 | −6.6 |

  - Within ±1 in all other periods.
  - Likely cause [INFERENCE]: statutory D&A was restated only once (in the following year's report), while the history file's underlying figures were restated for every later discontinued business, plus small underlying adjustments.
  - d_and_a was not replaced with EBITDA − EBIT so that it stays a reported figure.
- H1 + H2 equals the FY total exactly for every flow field (by construction), and the derived H2 values agree with the company's directly reported 2H columns within ±1 A$m rounding.
- Seasonality looks plausible. Notable halves:
  - 2H FY2020: COVID-affected half; reported EBIT 16 vs underlying 262 (large underlying adjustments).
  - 2H FY2025: reported EBIT −16 after the $438.9M impairment of BlueScope Coated Products (North America) goodwill and intangibles (FY2025 AR); underlying 429.
  - 1H FY2022: steel spread peak (underlying EBIT 2,204).
- Net finance costs: 1H FY2024 is negative (−0.6, interest income 33.1 > finance costs 32.5). The 1H FY2025 (+13.6M) and 1H FY2026 (+11.7M) year-on-year changes stated in the half-year reports reconcile to within 0.1.
- H1 net debt incl. leases reconciles to the company's figures, e.g. 31 Dec 2019: 804.7 + 515.6 − 1,273.4 = 46.9, i.e. up 739.6 from −692.7 at 30 Jun 2019 as stated in the 1H FY2020 report.
- Net debt reconciles to the company's net debt (including leases) in every year checked: FY2012, FY2016–FY2026.
- FY2026 net finance costs reconcile to the company's stated +$24.1M year-on-year change.
- Borrowings totals in the history balance sheet equal the sum of the AR borrowings notes, including finance leases (checked FY2012, FY2014, FY2018).

## Latest balance date debt detail (FY2026 AR)
- Borrowings $1,181.3M (current 79.9, non-current 1,101.4).
  - Facilities: Australian bilateral revolvers ($1,533M limit, $484M drawn), $200M term loan to Sep 2031, Asian Syndicated Loan $300M term (Oct 2032), plus a US$71.5M inventory repurchase facility and others.
- Contractual principal: <1 yr 82.7, 1–2 yrs 123.7, 2–3 yrs 359.3, 3–4 yrs 124.9, >5 yrs 500.0. Total 1,190.6 (note 16.5).
- Floating-rate liabilities $1,185.6M (note 31.2). No interest-rate swaps disclosed, so floating share ≈ 100%.
- Unused bank loan facilities 1,667.8, plus overdraft 80.7 (total unused 1,748.5).
- Liquidity $2,834.8M.
- Subsequent event: a second Asian Syndicated Loan facility of $500M (July 2026).

## Optional files: lease cash flows (`BSL_leases.csv`) and input costs (`BSL_inputs.csv`)

### Lease cash flows (H1 FY2020 – H2 FY2026)
- First AASB 16 period is H1 FY2020 (adopted 1 July 2019). FY2019 and earlier repayments (e.g. FY2019 $11.6M) were AASB 117 finance leases and are not included.
- `lease_principal_paid` is the financing cash flow line. It is labelled "Repayment of lease liabilities" in FY2020–FY2022 and "Repayment of principal component of lease liabilities" from 1H FY2023.
  - H1 values come from the following year's half-year report comparative (1H FY2026 uses its own report). They are identical to the original half-year figures.
  - FY values come from the following year's AR comparative (FY2026 uses its own AR). They equal "Cash flows" in the lease-liability reconciliation note (e.g. FY2026 AR note 17.2: 124.3).
  - H2 = FY − H1.
  - No discontinued operations had leases in this window, so the scope is the whole group, the same as the cash flow statement.

  | | FY2020 | FY2021 | FY2022 | FY2023 | FY2024 | FY2025 | FY2026 |
  |---|---|---|---|---|---|---|---|
  | H1 | 54.0 | 51.6 | 51.7 | 55.3 | 57.4 | 54.9 | 56.5 |
  | H2 | 50.7 | 49.9 | 53.0 | 56.6 | 58.9 | 56.0 | 67.8 |
  | FY | 104.7 | 101.5 | 104.7 | 111.9 | 116.3 | 110.9 | 124.3 |

- `lease_interest_paid` is **blank** in every period.
  - BlueScope does not disclose lease interest paid separately. It sits inside the operating line "Finance costs paid" (e.g. FY2026 $83.9M).
  - The lease-liability reconciliation shows only a single "Cash flows" line, equal to the principal repayment.
  - The 1H FY2020 transition note's "Increase in interest paid (9.4)" (FY2020 AR: 19.0) is the incremental AASB 16 effect versus AASB 117. It is not total lease interest paid, so it was not used.
  - The model should fall back to the P&L `lease_interest` in the main file (FY2026: 40.1).

### Input costs: raw materials and consumables used (FY2012 – H2 FY2026)
- **Line used:** statutory consolidated statement of comprehensive income line "Raw materials and consumables used" (continuing operations), shown as a positive A$m amount.
  - From FY2024 the AR prints expenses as positive numbers and drops the brackets. The values are unchanged.
  - BlueScope has no underlying version of this line.
  - The company does not break the line down. Its risk and earnings disclosures name iron ore, coking/thermal coal, scrap, pig iron, zinc, aluminium and alloys as the key raw materials.
  - Inventory NRV write-downs and write-backs are booked in this line (per the inventory notes).
- **Separate line not netted: "Changes in inventories of finished goods and work in progress".** The materials-plus-conversion cost of goods sold equals raw materials used minus this line (with the sign convention below). The values below are for users who want that measure.
  - Sign convention: + = inventory build, which reduces expense. FY2024+ ARs print the opposite sign.
  - The same restated sources as the input-cost rows are used, with H2 = FY − H1. They agree with the history file's 2H columns.

  | Period | Chg in FG/WIP inventories | Period | Chg in FG/WIP inventories |
  |---|---|---|---|
  | FY2012 | −411.4 | H1/H2 FY2021 | 59.0 / 149.2 |
  | FY2013 | −14.0 | H1/H2 FY2022 | 477.4 / 115.3 |
  | FY2014 (restated) | 29.6 | H1/H2 FY2023 | −194.5 / −82.8 |
  | H1/H2 FY2015 | −30.0 / −56.9 | H1/H2 FY2024 | −30.3 / 109.0 |
  | H1/H2 FY2016 | −71.0 / −124.7 | H1/H2 FY2025 | −94.0 / −113.4 |
  | H1/H2 FY2017 | 197.9 / −17.6 | H1/H2 FY2026 | 214.8 / −34.6 |
  | H1/H2 FY2018 | 65.5 / 48.4 | | |
  | H1/H2 FY2019 | 81.2 / −80.5 | | |
  | H1/H2 FY2020 | 28.1 / −152.6 | | |

- **Restated comparatives used:** following-year half-year report for H1 and following-year AR/FR for FY, as for D&A in the main file.
  - FY2014: 4,523.7, restated for Building Solutions Australia (BSA) discontinued; originally 4,582.6.
  - 1H FY2015: 2,396.3, restated for BSA; originally 2,407.9.
  - 1H FY2017: 2,923.0, restated for Taharoa; originally 2,929.8.
  - 1H FY2018: 3,234.0, restated for Buildings ASEAN; originally 3,251.8.
  - FY2012 and FY2013 comparatives in the FY2013 AR and FY2014 FR are unchanged from the original figures.
- **Matched-basis exceptions for H2 = FY − H1:**
  - **FY2016:** the H1 comparative in the 1H FY2017 report was never restated for Taharoa, because Taharoa was sold on 1 May 2017, after that report. The FY2016 figure as originally reported (4,817.7, including Taharoa) is therefore used, not the FY2017 AR restatement (4,806.8). Both halves include Taharoa; its FY2016 raw materials were 10.9.
  - **FY2017:** Buildings ASEAN was closed on 12 March 2018, after the 1H FY2018 report, so its restated 1H FY2017 comparative excludes Taharoa only. The FY2017 figure as reported in the FY2017 AR (6,151.1, excluding Taharoa) is therefore used, not the FY2018 AR restatement (6,096.5). Both halves include Buildings ASEAN; its FY2017 raw materials were 54.6.
- **Scope versus main-file revenue.** Main revenue comes from the history file and is restated for every later discontinued business. The statutory statements were restated only once, so before FY2018 the input line still includes some businesses that revenue excludes.

  | Periods | Included in input_cost but not in main revenue | Raw materials of those businesses (where disclosed) |
  |---|---|---|
  | FY2012–FY2013 | BSA, Taharoa iron sands, Buildings ASEAN | BSA FY2014 58.9 (not disclosed for FY2012–13) |
  | FY2014, H1/H2 FY2015 | Taharoa, Buildings ASEAN | not disclosed; Taharoa FY2016 10.9 for scale |
  | H1/H2 FY2016 | Taharoa, Buildings ASEAN | Taharoa 10.9 (FY); Buildings ASEAN not disclosed |
  | H1/H2 FY2017 | Buildings ASEAN | 54.6 (FY) |
  | H1 FY2018 onward | none | – |

  - Sales revenue in the same statutory basis vs main revenue shows the size of the gap:
    - FY2012: 8,453.6 vs 8,262 (FY2013 AR p.72)
    - FY2013: 7,274.2 vs 7,111 (FY2014 FR p.36)
    - FY2014: 7,897.8 vs 7,677 (FY2015 FR p.14)
    - FY2015: 8,520.7 vs 8,381 (FY2016 AR p.59)
    - FY2016: 9,182.7 vs 8,988 (FY2016 AR p.59)
    - FY2017: 10,626.7 vs 10,544 (FY2017 AR p.63)
    - FY2018: 11,497.8 vs 11,507 (FY2018 AR p.66)
    - FY2019: 12,532.8 vs 12,535 (FY2019 AR p.12)
  - Where disclosed, these businesses' raw materials are about 1% of the line: Taharoa 10.9 of 4,817.7 in FY2016 (0.2%), Buildings ASEAN 54.6 of 6,151.1 in FY2017 (0.9%), BSA 58.9 of 4,582.6 in FY2014 (1.3%). Before FY2018, `revenue − ebit_underlying − input_cost` is therefore understated by roughly that amount. No adjustment was made.
  - North Star is excluded from both revenue and input cost for FY2012–FY2015 (equity accounted). It is consolidated from 31 Oct 2015.
- **Statutory vs underlying:** this line is statutory. Underlying EBIT excludes items such as impairments and restructuring, which mostly sit in other lines. If an inventory NRV write-down was treated as an underlying adjustment, it is still inside `input_cost`; this was not checked period by period.
- Input cost as a share of main revenue runs 53–63%: lowest in H1/H2 FY2016 (54%/53%), highest in H1 FY2026 (63%). Examples: FY2012 61%, H1 FY2022 59%, H2 FY2026 60%. Seasonality is plausible.

## v3 additions: KPIs, working capital, events, debt profile, input hedging

**Files**: `BSL_kpis.csv`, `BSL_wc.csv`, `BSL_events.csv`; meta keys `debt_profile`, `input_hedging`.

- **Despatch KPIs** (kt): from the company's Financial & Despatch History, "Segment Production & Despatches" sheet. FY2012–H1 FY2020 come from the FY2003–H1 FY2020 history (sources/BSL/hist_1h2020.txt). FY2021 onward come from the FY2026 history (hist_fy2026.txt). 2H values are the company-reported 2H columns. The one exception is H2 FY2020: that file has no FY2020 half split, so it is FY2020 (FY2026 history) − 1H FY2020 (1H2020 history), derived. FY2019 totals agree between the two vintages.
  - `despatch_total_kt` = Group total external despatches.
  - `despatch_asp_kt` = "ASP Total Steel Despatches". This is external plus internal (it includes slab/HRC sent to other BlueScope segments). The ASP series is restated between vintages, e.g. FY2012 is 3,877 in the FY2017 history and 3,882 in the 1H2020 history; the latest vintage is used.
  - `despatch_north_star_kt` = North Star total steel despatches at **100%**. For FY2012–H1 FY2016 North Star was a 50% equity-accounted JV, so this volume is not in consolidated revenue until 31 Oct 2015.
- **Segment revenue** (`rev_*`, A$m, segment reported sales revenue incl. inter-segment):
  - ASP and North Star run FY2012–FY2026. North Star starts at H1 FY2016 (2 months consolidated).
  - BCPNA, Coated Products Asia and NZ & Pacific run only FY2021+ (current segment structure). Earlier segment definitions (Building Products Asia & North America, Buildings North America) are not comparable and are omitted.
- **Price/spread gap**: BlueScope does not publish a realised price or a North Star spread series in A$ or US$/t. The annual reports quote only benchmark spreads (market data, out of scope). `north_star_spread` and `asp_avg_selling_price` are therefore blank.
- **Working capital**: current Receivables / Inventories / Payables from the history files' Statement of Financial Position (FY2012–1H FY2020 from the 1H2020 history, later from the FY2026 history). Contract assets are excluded from receivables. All 27 periods are filled.
- **Events**:
  - Covered: dividend suspension (22 Aug 2011) and reinstatement (23 Feb 2015); $600M entitlement offer (22 Nov 2011; the capital-raising presentation was downloaded to sources/BSL/capital_raising_2011.pdf); Nippon Steel JV sale (13 Aug 2012); North Star (26 Oct 2015) and Coil Coatings (11 Apr 2022) acquisitions; impairments ≥ ~A$150M (FY2011, FY2012, 1H FY2016, FY2020, 2H FY2025); rating actions found.
  - Gaps:
    - 2011–2012 rating downgrades (Moody's Baa3→Ba1→…, S&P to BB) are not dated.
    - S&P BB→BB+ upgrade date not found.
    - Moody's Baa3→Baa2 upgrade (between Mar 2022 and Apr 2024) not dated.
    - The Moody's Apr 2016 upgrade is dated by the FIIG report (12 Apr 2016), not the Moody's action date.
  - Buy-backs (several programs FY2016–FY2026) and small impairments (<A$100M) are not listed. No DPS cuts after 2015 (specials ignored).
- **Debt profile** (30 Jun 2026):
  - Ladder = contractual principal (note 16.5). The >5-year $500M bucket is split by facility terms: $200M term facility Sep 2031 → FY2032; $300M Asian syndicated term Oct 2032 → FY2033.
  - All borrowings are floating (fixed share 0).
  - Currency split not disclosed (null).
  - Rating shown is Moody's Baa2 stable (affirmed 25 Nov 2026). S&P is BBB-, positive outlook (May 2025).
- **Input hedging**: no programmatic hedging of iron ore/coal/scrap; only small commodity and electricity derivatives. Hedged-percentage fields are null.

## Cost structure (contract v4)

File: `BSL_costs.csv`, one FY row per fiscal year FY2012–FY2026 (FY ends 30 June). A$m, statutory **continuing operations**, current-year column of each year's annual report (`sources/BSL/ar_fyYYYY.pdf`). No later restatements are used. Page numbers are PDF page indices.

**Statement/note used each year**
- FY2012–FY2023: the statement of comprehensive income, which presents expenses by nature on its face.
- FY2024–FY2026: note 3.1 "Expenses". From FY2024 the face of the statement shows only one "Expenses" line, which ties to the note total. Impairment is presented separately on the face and is outside that total.

| FY | Source | Total | Mat. | Emp. | Occ. | D&A | Mat/Emp/Occ/D&A % |
|---|---|---|---|---|---|---|---|
| 2012 | FY2012 AR p.120 statement of comprehensive income | 8,771.1 | 5,443.7 | 1,397.1 | – | 323.3 | 62.1/15.9/–/3.7 |
| 2013 | FY2013 AR p.61 statement of comprehensive income | 7,485.9 | 4,262.4 | 1,352.3 | – | 315.6 | 56.9/18.1/–/4.2 |
| 2014 | FY2014 AR p.61 statement of comprehensive income | 8,129.5 | 4,553.1 | 1,579.9 | – | 327.6 | 56.0/19.4/–/4.0 |
| 2015 | FY2015 AR p.50 statement of comprehensive income | 8,369.1 | 4,837.4 | 1,581.0 | – | 343.0 | 57.8/18.9/–/4.1 |
| 2016 | FY2016 AR p.49 statement of comprehensive income | 8,767.0 | 5,013.4 | 1,684.9 | – | 388.1 | 57.2/19.2/–/4.4 |
| 2017 | FY2017 AR p.53 statement of comprehensive income | 9,610.0 | 5,970.8 | 1,648.4 | – | 380.4 | 62.1/17.2/–/4.0 |
| 2018 | FY2018 AR p.56 statement of comprehensive income | 10,318.0 | 6,687.7 | 1,679.7 | – | 375.3 | 64.8/16.3/–/3.6 |
| 2019 | FY2019 AR p.56 statement of comprehensive income | 11,295.2 | 7,518.8 | 1,705.3 | – | 413.1 | 66.6/15.1/–/3.7 |
| 2020 | FY2020 AR p.61 statement of comprehensive income | 10,864.3 | 6,934.6 | 1,780.1 | – | 534.6 | 63.8/16.4/–/4.9 |
| 2021 | FY2021 AR p.74 statement of comprehensive income | 11,240.8 | 7,401.2 | 1,810.1 | – | 487.8 | 65.8/16.1/–/4.3 |
| 2022 | FY2022 AR p.81 statement of comprehensive income | 15,352.6 | 10,727.1 | 2,169.2 | – | 549.5 | 69.9/14.1/–/3.6 |
| 2023 | FY2023 AR p.86 statement of comprehensive income | 16,821.6 | 11,551.1 | 2,378.3 | – | 658.3 | 68.7/14.1/–/3.9 |
| 2024 | FY2024 AR p.87 note 3.1 Expenses | 15,904.7 | 10,378.1 | 2,483.7 | – | 692.9 | 65.3/15.6/–/4.4 |
| 2025 | FY2025 AR p.94 note 3.1 Expenses | 15,703.5 | 10,246.8 | 2,507.6 | – | 713.9 | 65.3/16.0/–/4.5 |
| 2026 | FY2026 AR p.103 note 3.1 Expenses | 15,671.2 | 10,059.9 | 2,598.3 | – | 692.9 | 64.2/16.6/–/4.4 |

**Definitions**
- **total_expenses**: the sum of the by-nature operating expense lines. Lines: change in inventories, raw materials, employee benefits, D&A, freight on external despatches, external services, other expenses, and the FY2013–FY2015 direct carbon emission expense/credit (a recurring operating cost while the carbon tax applied).
  - It is before finance costs and the equity-accounted share.
  - From FY2024 it is note 3.1 "Total expenses", which also includes the FY2026 net FX expense of 11.1.
  - Checked against the statement: revenue + other income + associates − total − excluded items − finance costs = profit before tax, to the decimal (e.g. FY2012 −976.1, FY2016 518.4, FY2021 1,685.6).
- **materials**: raw materials and consumables used + change in inventories of finished goods and WIP. An inventory build is a credit and reduces materials (e.g. FY2022 change in inventories was a 592.7 credit).
- **employee**: employee benefits expense.
- **d_and_a**: depreciation and amortisation expense; includes right-of-use depreciation from FY2020.

**Exclusions** (separately presented lines; amounts are in each row's `scope_note`)
- Impairment expenses and write-backs, every year they occur.
- Restructuring costs: FY2012–FY2019, FY2021, FY2022.
- FY2020 inventory spares write-down 37.0.
- Other underlying adjustments in the Earnings Report reconciliation (business development, legal provisions, pension fund adjustments; from FY2024 also restructuring) are not shown as separate lines and the AR does not say which expense line holds them. They therefore stay in the total; excluding them would mean guessing their line.

**Blanks**
- `occupancy` is blank every year. Neither the statement nor note 3.1 presents a rent/property line.
- Lease rental figures exist in the separate leases note (e.g. FY2026 variable 27.2, short-term 2.9, low-value 10.1). They were not used, because that note is not the one the other lines come from (same-note rule).

**Year-to-year moves**: no share moves by more than 10 pp.
- The largest are materials +4.9 pp in FY2017 (raw materials used rose from 4,817.7 to 6,151.1; the change in inventories swung from a 195.7 expense to a 180.3 credit) and +4.1 pp in FY2022 (raw materials used rose from 7,609.4 to 11,319.8).
- From FY2024 the note-based total includes restructuring, which earlier years presented separately. Per the Earnings Report reconciliations it was 6.6 in FY2024, 0.4 in FY2025 and 79.8 in FY2026, under 1% of the total in each year.

### Contracted services (v4.1)

- `contracted` = "Freight on external despatches", from the same statement (FY2012–FY2023) or note 3.1 (FY2024–FY2026), every year. No new pages.
- "External services" (e.g. FY2026 1,049.2) is not included. The filings never define what it contains, so it cannot be identified as activity-scaled contracted services. It stays in other; the amount is listed in each `scope_note`.
- No overlap with materials (raw materials and consumables + change in inventories).
- Share of total: 6.0% (FY2012) → 5.0% (FY2026), range 4.6–6.3%. No move above 10 pp.
