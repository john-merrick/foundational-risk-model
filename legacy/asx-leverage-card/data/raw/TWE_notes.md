# TWE (Treasury Wine Estates) — fundamentals notes

Coverage: FY rows FY2012–FY2014; H1/H2 rows FY2015–FY2026 (latest reported period = FY2026, year ended 30 June 2026). TWE was demerged from Foster's in May 2011, so FY2012 is its first full standalone year. June year end. All amounts A$ millions (TWE reports in AUD; no conversion). Shares in millions from the contributed-equity notes.

## Documents (`data/sources/TWE/`)
`*.txt` = `pdftotext -layout` extracts. Page references in the CSV `source` column are **PDF page numbers** (form-feed index of the extract).

TWE investor site (storyblok CDN), base `https://a.storyblok.com/f/171317/x/`:

| File | URL suffix |
|---|---|
| TWE_AR_2012.pdf | c4ae4c9fcd/2012-annual-report.pdf |
| TWE_AR_2013.pdf | f653007006/2013-annual-report.pdf |
| TWE_AR_2014.pdf | 86db1f35e8/2014-annual-report.pdf |
| TWE_AR_2015.pdf | 32adb0e28f/2015-annual-report.pdf |
| TWE_AR_2016.pdf | 2d286de2c3/2016-annual-report.pdf |
| TWE_AR_2017.pdf | 56debcb6ae/2017-annual-report.pdf |
| TWE_AR_2018.pdf | 58c2eadb6c/2018-annual-report.pdf |
| TWE_AR_2019.pdf | 0bd1a039d4/2019-annual-report.pdf |
| TWE_AR_2020.pdf | 6462e66802/2020-annual-report.pdf |
| TWE_AR_2021.pdf | 3bd1e11e2b/2021-annual-report.pdf |
| TWE_AR_2022.pdf | 8f7bf1d657/twe-annual-report-2022.pdf |
| TWE_AR_2023.pdf | eae335a0ca/twe-2023-annual-report_fv-combined_updated-11-sept-2023.pdf |
| TWE_AR_2024.pdf | 5755e9ec51/2024-annual-report.pdf |
| TWE_AR_2025.pdf | 7115227654/2025-annual-report.pdf |
| TWE_AR_2026.pdf | 83f39a3aa1/2026-annual-report.pdf |
| TWE_FactBook_2026.pdf | a2292e78d6/2026-fact-book.pdf (5-year P&L, balance sheet, cash flow incl. 1H22–1H26) |
| TWE_1HFY17_4D.pdf | 83c5fd0aaf/appendix-4d-and-2017-interim-results-14-february-2017.pdf |
| TWE_1HFY20_4D.pdf | 5ce32e26dd/appendix-4d-and-2020-interim-results.pdf |
| TWE_1HFY23_4D.pdf | 1682bc4cd6/2023-interim-results-appendix-4d.pdf |
| TWE_1HFY25_4D.pdf | 1773be9f28/appendix-4d-and-2025-interim-results.pdf |
| TWE_1HFY26_4D.pdf | c8ae79d20f/appendix-4d-and-2026-interim-results.pdf |
| TWE_1HFY15_ann.pdf … TWE_1HFY26_ann.pdf | interim results announcements (profit reports): 3be5a17941/2015-…, 5ee7f9f5a3/2016-…, ff7744239d/2017-…, 6aab1055c9/2018-…, 7a86ebdd1b/3-2019-…, b5723a118b/2020-…, 02bd88410b/2021-…, ed3c19bb72/2022-…, 67be68fd24/2023-…, baf14dbe2d/2024-…, f178bb61ea/2025-…, b4d52ee08f/2026-interim-results-announcement.pdf |

Appendix 4D / interim financial reports from the ASX announcements platform (`asx_urls.txt`):
TWE_1HFY15_4D (https://www.asx.com.au/asxpdf/20150227/pdf/42wxvslw6l66hf.pdf, scanned — OCR text in `TWE_1HFY15_4D_ocr.txt`), TWE_1HFY16_4D (…/20160218/pdf/43541tdjv95hb5.pdf), TWE_1HFY18_4D (…/20180131/pdf/43r57zr682m0v4.pdf), TWE_1HFY19_4D (…/20190214/pdf/442lp2cds6kptt.pdf), TWE_1HFY21_4D (…/20210217/pdf/44sqptbj2zrdnf.pdf), TWE_1HFY22_4D (…/20220216/pdf/4560jqy7pqb12s.pdf), TWE_1HFY24_4D (…/20240215/pdf/060dwpbwbr0c95.pdf).

## Sourcing rule
- FY flows for year Y: comparative column of the FY(Y+1) Annual Report (latest restatement); FY2026 from the FY2026 AR. **Exception FY2020** (see restatements).
- H1 flows for year Y: comparative column of the H1 FY(Y+1) Appendix 4D; H1 FY2026 from the 1H FY2026 4D. This keeps H1 and FY on the same restated basis.
- H2 flows = FY − H1 (TWE does not report H2 directly; the Fact Book's 2H figures are not used).
- Balance sheet at 30 June: FY(Y+1) AR comparatives; at 31 December: the H1 4D current column, or the following H1 4D's third (prior-December) column where it was restated (Dec-2015, Dec-2018, Dec-2019, Dec-2020, Dec-2021, Dec-2022).

## Field definitions
- **revenue**: Net sales revenue (NSR), before material items. Excludes other revenue (bottling services, sub-lease, grape/bulk wine) and material-item revenue (e.g. FY2013 US distributor destock adjustment; FY2026 RNDC settlement). Statutory total revenue is not used.
- **ebit_underlying**: TWE **EBITS** — "Management earnings before interest, tax, SGARA and material items" (segment note / EBITS reconciliation). SGARA = AASB 141 fair-value gain/loss on harvested grapes (excluded by TWE; e.g. FY2026 −60.4, FY2024 +10.9). Post-AASB16 lease interest is in net finance costs, so EBITS is before lease interest — no add-back.
- **ebitda_underlying**: TWE **EBITDAS** = EBITS + D&A. Matches TWE-reported EBITDAS in every year (e.g. FY2026 657.5, FY2025 936.8, FY2019 restated 842.9, FY2016 restated 441.0) and 1H22–1H26 Fact Book EBITDAS (1H23 381.3 vs 381.4 and 1H24 364.6 vs 364.7 rounding).
- **d_and_a**: depreciation of PP&E (and ROU assets post-AASB16) + amortisation of intangibles, per segment note / EBITDAS reconciliation. Excludes impairments booked in material items.
- **ebit_statutory**: "Profit/(loss) before tax and finance costs" (statutory income statement).
- **net_finance_costs**: statutory net finance costs (finance costs − finance income). From FY2024 TWE's management figure excludes DAOU earn-out unwinding classified as material items (FY2024 98.3 statutory vs 96.6; H1 FY2025 56.6 vs 54.9; FY2026 108.1 vs 107.4).
- **lease_interest**: "Interest expense on lease liabilities" (annual lease note): FY2019 37.5 (restated), FY2020 39.7, FY2021 34.4, FY2022 32.5, FY2023 30.1, FY2024 28.3, FY2025 27.7, FY2026 25.6. Not disclosed for half-years, so **blank in all H1/H2 rows** (pre-AASB16 also blank).
- **npat_statutory**: net profit/(loss) attributable to shareholders (members) of TWE.
- **operating_cash_flow**: net cash flows from operating activities (includes interest paid, incl. lease interest post-AASB16).
- **capex**: payments for PP&E (incl. agricultural assets in FY2012–FY2016 presentation) + payments for intangible assets. Excludes business acquisitions and sale proceeds.
- **dividends_paid**: "Dividend payments" in the cash-flow statement (FY2012–FY2014 the OFR also shows "dividends paid/distributions to minority interests", e.g. FY2012 78.0 vs 77.7 — statutory 77.7 used).
- **net_debt_excl_leases**: total borrowings (current + non-current carrying value) − lease liabilities − cash. TWE reports lease liabilities inside "Borrowings" and its headline net debt includes leases (FY2026 $1,782.4m) — not used. Matches Fact Book "interest bearing debt" − cash for FY2022–FY2026 within 0.1.
- **lease_liabilities**: AASB16 lease liabilities (current + non-current, borrowings note) from H1 FY2019 (restated). **Pre-AASB16 finance-lease liabilities** (acquired with Diageo Wine) are disclosed and reported here too: Jun-16 85.0, Dec-16 85.4, Jun-17 77.9, Dec-17 74.5, Jun-18 76.7; they are excluded from net_debt_excl_leases so the non-lease debt series is continuous across AASB16 (check: FY2019 reported borrowings 1,165.1 − finance leases 75.1 = restated non-lease borrowings 1,090.0). No material finance leases before FY2016 (blank).
  - Dec-2018 (H1 FY2019) leases 700.2 are **derived**: AASB16-restated total borrowings 1,750.7 (1H FY2020 4D) − (reported borrowings 1,128.0 − finance leases 77.5).
  - Dec-2021 split 1,272.3 debt / 605.0 leases from the 2026 Fact Book (PPA-restated total 1,877.3 per 1H FY2023 4D).
- **undrawn_facilities**: committed unutilised facilities ("Amount unutilised" / "amount of credit unused" in the liquidity-risk note) at June. December values from interim results announcements: Dec-14 593.3, Dec-15 526.4, Dec-16 473.2, Dec-17 538.5, Dec-18 773.8, Dec-19 721.8, Dec-20 1,045.8 (bilateral 785.6 + term funding 260.2, same composition as June-2020's 629.2 + 291.0 = 920.2), Dec-22 814.2. Not disclosed numerically for Dec-21, Dec-23, Dec-24, Dec-25 (only rounded "total liquidity") — blank.
- **total_equity**: total equity incl. non-controlling interests.
- **shares_outstanding_m**: ordinary shares on issue (contributed-equity note). FY2012 = 647,227,144 from FY2012 AR shareholder information (unchanged to 30 June 2013). Dec-2014 = 651.3m from the scanned 1H FY2015 4D (OCR, 0.1m precision).

## Restatements used (not flagged as breaks unless listed below)
- FY2013: early adoption of revised AASB 9 (hedge accounting) — FY2014 AR restated FY2013 EBITS 209.2→216.2, EBITDAS 286.0→293.0, statutory EBIT 58.3→65.3, NPAT 42.3→47.2.
- FY2014: FY2015 AR reclassified close-out of currency swaps — OCF 185.5→190.7.
- FY2015: FY2016 AR reclassified selling/IT costs — NSR 1,848.3→1,857.2; 1H FY2016 4D restated 1H FY2015 NSR 882.7→884.1. EBITS unchanged.
- FY2016 / H1 FY2016: AASB 141 bearer-plants amendment (adopted FY2017, retrospective) — FY2016 EBITS 342.0→334.2, D&A 99.0→106.8, statutory EBIT 280.7→270.4, NPAT 179.4→173.3, equity 3,635.1→3,569.2; H1 FY2016 EBITS 146.8→142.8, NPAT 60.6→58.6, Dec-15 equity 3,605.9→3,543.9. Both halves are on the restated basis, so FY2017 is comparable — no break.
- FY2019 / H1 FY2019: AASB 16 full retrospective restatement — **break** (below).
- FY2020: The IFRIC SaaS (cloud configuration) decision was applied in the FY2021 AR, restating FY2020 (EBITS 533.5→512.6, D&A 164.4→163.3, statutory EBIT 455.6→434.6, NPAT 260.8→245.4, OCF 388.8→366.9, intangible capex 29.9→8.0). H1 FY2020 was never restated, so **FY2020 flows use the FY2020 AR as reported** to keep H1/H2 FY2020 consistent. The 30 June 2020 balance sheet uses the restated comparatives (equity 3,596.1 vs 3,623.4). H1 FY2021 onward is SaaS-restated (1H FY2022 4D: H1 FY2021 EBITS 284.1→281.2, OCF 326.9→321.5, intangible capex 10.7→5.3, Dec-20 equity 3,559.9→3,530.7). Effect ~$20m EBITS p.a.; not flagged.
- H1 FY2022: final PPA for Frank Family Vineyards — 1H FY2023 4D restated H1 FY2022 OCF 330.5→341.7 (reclass to acquisition payments 429.0→439.7), Dec-21 borrowings 1,873.2→1,877.3, cash 616.6→617.1.
- Dec-2022: final PPA for Chateau Lanessan — equity 3,911.1→3,908.1 (1H FY2024 4D). The 2026 Fact Book still shows 3,911.1.
- Dec-2019 equity 3,699.5→3,709.9 per 1H FY2021 4D comparatives (used).

## Structural breaks
- **H2 FY2016 = 1** — Diageo Wine acquisition completed 1 January 2016 (cash consideration $803.7m in FY2016 payments for subsidiaries); first half with its earnings and finance leases. The acquisition funding ($475.5m entitlement offer + new debt) sat in escrow at 31 Dec 2015 (cash $1,101.2m; net cash position), so H1 FY2016 balance-sheet items are also atypical.
- **H1 FY2019 = 1** — first AASB 16 period in the series (H1 FY2019 and FY2019 restated: FY2019 EBITS 662.7→681.0, D&A 103.0→161.9, net finance costs 52.0→85.7, NPAT 419.5→408.5, equity 3,706.1→3,641.5; H1 FY2019 EBITS 338.3→346.9, D&A 50.0→78.6, net finance costs 24.1→40.7, NPAT 219.2→213.4, OCF 93.1→114.5). FY2018 and earlier are AASB 117.
- **H1 FY2024 = 1** — DAOU Vineyards acquisition completed 12 December 2023 (US$900m + up to US$100m earn-out; payments for subsidiaries $1,204.6m), funded by an $825.4m equity raising, $139.1m consideration shares (shares 721.8m→811.4m) and debt. Dec-2023 balance sheet includes DAOU; H2 FY2024 is the first full half of DAOU earnings.
- Not flagged (economic or minor): China tariffs on Australian wine (provisional Nov 2020, final Mar 2021, removed Mar 2024 — visible in H2 FY2021–FY2023 Penfolds mix, then recovery in H1 FY2025); COVID-19 (H2 FY2020); Frank Family Vineyards acquisition (Dec 2021, ~$440m); US Commercial brand divestments (FY2021); TPB impairment (FY2024, statutory only); FY2026 Americas impairment and strategic-review write-downs ($1,712.2m pre-tax material items, statutory only) and dividend suspension (no H2 FY2026 dividend payments).

## Quality checks
- CSV: exact v2 header; FY2012–FY2014 single FY rows, FY2015–FY2026 H1+H2 rows; every row sourced.
- ebitda_underlying − d_and_a = ebit_underlying exactly in every row (EBITDAS defined as EBITS + D&A).
- H1 + H2 = FY by construction for all flows; H1 values were checked against the following-year 4D comparatives and FY values against the following-year AR comparatives (same basis, see restatements).
- EBITS, NSR, EBITDAS, net debt cross-checked to the 2026 Fact Book five-year tables (FY2022–FY2026, 1H22–1H26) — all match (Fact Book D&A rounding ±0.1).
- Seasonality: H1 NSR > H2 NSR in most years (Oct–Dec trading, Lunar New Year shipments); H2 FY2024–FY2026 reflects DAOU and Penfolds China re-entry. H2 statutory EBIT is low/negative in FY2023 (material items), FY2024 (TPB impairment, −2.3) and FY2026 (Americas write-downs, −517.8).
- Notable statutory losses: FY2014 (−100.9; $424.6m other expenses incl. material items, mainly US write-downs), FY2026 (−1,077.8).

## Latest-year debt profile (meta, 30 June 2026)
- Total borrowings 1,996.7 (current 214.0, non-current 1,782.7) incl. leases 465.5 (current 64.0) → gross debt excl. leases 1,531.2 (USPP carrying 580.7; syndicated term loan US$650m carrying 943.7; revolving bank drawings 22.4; capitalised facility costs netted). FY2026 AR Note 18 (p.115–116).
- Debt maturing within 12m = 150.0 (current borrowings 214.0 − current leases 64.0; mainly USPP due June 2027). 24m: null — TWE discloses only undiscounted contractual flows incl. interest (bank loans ≤2y 281.7; USPP ≤2y 194.9) and syndicated tranches (US$125m Dec-2027, US$120m Jun-2029, US$120m Dec-2029, US$105m Dec-2030, US$180m Jun-2031).
- Floating share after hedging 0.22 = variable-rate liabilities net of hedged amounts 338.1 (bank loans; USPP nil) / 1,531.2 (Note 25(b), p.126; FY2025: 489.3).
- Committed undrawn facilities 1,065.6 (available 2,616.2, utilised 1,550.6) — Note 25(a), p.124.

## v3 additions: KPIs, working capital, events, debt profile
Page references `p.N` are PDF page indices of the text extract.

### KPIs (`TWE_kpis.csv`)
- **volume_m_9l_cases.** Group shipments, m 9L cases (9Le from FY16).
  - FY12–FY18 and 1H15–1H18 come from AR/half-year profit tables.
  - FY19–FY23 and 1H19–1H23 come from the 2023 Fact Book (downloaded to `data/sources/TWE/TWE_FactBook_2023.pdf`; five-year P&L, restated basis). The AR2019–AR2021 and 1H19–1H21 releases give no group volume.
  - FY24–FY26 and 1H24–1H26 come from the 2026 Fact Book.
  - H2 = FY − H1, derived.
  - 1H19 is 18.7 in the Fact Book against 18.6 in the 1H20 release comparative; the Fact Book value is used.
- **nsr_per_case (A$).** H1 values are reported. FY12–FY14 FY values are "Net sales revenue/case". Full-year NSR/case is stored on H2 rows as `nsr_per_case_fy`. TWE does not report 2H NSR/case, and the contract forbids deriving it.
- **Divisional changes (not split in the KPI file):**
  - Regions (Americas, ANZ, EMEA, Asia) were used to F21.
  - From F22: Penfolds, Treasury Americas and Treasury Premium Brands (TPB). The 2023 Fact Book restates F19–F23 on this basis. Penfolds was 2.8m cases at A$287/case in F19, rising to 2.3m cases at A$354/case in F23.
  - DAOU has been consolidated since December 2023 (1.3m 9Le, $359.8m NSR in F25).
  - US Commercial brands were divested in March 2021.
  - TPB commercial impairment in F24; China tariffs Nov 2020 – Mar 2024.
  - The F26 Fact Book reports new segments (Penfolds by market, Treasury Americas, Treasury Collective) with 1H/2H detail.
- **Gaps:**
  - `nsr_per_case`: 1H15 is not disclosed (only volume and NSR in the 1H15 release). H2 for all years: only full-year figures exist.
  - `luxury_share_pct`: not extracted. The F26 Fact Book shows it only as a chart with ambiguous label placement.
  - Depletion volumes are not reported at group level.

### Working capital (`TWE_wc.csv`)
- Current receivables, current inventories (non-current maturing inventory excluded) and current trade and other payables come from the statutory balance sheet in each AR / 4D.
- 1H15 comes from the OCR extract of the 1H15 4D; the page is not resolvable.

### Events (`TWE_events.csv`)
- **Equity raises:**
  - 2015 Diageo Wine entitlement offer ($475.4m net).
  - 2023 DAOU entitlement offer at $10.80 ($807.1m net).
- **Dividend changes:**
  - Cuts: F20 final (−60%), 1H21 interim (−25%), 1H24 interim (−5.6%).
  - Suspensions: F26 interim (16 Feb 2026) and F26 final.
- **Impairments:** FY13 US inventory provisions $154.3m, FY14 $345.2m, F24 TPB $343.8m pre-tax, 1H26 US assets $987.6m pre-tax (FY26 $1,066.4m gross).
- **Guidance actions:** July 2013 downgrade, Jan 2020 downgrade, Oct 2025 withdrawal.
- **Acquisitions and divestments:** Diageo Wine, DAOU, US Commercial divestment.
- **Buy-backs:** F17 $300m, F25 $200m.
- **CEO changes:** 2013, 2020, 2025.
- **Dates taken from market reports** (the filings give only month or context), noted in each description: 2013-07-15, 2015-10-14, 2020-01-20, 2023-10-31, 2025-10-13. The US Commercial divestment date (2021-03-31) is month-end, because the filing says only "March 2021".
- **Not found:** no credit rating is disclosed, so there are no rating actions; no covenant waivers.

### Debt profile (meta `debt_profile`)
- As at 30 June 2026 (AR2026 notes 18, 25).
- A$ face values by fiscal year are not disclosed. The syndicated loan ladder is given in US$ (`maturity_ladder_usd`); the USPP has only a range and contractual-flow buckets.
- Committed facilities are $2,616.2m, of which $1,550.6m is utilised.
- Fixed share 77.9% is derived: 1 − variable-rate $338.1m / gross debt excl. leases $1,531.2m.
- Covenants: net debt/EBITDAS and interest cover; levels not disclosed.
- `input_hedging` is not included: grape and bulk-wine costs are not hedged with instruments, and the FX hedging is not an input-cost hedge.


## Cost structure (contract v4)
File: `TWE_costs.csv`. Sources are TWE annual reports FY2012–FY2026 (`TWE_AR_{year}.pdf`), current-year column, A$m.

TWE presents its income statement **by function**: cost of sales, selling, marketing, administration and other. It does not disclose raw materials or consumables by nature. The nature figures in the notes are company-wide totals and partly sit inside cost of sales, because winery and vineyard labour, depreciation and vineyard lease costs are capitalised into inventory and released through cost of sales. These figures are employee benefits / salaries and wages, operating-lease or lease expenses, and D&A.

Treatment, decided by Main (2026-12-15) to match the retailers' cost-of-sales treatment: **materials = cost of sales**. Employee, occupancy and D&A are filled only where cost of sales + those note figures ≤ total. Otherwise they are blank, and their note values are quoted in that row's scope_note.

- **total_expenses** = cost of sales + selling + marketing + administration + other expenses (from FY2021 the net "other income/(expenses)" line), less the pre-tax material items booked in those lines (material items note). Revenue-side and other-income material items are left out of the adjustment:
  - FY2012: IT settlement receipt 31.5 (other income);
  - FY2013: 32.2 against revenue (segment note) plus 9.0 of gains in other income;
  - FY2014: 25.1 against revenue.
  - Share of associates is not included. SGARA (agricultural fair-value movement) is not a contract exclusion and stays in.
- **materials** = statutory cost of sales. It excludes the material-item inventory write-downs that the inventory note places in cost of sales: FY2013 −82.4, FY2014 +4.7 reversal, FY2015 −4.6. Other material items (FY2013 special depletion allowance 38.1, FY2025 26.6 and FY2026 about 143 not allocated to "other income/(expenses)") are not allocated to lines by the filing and stay in. FY2024 inventory write-down 9.9 is in "other income/(expenses)" (FY2025 AR note 4).
- **employee** (where filled, and as quoted when blank):
  - FY2012–FY2014: "employee benefits incurred during the year" (employee provisions note);
  - FY2015: note 4 "employee benefit expenses";
  - FY2016+: note 4 salaries and wages + share-based payments.
  - The FY2016 report restates FY2015 salaries and wages as 336.7 against 300.2 originally, so the definitions differ.
- **occupancy**: rental expense relating to operating leases to FY2019; from FY2020 (AASB 16) variable lease payments not in lease liabilities (mostly vineyard leases) + low-value + short-term lease expenses (lease note).
- **d_and_a**: "depreciation and amortisation" in the operating cash-flow reconciliation (incl. right-of-use depreciation from FY2020; impairments shown separately). It ties to the FY2012 and FY2015 note 4/5 D&A lines.

Blanks: employee, occupancy and d_and_a are blank in FY2013 and FY2015–FY2026 because cost of sales + note figures > total, i.e. they double-count costs inside cost of sales. FY2012 and FY2014 pass the test and are filled, but the same overlap exists there. Their employee/occupancy/D&A shares are therefore overstated relative to a clean by-nature split and should not be compared across years.

Year-to-year moves: no share moves more than 10 pp. Materials (cost of sales) runs at 70–79% of total. The FY2013 peak of 78.9% reflects weather-affected vintages and US destruction costs not allocated to material items.

Latest year (FY2026): materials 72.3%; employee, occupancy and D&A blank (note values: employee 477.2 = 21.8%, occupancy 188.1 = 8.6%, D&A 165.3 = 7.5% of total).

| FY | total | cost of sales (materials) | employee (note) | occupancy (note) | D&A (note) | COS+notes | columns filled? |
|---|---|---|---|---|---|---|---|
| 2012 | 1495.8 | 1100.0 | 243.4 | 36.5 | 67.7 | 1447.6 | all |
| 2013 | 1549.1 | 1221.5 | 283.3 | 50.3 | 76.8 | 1631.9 | materials only |
| 2014 | 1656.4 | 1214.2 | 308.4 | 47.5 | 85.7 | 1655.8 | all |
| 2015 | 1761.5 | 1334.1 | 300.2 | 53.6 | 84.5 | 1772.4 | materials only |
| 2016 | 2013.8 | 1509.5 | 383.5 | 63.6 | 99.0 | 2055.6 | materials only |
| 2017 | 2084.8 | 1568.3 | 391.0 | 84.7 | 108.3 | 2152.3 | materials only |
| 2018 | 1981.3 | 1435.6 | 403.1 | 87.0 | 97.5 | 2023.2 | materials only |
| 2019 | 2240.0 | 1660.8 | 431.3 | 100.5 | 103.0 | 2295.6 | materials only |
| 2020 | 2186.0 | 1588.9 | 415.0 | 166.2 | 164.4 | 2334.5 | materials only |
| 2021 | 2164.2 | 1659.2 | 342.7 | 192.2 | 150.7 | 2344.8 | materials only |
| 2022 | 2042.0 | 1488.5 | 353.2 | 192.9 | 148.6 | 2183.2 | materials only |
| 2023 | 1969.4 | 1413.7 | 400.3 | 160.0 | 147.4 | 2121.4 | materials only |
| 2024 | 2137.5 | 1573.7 | 428.3 | 179.7 | 155.5 | 2337.2 | materials only |
| 2025 | 2246.4 | 1571.5 | 479.1 | 211.5 | 166.5 | 2428.6 | materials only |
| 2026 | 2193.4 | 1584.9 | 477.2 | 188.1 | 165.3 | 2415.5 | materials only |

| FY | Source (PDF pages) |
|---|---|
| 2012 | TWE_AR_2012.pdf p.67 (income statement); p.85 (material items note); employee p.112; occupancy p.84; D&A p.113 (cash-flow reconciliation) |
| 2013 | TWE_AR_2013.pdf p.74 (income statement); p.90 (material items note); p.94 (segment note, revenue material items); p.90 (other income); p.98 (inventory write-down in cost of sales); employee p.118; occupancy p.90; D&A p.119 (cash-flow reconciliation) |
| 2014 | TWE_AR_2014.pdf p.77 (income statement); p.94 (material items note); p.98 (segment note, revenue material items); p.102 (inventory write-down in cost of sales); employee p.127; occupancy p.93; D&A p.128 (cash-flow reconciliation) |
| 2015 | TWE_AR_2015.pdf p.78 (income statement); p.89 (material items note); p.92 (inventory write-down in cost of sales); employee p.88; occupancy p.88; D&A p.91 (cash-flow reconciliation) |
| 2016 | TWE_AR_2016.pdf p.67 (income statement); p.77 (material items note); employee p.76; occupancy p.76; D&A p.79 (cash-flow reconciliation) |
| 2017 | TWE_AR_2017.pdf p.65 (income statement); p.75 (material items note); employee p.74; occupancy p.74; D&A p.77 (cash-flow reconciliation) |
| 2018 | TWE_AR_2018.pdf p.66 (income statement); p.77 (material items note); employee p.76; occupancy p.76; D&A p.79 (cash-flow reconciliation) |
| 2019 | TWE_AR_2019.pdf p.66 (income statement); p.77 (material items note); employee p.77; occupancy p.77; D&A p.79 (cash-flow reconciliation) |
| 2020 | TWE_AR_2020.pdf p.67 (income statement); p.80 (material items note); employee p.80; occupancy p.87; D&A p.82 (cash-flow reconciliation) |
| 2021 | TWE_AR_2021.pdf p.77 (income statement); p.90 (material items note); employee p.89; occupancy p.97; D&A p.92 (cash-flow reconciliation) |
| 2022 | TWE_AR_2022.pdf p.79 (income statement); p.90 (material items note); employee p.89; occupancy p.97; D&A p.92 (cash-flow reconciliation) |
| 2023 | TWE_AR_2023.pdf p.83 (income statement); p.94 (material items note); employee p.93; occupancy p.101; D&A p.96 (cash-flow reconciliation) |
| 2024 | TWE_AR_2024.pdf p.54 (income statement); p.59 (material items note); employee p.59; occupancy p.63; D&A p.60 (cash-flow reconciliation) |
| 2025 | TWE_AR_2025.pdf p.93 (income statement); p.104 (material items note); employee p.103; occupancy p.111; D&A p.106 (cash-flow reconciliation) |
| 2026 | TWE_AR_2026.pdf p.87 (income statement); p.98 (material items note); employee p.97; occupancy p.105; D&A p.100 (cash-flow reconciliation) |

### Contracted services (v4.1)

- `contracted` left blank for every year (FY2012–FY2026): TWE reports by function, and neither the income statement nor the expense / other earnings disclosures note in any year separately discloses freight, distribution, logistics, commissions or outsourced services (searched every annual report). Freight and distribution sit inside cost of sales (`materials`) and selling expenses, and are not split out.
