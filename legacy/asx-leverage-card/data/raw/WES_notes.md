# WES (Wesfarmers Limited) – fundamentals notes

Coverage (v2 half-yearly): FY rows FY2012–FY2014; H1 + H2 rows FY2015–FY2026 (H1 = half-year to 31 December, H2 = half-year to 30 June). 27 rows, June year end, A$ millions, no currency conversion needed. Latest reported period: H2 FY2026 (30 June 2026).

## Sourcing approach
- **FY totals** (used for FY rows and to derive H2) are the **comparative column of the following year's annual report** (most recent restatement), FY2026 from the FY2026 report – exactly as in the v1 annual file, **except FY2017** (see below). Underlying EBIT comes from the Operating and Financial Review (OFR) "key financial data" tables; undrawn facilities from the financing-facilities / liquidity note.
- **H1 rows** come from the half-year report (Appendix 4D) for the half to 31 December: income statement, balance sheet, cash flow statement, "movement in shares on issue" note, results summary (EBIT excluding significant items) and the borrowings commentary (unused facilities). Flow items use the **following half-year report's comparative column** where it differs (H1 FY2018 restated for discontinued operations; H1 FY2021–FY2025 capex reclassified); all other comparatives were checked and are identical to the originally reported figures.
- **H2 flows = FY − H1** on the same basis (stated as "H2 derived FY-H1" in `source`); H2 balance-sheet items = 30 June balance sheet (identical to the v1 FY values).
- **FY2017 basis change vs v1**: FY2017 was restated in the FY2018 AR to exclude BUKI and Curragh (revenue 64,913, EBIT 4,177), but no half-year report ever restated H1 FY2017 (HY2018 comparatives are unrestated). To keep H2 FY2017 = FY − H1 consistent, FY2017 uses the **original FY2017 AR figures** (revenue 68,444, EBITDA 5,668, EBIT 4,402, D&A 1,266, finance costs 264; cash flow/balance sheet unaffected). FY2015–FY2017 halves are therefore all on the "incl. Coles, BUKI and Curragh" basis.
- Page references in `source` are PDF page indices (not printed folio numbers) of the files saved in `data/sources/WES/`.

## Half-year specifics
- **Underlying EBIT (H1)**: HY results-summary "EBIT (excluding significant items)". Only two halves have significant items in continuing EBIT: H1 FY2018 1,502 vs statutory 1,196 ($306m Target impairment; restated continuing basis per HY2019 report p.8) and H1 FY2021 2,171 vs 2,137 ($34m Target store closures/conversions). FY2015/FY2016 halves had no NTIs. Consequently all other significant items fall in H2: H2 FY2016 (Target/Curragh impairments; statutory EBIT −764), H2 FY2020 (Target/WIS impairments, Kmart restructuring, Coles sale/revaluation gains; underlying 1,445 vs statutory 1,010), H2 FY2021 ($25m), H2 FY2025 (Coregas gain, BPI wind-up, Catch wind-down; underlying 1,887 vs statutory 2,166).
- **ebitda_underlying** = ebit_underlying + d_and_a. Matches reported half-year EBITDA where disclosed (H1 FY2015 2,657, H1 FY2016 2,749, H1 FY2017 3,064, H1 FY2019 1,911). H1 FY2018: income-statement D&A 257 (segment note 258; reported EBITDA excl. significant items 1,760) → ebitda_underlying 1,759, a $1m rounding difference.
- **lease_interest / net_finance_costs (H1 FY2020+)**: income statement "Interest on lease liabilities" + "Other finance costs".
- **capex (H1)**: H1 FY2015–FY2020 "payments for PP&E and intangibles" (single line, consistent with FY2015–FY2020 FY basis; FY2020 AR shows 867 as one line). H1 FY2021 410 = 395 + 15 exploration (HY2022 comparatives); H1 FY2022 583 = 425 + 3 exploration + 155 mine development (HY2023 comparatives); H1 FY2023 676 = 675 (incl. mine development, reclassified) + 1 (HY2024 comparatives); H1 FY2024 577 = 565 + 12 (HY2025); H1 FY2025 594 (HY2026 comparative, single line incl. exploration); H1 FY2026 619.
- **dividends_paid**: final dividends (and specials paid with them) fall in H1, interim dividends in H2. H2 FY2019 2,268 includes the $1.00 special dividend paid April 2019; H1 FY2026 1,714 = final $1.11 + 40c special. Capital returns are excluded (H1 FY2015 $861m, H1 FY2022 $2,267m, H1 FY2026 $1,249m).
- **net_debt_excl_leases (H1)**: current + non-current interest-bearing loans and borrowings minus cash and cash equivalents at 31 December (same definition as annual rows).
- **undrawn_facilities (H1)**: "unused (bank) financing facilities available at 31 December" from the HY borrowings commentary: Dec-2019 3,122; Dec-2020 5,057; Dec-2021 4,727; Dec-2022 1,969; Dec-2023 2,408; Dec-2024 1,101; Dec-2025 1,336 (stated as "committed"). Not disclosed in HY2015–HY2019 reports → blank.
- **shares_outstanding_m (H1)**: "movement in shares on issue" note at 31 December. Dec-2021 1,134.145 per HY2023 report (HY2022 report printed 1,134,144 thousand).
- **Seasonality**: retail earnings peak in the December half (H1 EBIT > H2 every year FY2015–FY2026); H2 operating cash flow is weaker after the Christmas working-capital unwind (e.g. H2 FY2022 745, H2 FY2019 731).

## Definitions
- **revenue**: income-statement "Revenue" line (revenue from contracts with customers + other revenue). Excludes "other income" and share of associate profits. FY2012 "Total revenue" includes Insurance premium revenue (Insurance not yet discontinued in that column).
- **ebit_statutory**: "Earnings before interest/finance costs and income tax expense", continuing operations, incl. significant items. FY2020+ this line is before interest on lease liabilities (equals Wesfarmers' "EBIT (after interest on lease liabilities)" + lease interest, e.g. FY2026 4,184 + 309 = 4,493).
- **ebit_underlying**: Wesfarmers' EBIT excluding significant items / non-trading items (NTIs):
  - FY2014 3,566 (excl. $94m Coles Liquor restructuring and $677m Target goodwill impairment; FY2015 AR).
  - FY2016 3,607 (excl. $1,266m Target impairment, $850m Curragh impairment, $145m Target restructuring; FY2017 AR).
  - FY2018 2,650 (continuing ops excl. $306m Target impairment; FY2019 AR).
  - FY2020 3,179 = reported "EBIT after lease interest excl. significant items" 2,942 + lease interest 237 (significant items: $525m Target impairment, $110m Kmart restructuring, $310m WIS impairment, less $290m gain on Coles 10.1% sale and $220m Coles revaluation gain).
  - FY2021 3,776 = 3,550 + 226 (excl. $59m Kmart Group restructuring).
  - FY2025 4,186 (excl. $233m Coregas sale gain, $97m BPI wind-up profit, less $51m Catch wind-down costs).
  - Other years: no significant items, underlying = statutory. FY2012 and FY2013: Wesfarmers did not present an underlying EBIT; statutory used (FY2012 net NTIs of -$15m were included in headline EBIT).
- **ebitda_underlying** = ebit_underlying + d_and_a by construction. Cross-checks against company-reported figures: FY2012 4,544; FY2013 4,486 (restated); FY2015 4,978; FY2016 4,903 (excl. sig. items); FY2017 5,352 (restated); FY2018 3,171 (restated, excl. sig. items); FY2019 3,511; FY2020 4,707 and FY2021 5,285 ("adjusted EBITDA"); FY2022 5,208; FY2023 5,564; FY2024 5,789; FY2025 6,019 (adjusted); FY2026 6,337 – all match exactly. FY2014 4,648 is derived (reported statutory EBITDA 3,877 + NTIs 771; NTIs sat in impairment/other expenses, not D&A). No mismatches.
- **d_and_a**: income-statement depreciation and amortisation (continuing ops). FY2018/FY2019 are low (~$0.5bn) because they are ex-Coles and pre-AASB16.
- **net_finance_costs**: income-statement finance costs, gross (FY2020+ = interest on lease liabilities + other finance costs). Interest revenue is in other income inside EBIT, so EBIT − finance costs = PBT.
- **lease_interest / lease_liabilities**: from FY2020 (AASB 16). Pre-FY2020 blank (operating leases off balance sheet; finance leases immaterial and not separately disclosed in the borrowings totals used).
- **npat_statutory**: profit attributable to members of the parent, including discontinued operations (e.g. FY2019 5,510 includes $2,264m post-tax Coles demerger gain).
- **operating_cash_flow**: net cash flows from operating activities (group total incl. discontinued ops).
- **capex**: gross payments for PP&E and intangibles; from FY2020 also mineral exploration and mine properties/development (FY2020 844+23; FY2021 843+22+31; FY2022 1,140 as restated in FY2023 AR (originally 802 + 338 mine development) + 4; FY2023 1,286+2; FY2024 1,076 as restated in FY2025 AR (1,047+29)). FY2026 includes Covalent lithium JV share.
- **dividends_paid**: equity dividends paid (cash flow statement). Capital returns excluded (FY2014 $585m, FY2015 $864m, FY2022 $2,267m, FY2026 $1,249m). FY2026 2,872 = ordinary 2,418 + 40c special; FY2019 includes $1.00 special dividend.
- **net_debt_excl_leases**: current + non-current interest-bearing loans and borrowings minus cash and cash equivalents. Company-reported net debt is higher because it deducts only cash at bank/on deposit and nets swap positions: FY2012 4,904; FY2013 5,259; FY2014 3,401; FY2015 6,209; FY2016 7,103; FY2017 4,809; FY2018 3,580; FY2019 2,500; FY2020 (85); FY2026 5,271 (FY2025 4,326).
- **undrawn_facilities**: "facilities unused at balance date" (FY2012–FY2019) / "unused (bank) financing facilities" (FY2020+). FY2012–FY2016 totals include unused commercial paper capacity (FY2012 243, FY2013 128, FY2014 60, FY2015 60, FY2016 60) and FY2013/14 include term loans; FY2020–21 figures are "total undrawn financing facilities".
- **shares_outstanding_m**: ordinary shares on issue at 30 June from five-year histories (FY2016 AR for FY2012–16, FY2021 AR for FY2017–21, FY2026 AR for FY2022–26). FY2012–13 include partially protected shares (WESN). Share consolidations accompanied the FY2014 and FY2015 capital returns.

## Restatements used (original → restated)
- FY2013 (Insurance discontinued, FY2014 AR): revenue 59,832 → 57,749; EBIT 3,658 → 3,453; D&A 1,071 → 1,033; finance costs 432 → 417.
- FY2014 (Air Liquide WA interest discontinued, FY2015 AR): EBIT 2,890 → 2,795 (underlying 3,566).
- FY2017 (BUKI and Curragh discontinued, FY2018 AR): revenue 68,444 → 64,913; EBIT 4,402 → 4,177; D&A 1,266 → 1,175; finance costs 264 → 248. **Not used in v2** (original FY2017 kept; see sourcing approach).
- FY2018 (Coles, Bengalla, KTAS, Quadrant discontinued, FY2019 AR): revenue 66,883 → 26,763; EBIT 4,061 (underlying 4,367) → 2,344 (underlying 2,650); D&A 1,198 → 521; finance costs 211 → 210.
- H1 FY2018 (HY2019 report comparatives, continuing ops excl. Coles, Bengalla, KTAS, Quadrant and — implicitly, as already discontinued in FY2018 — BUKI and Curragh): revenue 35,903 → 13,814; EBIT 1,113 → 1,196 (underlying 2,350 → 1,502); D&A 650 → 257; finance costs 114 → 107. Restated FY2018 − restated H1 FY2018 gives H2 FY2018 revenue 12,949, underlying EBIT 1,148.
- Capex reclassifications FY2020–FY2024 as above (mineral exploration / mine development folded in).

## Structural breaks (structural_break = 1, first non-comparable period)
- **FY2013 (FY)**: P&L ex-Insurance vs FY2012 incl. Insurance.
- **H1 FY2018**: P&L restated to continuing ops ex-Coles, Bengalla, KTAS, Quadrant, BUKI and Curragh (H1 revenue ~$13.8bn vs $34.9bn in H1 FY2017). Replaces the v1 FY2017 and FY2018 flags: with FY2017 now on its original basis, FY2015–FY2017 halves are mutually comparable and the ex-Coles/BUKI/Curragh step occurs at H1 FY2018. **Dec-2017 and Jun-2018 balance sheets and FY2018 cash flows still include Coles** – net debt/EBITDA for FY2018 halves mixes bases.
- **H1 FY2019**: Coles demerger (28 Nov 2018) plus Bengalla/KTAS/Quadrant sales – Dec-2018 balance sheet/equity step down; H1 FY2019 cash flows include ~5 months of Coles; NPAT includes ~$3.0bn post-tax gains.
- **H1 FY2020**: AASB 16 adoption (no restatement of comparatives); Catch and Kidman Resources acquisitions.
- **H2 FY2022**: API/Wesfarmers Health acquired 31 Mar 2022 (~3 months in H2 FY2022, first full half H1 FY2023). v1 flagged FY2023 as the first full year; at period level the first non-comparable period is H2 FY2022 (API revenue ~$1.24bn, ~6.5% of the half; acquisition debt on the Jun-2022 balance sheet).
- Not flagged (judged comparable): H1 FY2015 (P&L already ex-Insurance in both halves), H2 FY2016 / H1 FY2017 (Homebase/BUKI acquired Feb 2016, ~3% of revenue), H1 FY2022 ($2.3bn capital return – capital structure, not operations), FY2025–26 halves (Catch closure April 2025, Coregas sale June 2025, BPI wind-up H1 FY2026).

## Latest-year debt profile (FY2026 AR)
- Gross borrowings 5,646 (bank debt 2,696, capital markets debt 2,950), all non-current → nothing maturing within 12 months.
- Within 24 months: not disclosed numerically; note 17 bar chart shows ~A$0.75bn due FY28 (incl. A$650m 7-year SLB issued June 2021). Left null.
- ~42% of borrowings exposed to variable rates after swaps/economic hedges (FY2025: ~36%).
- Unused bank facilities 1,725; lease liabilities 7,070.

## Documents downloaded (data/sources/WES/)
- ar2012.pdf – https://www.wesfarmers.com.au/docs/default-source/reports/2012-annual-report.pdf
- ar2013.pdf – https://www.wesfarmers.com.au/docs/default-source/reports/2013-annual-report.pdf
- ar2014.pdf – https://www.wesfarmers.com.au/docs/default-source/default-document-library/2014-annual-report.pdf
- ar2015.pdf – https://www.wesfarmers.com.au/docs/default-source/reports/2015-annual-report.pdf
- ar2016.pdf – https://www.wesfarmers.com.au/docs/default-source/reports/2016-annual-report.pdf
- ar2017.pdf – https://www.wesfarmers.com.au/docs/default-source/default-document-library/2017-annual-report.pdf
- ar2018.pdf – https://www.wesfarmers.com.au/docs/default-source/reports/wes18-044-2018-annual-report.pdf
- ar2019.pdf – https://www.wesfarmers.com.au/docs/default-source/reports/wesfarmers-2019-annual-report.pdf
- ar2020.pdf – https://www.wesfarmers.com.au/docs/default-source/reports/annual-report-2020.pdf
- ar2021.pdf – https://www.wesfarmers.com.au/docs/default-source/reports/2021---wesfarmers-annual-report.pdf
- ar2022.pdf – https://www.wesfarmers.com.au/docs/default-source/2022-full-year-results/2022-annual-report.pdf
- ar2023.pdf – https://www.wesfarmers.com.au/docs/default-source/reports/2023-annual-report.pdf
- ar2024.pdf – https://www.wesfarmers.com.au/docs/default-source/reports/2024-wesfarmers-annual-report---interactive.pdf
- ar2025.pdf – https://www.wesfarmers.com.au/docs/default-source/asx-announcements/2025-annual-report-(including-appendix-4e)-20250827220023.pdf (Annual Report incl. Appendix 4E)
- ar2026.pdf – https://www.wesfarmers.com.au/docs/default-source/reports/wesfarmers-2026-annual-report.pdf
- hy2015.pdf – https://www.wesfarmers.com.au/docs/default-source/asx-announcements/2015-half-year-results-announcement.pdf (half-year to Dec-2014; includes Appendix 4D and half-year financial report)
- hy2016.pdf – https://www.wesfarmers.com.au/docs/default-source/asx-announcements/2016-half-year-report-(incorporating-appendix-4d).pdf
- hy2017.pdf – https://www.wesfarmers.com.au/docs/default-source/asx-announcements/2017-half-year-report-(incorporating-appendix-4d).pdf
- hy2018.pdf – https://www.wesfarmers.com.au/docs/default-source/asx-announcements/2018-half-year-report-(incorporating-appendix-4d).pdf
- hy2019.pdf – https://www.wesfarmers.com.au/docs/default-source/default-document-library/1-2019-half-year-report-(incorporating-appendix-4d).pdf
- hy2020.pdf – https://www.wesfarmers.com.au/docs/default-source/asx-announcements/2020-half-year-report-(including-appendix-4d).pdf
- hy2021.pdf – https://www.wesfarmers.com.au/docs/default-source/asx-announcements/2021-half-year-report-incorporating-appendix-4d.pdf
- hy2022.pdf – https://www.wesfarmers.com.au/docs/default-source/asx-announcements/2022-half-year-report-incorporating-appendix-4d.pdf
- hy2023.pdf – https://www.wesfarmers.com.au/docs/default-source/asx-announcements/2023-half-year-report-incorporating-appendix-4d.pdf
- hy2024.pdf – https://www.wesfarmers.com.au/docs/default-source/asx-announcements/2024-half-year-report-incorporating-appendix-4d-20240214211340.pdf
- hy2025.pdf – https://www.wesfarmers.com.au/docs/default-source/asx-announcements/2025-half-year-report-incorporating-appendix-4d-20250219211234.pdf
- hy2026.pdf – https://www.wesfarmers.com.au/docs/default-source/asx-announcements/2026-half-year-report-incorporating-appendix-4b.pdf (half-year to Dec-2025)
- `arYYYY.txt` / `hyYYYY.txt` = `pdftotext -layout` extractions used for parsing (hyYYYY = half-year report released in calendar YYYY, i.e. H1 of fiscal YYYY).

## Ambiguities
- FY2012 revenue/EBIT include the Insurance division (revenue includes premiums; EBIT is after insurance claims). Kept as reported because no later restated FY2012 series exists.
- FY2016 underlying EBIT (3,607) includes BUKI/Curragh (FY2017 report did not restate FY2016 for them); so do all FY2015–FY2017 halves.
- H2 FY2018/H2 FY2019 flows are derived from restated FY minus restated H1; the H1 FY2019 cash flow still includes ~5 months of Coles while H2 FY2019 does not.
- Pre-FY2019 balance sheets and cash flows are conglomerate-wide incl. Coles; post-FY2019 group is much smaller – use the post-FY2020 segment for lease-adjusted leverage analysis.

## Lease cash flows (WES_leases.csv)
- Principal: financing-cash-flow "Repayment of lease liabilities" / "Principal component of lease payments" (total group). Interest: "Interest component of lease payments" (operating cash flows), shown separately only from FY2022 reports (FY2021 full-year comparative = 226).
- Interest blank for H1/H2 FY2020 and H1/H2 FY2021 (included in "Borrowing costs", not separately disclosed at half-year). H2 = FY − H1.

## v3 additions: KPIs, working capital, events, debt profile (WES_kpis.csv, WES_wc.csv, WES_events.csv, meta `debt_profile`)

**Sources.** HY reports `hy2015`–`hy2026`, annual reports `ar2012`–`ar2026` (all in `sources/WES/`). Page numbers are PDF pages. For AR prose, a non-layout `pdftotext` extract was used because the multi-column `.txt` extracts scramble sentences. Event dates not in the local filings come from Wesfarmers/ASX announcement URLs, which are cited in the `source` column.

**KPI definitions and breaks**
- `bunnings_revenue`: covers Bunnings Australia & NZ only, excluding BUKI/Homebase. H1 FY2015–16 is the "Home Improvement" division, which was Bunnings ANZ before Homebase was acquired in Feb 2016. H1 FY2017 uses the BANZ figure from the HY2018 five-year table, not the HY2017 Home Improvement figure of 6,995 (that one includes BUKI). From FY2019 the series is "Bunnings Group", which includes Beaumont Tiles (FY2022 onward) and Tool Kit Depot. FY2012–14 are FY rows from the AR2016/AR2018 five-year tables. H2 = FY − H1.
- `kmart_group_revenue` has several basis changes:
  - FY2015–18: the Department Stores division (Kmart + Target + KTAS).
  - FY2019: Kmart Group excluding KTAS.
  - FY2020–22: includes Catch (FY2020 from 12 Aug 2019).
  - FY2023 onward: excludes Catch.
  - Each fiscal year uses one basis for both halves.
  - FY2012–14 are not provided, because Kmart and Target were reported only separately and no combined figure was disclosed.
- `officeworks_revenue`: H1 FY2015 is the "Office Supplies" division.
- `bunnings_store_sales_growth_pct` / `bunnings_store_on_store_growth_pct`: total store sales growth and store-on-store growth. These exclude trade centres, Frame & Truss, Tool Kit Depot and Beaumont Tiles. In FY2021–23, store-on-store excludes months of COVID store closures.
- `kmart_comp_growth_pct`: Kmart stand-alone, retail-period basis, lay-by at deposit. Wesfarmers stopped reporting it separately once Target was folded into Kmart.
- `kmart_group_comp_growth_pct`: the Kmart + Target combined series reported from FY2025. H1 FY2022–24 come from the HY2026 five-year history.
- `officeworks_sales_growth_pct`: total sales growth. No comparable-store measure is disclosed.

**Gaps**
- Second-half growth rates are mostly not disclosed, so FY rows are given instead. H2 rows exist only where Wesfarmers stated a second-half figure:
  - Bunnings: FY2022 total store; FY2023 total and store-on-store.
  - Kmart: FY2024.
  - Kmart Group: FY2025, FY2026.
  - Officeworks: FY2022.
- Bunnings total store sales growth: FY2016 not stated as a number.
- Bunnings store-on-store growth: FY2014 and FY2015 not stated. FY2016 is ANZ only.
- Kmart comparable sales growth missing:
  - FY2012 was described only as "in line with last year".
  - FY2014–FY2017 FY figures were not found in the ARs. The H1 figures exist.
  - FY2019 was described as "flat", which was not converted to 0.
  - FY2025 onward: only the Kmart Group series exists.
- H1 FY2018 Kmart comp: 5.8 per the HY2018/HY2019 half tables. The HY2019 five-year table prints 5.4 for that column, which is the FY2018 figure; the half-table value was used.
- Officeworks growth: FY2015–21 H2/FY not collected.
- Store counts were not collected.
- WC: complete for all 27 periods. The June 2018 balance sheet still includes Coles, which was demerged in Nov 2018.

**Events**
- Dividend-cut magnitudes are DPS changes against the prior corresponding period. The FY2019 cuts reflect the Coles demerger.
- The S&P outlook revision to stable in Sep 2017 uses the AR2017 release date (19 Sep 2017); the exact day of the S&P action is not disclosed.
- Not captured:
  - capital returns and special dividends (2014 capital management, Dec 2025 capital management distribution);
  - small acquisitions (Catch, Kidman, InstantScripts, SILK);
  - Catch impairments and restructuring (below materiality);
  - guidance changes.
- No equity raises 2011–2026.
- No covenant events disclosed.

**Debt profile**
- Only coarse maturity buckets are disclosed (FY2027 nil; 1–5 years $3,450m; over 5 years $2,515m), undiscounted, before swaps. The chart in the AR has no data labels.
- `committed_facilities_total` = borrowings + unused bank facilities. This is derived.
- Fixed share 0.58 = fixed capital-markets debt plus fixed bank debt over total borrowings after swaps (AR2026 p.172; about 42% floating).
- Currency mix and covenants are not disclosed.

## Cost structure (contract v4)

File: `WES_costs.csv`, one FY row for FY2012–FY2026 (`period_end` 30 June). A$m. Each value is the current-year column of that year's annual report (`sources/WES/arYYYY.pdf`), continuing operations as reported in that report. PDF pages are in `source`. FY2016 and FY2018 PDFs are two-page spreads, so their page numbers are spread numbers.

**Statement used.** Wesfarmers presents its income statement **by nature**, so every line comes from the same statement, with note 2 (Expenses) for breakdowns:
- `materials` = "Raw materials and inventory".
- `employee` = "Employee benefits expense".
- `occupancy` = "Occupancy-related expenses": rent plus outgoings before AASB 16; from FY2020, short-term, low-value and contingent rent plus outgoings.
- `d_and_a` = "Depreciation and amortisation", including right-of-use depreciation from FY2020.
- `total_expenses` = the "Total expenses" subtotal (FY2012: the unlabelled expenses subtotal) less "Impairment expenses", less any significant items with a reported pre-tax amount. Freight, net insurance claims (FY2012–FY2013) and other expenses stay in the total as "other". Other income (including gains on disposal) and finance costs are outside the total.

**Significant items excluded from the total.** None of these is allocated to a line in the filing, so the lines are unadjusted:
- FY2014: $94m Coles Liquor restructuring provision (non-trading item).
- FY2016: $145m Target restructuring costs/provisions.
- FY2020: $110m Kmart Group restructuring.
- FY2021: $59m Kmart Group restructuring.
- FY2025: $51m Catch wind-down. Any part of this booked in impairment expenses cannot be identified.

Impairment significant items (e.g. FY2014 Target goodwill $677m; FY2016 Target/Curragh; FY2018 Target $306m; FY2020 Kmart Group $525m and Industrial & Safety $310m) sit in the impairment line and are excluded with it. Catch restructuring in FY2023 ($40m) and FY2024 ($23m) was not treated as a significant item by the company and is retained.

**Scope by year**
- FY2012–FY2013 include the Insurance division, as reported in those years.
- FY2014 onward exclude Insurance.
- FY2017 includes BUKI and Curragh.
- FY2018 excludes BUKI but still includes Coles.
- FY2019 onward exclude Coles (demerged November 2018) and the divested resources businesses. The expense base therefore falls from $62.8bn to $25.4bn in FY2019.

The shares move less than 10 pp at the demerger: materials 72.8% → 67.8%, employee 14.9% → 17.8%. In FY2020 AASB 16 moves occupancy from 6.0% to 1.6% and D&A from 2.1% to 5.5%.

**Blanks:** none. **Share jumps > 10 pp:** none.

### Contracted services (v4.1)

- `contracted` = the "Freight and other related expenses" line of the by-nature income statement. This is the same statement and page as the other lines, so no new pages are needed. It is filled for every year FY2012–FY2026, and the line is separate from "Raw materials and inventory".
- Current-year values (A$m): FY2012 946, FY2013 1,021, FY2014 1,032, FY2015 1,019, FY2016 1,078, FY2017 1,096, FY2018 757, FY2019 381, FY2020 435, FY2021 540, FY2022 668, FY2023 704, FY2024 687, FY2025 759, FY2026 787.
- No significant item is allocated to this line, so no adjustments are needed.
- Share of total: 1.7% in FY2012, 1.2% in FY2018, 1.5% in FY2019 (after the Coles demerger) and 1.8% in FY2026. No jumps above 10 pp.
