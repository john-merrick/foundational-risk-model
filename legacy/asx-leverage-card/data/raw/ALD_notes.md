# ALD (Ampol Limited, formerly Caltex Australia) — fundamentals notes

Coverage: FY rows for FY2012–FY2014; H1/H2 for 2015–2025; H1 2026 alone (reported 24 Aug 2026). 31 December year end, so fiscal_year = calendar year. All amounts are in A$ millions, as Ampol reports them. Shares are in millions.

## Documents (`data/sources/ALD/`)
Page references in `source` are **PDF page numbers** (the form-feed index of the `pdftotext -layout` `.txt` extract), not printed folios.

| File | Origin |
|---|---|
| ALD_FR_2013.pdf | 2013 Preliminary Final Report & Financial Report (ASX 24 Feb 2014). Retrieved via Market Index announcement API id `XASX:ALD:XX784030` (`https://www.marketindex.com.au/data-api/api/v1/announcements/XASX:ALD:XX784030/pdf/inline/...`) |
| ALD_FR_2014.pdf | 2014 Preliminary Final Report & Financial Report — https://announcements.asx.com.au/asxpdf/20150223/pdf/42ws67x1wnpcqr.pdf |
| ALD_AR_2015.pdf | https://assets.contentstack.io/v3/assets/blt35cb056c1c8431c3/blt59618c2f9b28887e/686b47c2167482eef31b0ff2/2015_Annual_Report.pdf |
| ALD_AR_2016.pdf | …/blt3a04b6ab6ba26f6d/686b47cc16ecf877ba4eae24/ASX_2016_Annual_Report_FINAL.pdf |
| ALD_AR_2017.pdf | https://announcements.asx.com.au/asxpdf/20180329/pdf/43std93l68lydf.pdf |
| ALD_AR_2018.pdf | …/blt0dc85d9791a7f382/686b47cd47548f2804569500/CALTEX_AR_FULL_ASX.pdf |
| ALD_AR_2019.pdf | …/blt555bbbd45ad0b39f/686b47dea79587c016f50f47/Caltex_Australia_2019_Annual_Report.pdf |
| ALD_AR_2020.pdf | …/blt5f6feec2d8d50e58/686b47d816ecf844b84eae28/AMPOL_Annual_Report_ASX_2020.pdf |
| ALD_AR_2021.pdf | …/blt235304e4b368f6aa/686b0dc2f1c7c28a634ec300/FINAL_2021_Ampol_Limited_Annual_Report.pdf |
| ALD_AR_2022.pdf | …/blt4a6d9f4a4e01e222/686b0da60881f7421eaa1271/2022_Ampol_Annual_Report.pdf |
| ALD_AR_2023.pdf | …/bltc18e27f877d7528f/686b0da77c2fb5096b88e553/FY23_Annual_Report.pdf |
| ALD_AR_2024.pdf | …/bltf2b88cca4ee2d090/686b0daa16ecf85da24ead41/2024_Annual_Report.pdf |
| ALD_AR_2025.pdf | …/blt6dc3980513c3b9ee/699d18794357070008f67473/21390_Ampol_AR25_Interactive.pdf |
| ALD_HY2015_Report.pdf … ALD_HY2019_Report.pdf | Caltex Half Year Reports, ASX 23 Aug 2015, 22 Aug 2016, 28 Aug 2017, 27 Aug 2018, 26 Aug 2019. Retrieved via Market Index announcement API ids `XASX:ALD:2A874155`, `2A967241`, `2A1032518`, `2A1099751`, `2A1168320` |
| ALD_HY2020_Report.pdf | 2020 Half Year Report, ASX 25 Aug 2020 (Market Index id `XASX:ALD:2A1244696`). The text layer is outlined glyphs, so figures come from the OCR file `ALD_HY2020_Report_ocr.txt`. |
| ALD_HY2021_Report.pdf | …/blt9057f60755ee9f0a/686b0dba8d0d02554d95e12c/Half_Year_Report_2021.pdf |
| ALD_HY2022_Report.pdf | …/blt3e1f45ad7a1eb86e/686b0da019cab2e150cec50b/2022_Half_Year_Report_FINAL.pdf |
| ALD_HY2023_Report.pdf | …/blt3b21639a1d79fac1/686b0db24b4fe9541e5c4b92/2023_Half_Year_Report.pdf. Text is outlined, so figures come from the OCR file `ALD_HY2023_Report_ocr.txt`. |
| ALD_HY2024_Report.pdf | …/blt1625f23db712801f/686b0d910881f74f29aa126d/HY24_Report.pdf |
| ALD_HY2025_Report.pdf | …/blt8af5aae3c3a2288d/2025%20Half%20Year%20Reports1.pdf |
| ALD_HY2026_Report.pdf | …/blt4bac5853a86549ec/6a8b785c06e3dd53bdfe407d/2026_Half_Year_Report.pdf |
| FY_2021_Results_Presentation.pdf | …/blt7d3d67c8b997cd88/686b0dbc0881f702dbaa1279/FY_2021_Results_Presentation.pdf. Source of FY2020 RCOP EBITDA 812.9 and RCOP D&A 411.7. |
| Caltex_1H19_Results_Presentation.pdf, CTX_HY2015_Release.pdf, CTX_historicals_BU_FY18/1H19.pdf | Cross-checks only: 1H19 net borrowings $1,264m; 1H15 RCOP EBIT $383m; Caltex "Historical Business Unit Information" packs (FY16–1H19 RCOP EBITDA/D&A), archived at web.archive.org from caltex.com.au. |

`…` = `https://assets.contentstack.io/v3/assets/blt35cb056c1c8431c3` (Ampol investor centre CDN).

## Sourcing rule
- **H1 flows** (P&L and cash flow): taken from the comparative column of the next year's half-year report, which is the latest restatement. For example, 1H15 comes from the 1H16 report. The exception is 1H26, taken from the 1H26 report.
- **FY flows**: taken from the comparative column of the next annual report. The exceptions are:
  - FY2015, taken from the FY2015 AR (original basis; see revenue below).
  - FY2025, taken from the FY2025 AR.
- **H2 flows** = FY − H1.
- **Balance sheets**: each 30 June balance sheet comes from that period's own half-year report. Each 31 December balance sheet comes from the matching FY column. I checked that the comparatives in later reports are unchanged in substance.

## Field definitions
- **revenue**: statutory "Revenue" net of product duties and taxes (fuel excise). The basis changes over time:
  - FY2017 onwards: Ampol reports revenue net of excise; FY2017 was restated in the FY2018 AR.
  - FY2012–FY2016, 1H15 and 1H16: revenue minus the separately disclosed "Product duties and taxes" line. This reproduces the restated basis exactly: FY2017 21,398.3 − 5,112.4 = 16,285.8.
  - Customer rebates were reclassified into revenue from FY2016 (1H16 restated; about 0.5% lower). FY2012–FY2015 and 1H15 are before this reclassification.
  - 2021–2022 figures are total operations, including the discontinued Gull NZ business.
- **ebit_underlying**: RCOP EBIT excluding Significant Items, from the segment reconciliation. RCOP (replacement cost of sales operating profit) is Ampol's/Caltex's headline underlying measure. It excludes the inventory gains and losses and the contract price lags that statutory historical-cost (HCOP) profit includes.
  - 1H15: the 1H16 report's reconciliation omits the significant-item line. The 1H15 figure is therefore 415.2 less the $31.9m WA land-sale gain, giving 383.3; this agrees with the 1H15 release.
  - Post-AASB16 lease interest sits in net finance costs, so EBIT is before lease interest. No add-back was needed.
- **ebitda_underlying**:
  - 1H21–1H26: Ampol's reported "RCOP EBITDA excluding Significant Items" from the segment note.
  - FY2020: RCOP EBITDA as reported in the FY2021 results presentation.
  - Otherwise: RCOP EBIT + D&A, excluding D&A booked as a Significant Item. Accelerated depreciation removed: FY2014 $22.8m (Kurnell/cost review); 1H20 $6.6m (Ampol rebrand).
  - The result matches the Caltex historical pack for FY17 1,188, 1H17 560, 1H18 563, FY18 1,081 and 1H19 447. FY16 differs: the pack shows RCOP EBITDA 1,058 / EBIT 849 on a re-segmented basis, vs the statutory segment note's EBIT 813.5 used here (EBITDA 1,022.8).
  - EBITDA − D&A = EBIT for every row.
- **ebit_statutory**: statutory profit before income tax + statutory net finance costs (total operations). This equals Ampol's segment "Statutory EBIT" except for small reclassifications (FY2022 1,200.3 vs segment 1,199.2).
- **d_and_a**: RCOP / underlying D&A consistent with the EBITDA above. Statutory total D&A differs where accelerated depreciation was a Significant Item (FY2014 203.0; 1H20 207.9; FY2020 422.2; FY2021 381.0).
- **net_finance_costs**: statutory net finance costs. 2021–2022 include Gull's discontinued net finance costs (1H22 4.2; FY2022 5.0).
  - FY2022 is on the FY2023 AR restated basis (178.8 continuing). This excludes the $71.8m unrealised electricity-derivative gain originally booked in finance income.
  - The virtual credit card (VCC) merchant fees that Ampol's segment note treats as finance costs from 2024 are excluded; they are operating expenses statutorily.
- **lease_interest**: "Finance charges on leases" / "interest expense on leases". Blank before AASB 16 (2019).
- **npat_statutory**: net profit attributable to equity holders of the parent, total operations. There are material non-controlling interests (Ampol Property Trusts) from 2020.
- **operating_cash_flow**: net operating cash inflows. The cash flow statements cover both continuing and discontinued operations.
- **capex**: purchases of PP&E + major cyclical maintenance + purchases of intangibles. It excludes:
  - acquisitions;
  - capitalised borrowing costs;
  - NZ emissions units (in operating cash flow);
  - government grants received.
- **dividends_paid**: dividends paid to Ampol shareholders. Distributions to NCI are excluded.
- **net_debt_excl_leases**: interest-bearing liabilities (including bank overdraft, excluding lease liabilities) − cash. This matches Ampol "net borrowings": FY2020 433.9, FY2021 723.7, FY2022 2,358.9, 1H23 2,379.8, FY2023 2,194.7, 1H24 2,555.3, FY2024 2,766.3, 1H26 3,523.3, 1H20 1,232.7, 1H19 1,263.6.
  - **Exception, 30 June 2025**: Ampol's figure adds $549.6m of virtual credit card liabilities classified as payables (2,822.0 vs 2,272.4 here).
  - 2019: the AASB16 lease liabilities that Caltex reported inside interest-bearing liabilities are stripped out using the lease notes.
- **lease_liabilities**: current + non-current lease liabilities. At 30 Jun 2022 this excludes $58.5m of Gull leases held for sale.
- **undrawn_facilities**: undrawn committed bank facilities as disclosed. Half-year disclosure starts only in 1H20, so 1H15–1H19 are blank.
- **total_equity**: total equity, including non-controlling interests.
- **shares_outstanding_m**: ordinary shares on issue at period end:
  - 270.000m to FY2015;
  - 260.811m after the April 2016 buy-back;
  - 249.707m after the April 2019 buy-back;
  - 238.302m after the January 2021 buy-back.

## Structural breaks (flag = 1)
- **1H2019 — AASB 16**, adopted 1 Jan 2019 using the modified retrospective approach, so 2018 was not restated.
  - Lease liabilities were about $0.9bn.
  - D&A rose from 120 (1H18) to 191 (1H19); net finance costs rose from 27 to 65.
  - EBITDA and operating cash flow are not comparable with earlier periods.
- **1H2022 — Z Energy acquisition** (10 May 2022) together with the Gull NZ divestment (completed 27 Jul 2022; shown as discontinued and included here in total operations).
  - Revenue, EBITDA, net debt (0.7bn → 3.0bn) and leases step up.
- **1H2026 — EG Australia acquisition**, completed 30 June 2026 for $1,165m cash.
  - The 30 June 2026 balance sheet includes EG: leases 1,252 → 1,676 and net debt 2,903 → 3,523.
  - There is no P&L contribution in 1H26; flows will be affected from 2H26.

## Other definitional changes and restatements (not flagged)
- **RCOP methodology (2022)**: realised externalities FX was moved from RCOP to inventory gain/loss.
  - 1H21 and FY2021 are taken restated: 315.2 / 586.5, versus 339.8 / 631.2 originally.
  - FY2020 and earlier periods still include realised FX in RCOP (e.g. 1H20 +$29.0m; 1H21 original +$24.6m).
- **FY2017 / 1H17 restated in the 2018 reports**:
  - revenue is net of excise;
  - RCOP inventory measurement changed, giving RCOP EBIT 958.9 (was 934.9) and 453.5 (was 472.4).
- **FY2019 / 1H19**: RCOP EBIT slightly restated in the 2020 reports (608.1 / 255.5).
- **FY2020 revenue**: 15,409.1 restated (+2.8 vs AR2020), while 1H20 is restated −2.1 (COVID wage subsidies moved to other income). The effect is immaterial.
- **FY2023 operating cash flow**: restated to 1,517.7 (+5.9) in the FY2024 AR; 1H23 is unchanged, so 2H23 absorbs the change.
- **FY2015**: kept on the AR2015 basis (revenue net of excise 15,086.0) because no rebate-restated 1H15 exists. The FY2016 AR restates FY2015 gross revenue to 19,926.5 (vs 20,027.3).

## Check results
- The CSV has the exact v2 header. Each year has either {FY} (2012–2014), {H1, H2} (2015–2025) or {H1} (2026). Every row has a source.
- EBITDA − D&A = EBIT for every row (EBITDA is either reported or derived).
- H1 + H2 = FY for revenue and underlying EBIT by construction. The H1 and FY inputs come from the same restated vintage.
- Seasonality and ranges look sensible: refiner-margin-driven volatility (2H18 Woolworths contract reset; COVID in 2020; 2022 and 1H26 margin spikes). Negative statutory EBIT/NPAT in 1H20 comes from impairments and the inventory loss.
- 2H25 operating cash flow is −30.6 because the 1H25 VCC working-capital benefit reversed.

## Ambiguities / judgement calls
- **Underlying measure**: RCOP excluding Significant Items was chosen, as requested. Statutory HCOP figures are in `ebit_statutory` / `npat_statutory`.
- **Gull NZ**: included (total operations) in 2021–2022 so that the series stays continuous with 2017–2020, when Gull was consolidated. Ampol's continuing-operations figures exclude Gull.
- **Lease interest 1H22 / FY2022**: continuing operations only, because Gull's lease interest was not disclosed separately (about $1.5–3m).
- **Undrawn facilities FY2022**: 2,670.0 is used (stated in the FY2022 AR text and 1H23 report). The FY2023 AR comparative shows 2,730.0, which matches the FY2022 maturity table.
- **OCR'd half-years**: the 1H20 and 1H23 statements were read from OCR. Key totals were cross-checked against the Directors' Report and capital-management notes (1H20 net debt 1,232.7 / equity 2,543.2; 1H23 net borrowings 2,379.8 / leases 1,126.1 / equity 3,756.8).

## Generative-model inputs (v3): `ALD_kpis.csv`, `ALD_wc.csv`, `ALD_events.csv`, meta `debt_profile`

- Fiscal year = calendar year (H1 = Jan–Jun, H2 = Jul–Dec). KPI values are hand-extracted from the narrative of each report and verified by exact text match (page cited).
- `lytton_refiner_margin_usd_bbl`: Caltex Refiner Margin (CRM) to 2019, Lytton Refiner Margin (LRM) from 2020; methodology amended in Q4 2020 to include other related hydrocarbon costs (FY_2021_Results_Presentation.pdf p.30), so pre/post 2020 values are not strictly comparable. 2015–2016 values are "realised CRM"; 1H2017 uses CRM US$12.36 as restated in the 1H18 report / historical BU file (originally reported realised CRM US$12.59). FY rows 2012–2014; H1 thereafter. Gaps: 1H2020, 1H2021 (no US$/bbl figure in the half-year reports; FY2020 4.70 and FY2021 7.50 exist only as FY values) and all H2 (FY-only or quarterly figures, not derived).
- `sales_volume_total_bl` (bn L): total sales volumes quoted as the revenue driver. Basis breaks: 2012–2014 "fuel sales volumes" (20–21 BL, incl. all products); 2017+ Fuels & Infrastructure total incl. International (CTX historical BU file/half-year reports); no total figure for 2015–2016 (only transport fuels) and none for 1H2026 ("broadly in line") → gaps. FY2023 = 28.4 BL per the 2023 AR (2024 AR restates 27.9). H2 = FY − H1.
- `sales_volume_australia_bl`: Australian wholesale + Convenience Retail, 1H2017–2H2021; gaps 2015–2016 and 2022+ (H1 Australian volumes given only as % changes; FY2022 14.05, FY2023 15.6, FY2024 15.4 BL exist but without H1 split).
- `transport_fuel_sales_volume_bl` (new id): Australian transport fuels, 2015–2017 basis (1H2015 report quotes both 7.7 and 7.8 BL; 7.7 used, confirmed by the 1H2016 comparative).
- Gaps: `retail_fuel_volume_ml`, `fuels_infra_ebit_cpl`, `retail_fuel_margin_cpl`, `lytton_production_bl` not extracted.
- WC: current Receivables (Trade receivables and other assets from 2025) / Inventories / Payables from the balance sheet; A$000 in source to 2019 (converted), A$m from 2020. 1H2020 and 1H2023 from OCR text of the half-year reports (values cross-check with the following-period comparatives). 2012 = 2012 comparative column of the 2013 financial report.
- Events: Kurnell closure (26 Jul 2012), buy-backs (2016, 2019, 2020), CEO retirement (Aug 2019), interim dividend cuts 1H2019 (−43.9%) and 1H2020 (−21.9%), FY2020 impairment $413.4m (Lytton), Z Energy (binding SIA 11 Oct 2021, A$1.785bn consideration on completion 10 May 2022, debt funded), EG Australia ($1.1bn headline, 14 Aug 2025; completed 30 Jun 2026). No equity raise in the period. No dated rating action found in sources (Moody's Baa1 maintained; S&P not cited after 2017) → no rating rows.
- `debt_profile` (30 Jun 2026, HY2026 report): drawn facility maturity profile by calendar year with "beyond 2028" bucket as "2029+"; committed funds $6,549.6m; Moody's Baa1 (outlook/date not disclosed).

## Cost structure (contract v4)

File: `ALD_costs.csv`, one FY row per year FY2012–FY2025 (calendar year; FY2026 not yet complete). A$m, converted from $'000 to 3 dp in FY2012–FY2019. Statutory historical-cost basis, not RCOP, from each year's own report (current-year column). Page numbers are PDF pages.

**Added document.** `ALD_AR_2012.pdf` (+ `pdftotext -layout` extract `ALD_AR_2012.txt`) is the Caltex Australia 2012 Annual Report, which was missing locally.
- It is the company's own report, retrieved from the annualreports.com document archive: https://www.annualreports.com/HostedData/AnnualReportArchive/c/ASX_CTX_2012.pdf.
- Ampol's investor centre only lists reports from 2015.
- The ASX historical announcement search returns nothing for CTX/ALD in 2013.
- Market Index (the source of `ALD_FR_2013.pdf`) is now behind a Cloudflare challenge.
- I cross-checked the FY2012 figures against the FY2013 Financial Report comparatives: product duties 5,027.2, historical-cost COGS 21,959.5, D&A 125.7, personnel 390.6 and operating lease expense 113.2 all agree. Revenue differs only because FY2013 moved other revenue into the revenue line.

**Statement used.** Caltex/Ampol presents expenses by function: COGS, S&D, G&A, etc.
- **total_expenses** comes from the income statement face.
- **employee** and **d_and_a** come from note 3/B2 "Costs and expenses" (personnel expenses, depreciation and amortisation).
- **occupancy** comes from the leases note.

| Year | Document | Income statement | Costs note | Leases note | Significant items |
|---|---|---|---|---|---|
| 2012 | ALD_AR_2012 | p.57 | p.71 | p.90 | — |
| 2013 | ALD_FR_2013 | p.62 | p.80 | p.97 | — |
| 2014 | ALD_FR_2014 | p.62 | p.80 | p.97 | — |
| 2015 | ALD_AR_2015 | p.55 | p.62 | p.91 | — |
| 2016 | ALD_AR_2016 | p.78 | p.85 | p.114 | — |
| 2017 | ALD_AR_2017 | p.80 | p.87 | p.116 | p.89 |
| 2018 | ALD_AR_2018 | p.78 | p.86 | p.117 | — |
| 2019 | ALD_AR_2019 | p.79 | p.87 | p.101 | — |
| 2020 | ALD_AR_2020 | p.81 | p.89 | p.105 | p.91–92 |
| 2021 | ALD_AR_2021 | p.84 | p.93 | p.108 | p.96–97 |
| 2022 | ALD_AR_2022 | p.109 | p.118 | p.138 | p.124 |
| 2023 | ALD_AR_2023 | p.116 | p.125 | p.142 | p.129 |
| 2024 | ALD_AR_2024 | p.126 | p.135 | p.152 | — |
| 2025 | ALD_AR_2025 | p.155 | p.164 | p.178 | p.168 |

**Definitions**
- **total_expenses**: all operating expense lines above operating profit, which equals revenue net of excise + other income − results from operating activities.
  - It covers historical-cost COGS excluding product duties and taxes, net FX, S&D/Refining & Supply/Marketing, G&A and Other expenses.
  - Finance costs, the equity-accounted result and tax are excluded.
  - Excise is removed throughout (FY2012–FY2016 by deducting the "Product duties and taxes" line) so the basis matches revenue in `ALD.csv`.
  - Significant items are excluded where the filing states the line they sit in; details are in each row's `scope_note`. Exclusions by year:
    - FY2012: 441.4 Kurnell closure.
    - FY2013: 14.8.
    - FY2014: 139.9, cost and efficiency review.
    - FY2017: 43.0.
    - FY2018: Other expense line 17.3.
    - FY2020: 536.4, comprising impairment, disposal, rebranding and remediation.
    - FY2021: 59.8 net.
    - FY2022: 65.6.
    - FY2023: 4.1.
    - FY2025: Seaoil impairment 89.9.
  - From FY2022 Ampol stopped stating the income-statement line for most significant items (SaaS, settlements, remediation, transaction costs, Energy Solutions simplification, derivative MTM). Those stay in the total; their amounts are listed in `scope_note`, and none exceeds about 0.3% of the total.
  - FY2021 is total operations including Gull NZ (continuing in that report). FY2022+ is continuing operations, with Gull discontinued and Z Energy consolidated from May 2022.
- **materials**: historical-cost cost of goods sold excluding product duties/excise, so it includes inventory gains/losses.
  - It is reported as one line and may include some refinery operating cost. The filing does not split this out, so the personnel note may partly overlap. The sum check still holds every year.
- **employee**: "Total (operating) personnel expenses" / "Personnel expenses" as reported in each year.
  - FY2015 is the original 366.1; the FY2016 AR later restated it to 313.5.
  - FY2023 is the original 531.3; the FY2024 AR reclassified it to 846.2, so the share steps from 1.4% to 2.5% in FY2024.
- **occupancy**: depends on the year.
  - FY2012–FY2018: "expense recognised in the income statement in respect of operating leases" (mainly property, mostly service-station sites) from the leases/commitments note.
  - FY2019+ (AASB 16): "Expenses relating to short-term leases, leases of low-value assets and variable leases".
- **d_and_a**: total D&A from note 3/B2, including right-of-use depreciation from FY2019. Accelerated depreciation booked as a significant item is removed, because those items are also excluded from the total: FY2014 22.8; FY2020 10.8, FY2021 8.9 and FY2022 1.9 for rebranding.

**Blanks**: none.

**Jumps > 10 pp**: none. Materials is 91–95% of costs every year: Ampol is a fuel refiner/importer whose cost base is crude and product purchases.

### Contracted services (v4.1)

- **contracted** is blank in every year, FY2012–FY2025. The costs note (note 3/B2) and the income statement disclose no freight, transport, distribution, contractor/subcontractor, outsourced-service or commission line by nature.
- "Selling and distribution expenses" (to FY2023) is a function line that mixes personnel, D&A and other costs, so it does not qualify. Freight and shipping into inventory sit in COGS (`materials`).
