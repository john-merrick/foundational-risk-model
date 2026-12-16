# WOW (Woolworths Group Limited) – fundamentals notes

Coverage: FY rows FY2012–FY2014; H1/H2 rows FY2015–FY2026 (latest reported period = H2 FY2026, year ended 28 June 2026; H1 FY2027 is not reported until Feb 2027). A$ millions, no currency conversion. Financial year ends on the last Sunday in June (52/53 weeks): FY2013, FY2019 and FY2024 are 53-week years. H1 is 27 weeks and includes Christmas; H2 is 25 weeks (26 in 53-week years), so H1 > H2 is structural.

## Access note
woolworthsgroup.com.au is in a cyber-incident failover mode (Dec 2026), so no PDFs could be fetched from it directly. Documents came from the ASX announcements platform (announcements.asx.com.au) and, for a few FY2015–FY2018 items, from Wayback Machine captures of the original woolworthsgroup.com.au URLs. Several Wayback captures of annual reports were truncated; those were replaced by the ASX copies.

## Sourcing approach (vintage rule)
- Each fiscal year comes from the **following year's reports**, i.e. the latest restatement:
  - H1 from the comparatives in the next 1H Appendix 4D / Half-Year Financial Report, including its prior-half balance-sheet column, which Woolworths presents from FY2016 onward.
  - FY from the comparatives in the next annual report.
  - H2 flows = FY − H1 on that same basis. H2 balance-sheet items = the FY balance sheet.
- Exceptions:
  - **FY2012–FY2014 (FY rows)**:
    - FY2012 is from the FY2013 AR comparatives (restated to exclude Dick Smith, which was sold in FY2013).
    - FY2013 is from the FY2014 AR comparatives.
    - FY2014 is from the FY2015 AR comparatives.
    - EBITDA, D&A and EBIT before significant items for all three years come from the FY2014 AR five-year summary.
  - **FY2015**: uses the originally reported basis, which includes Home Improvement (Masters) and Petrol. It comes from the 1H FY2015 Half Year Financial Report and the FY2015 AR.
    - The restated H1 FY2015 ex-Home Improvement exists only in five-year summaries without a statutory P&L.
    - The original basis keeps FY2015 comparable with FY2014 and with its own balance sheet.
    - For reference, the restated ex-Home Improvement figures are:
      - H1 FY2015: sales 31,443 / EBITDA 2,729.3 / D&A 496.9 / EBIT 2,232.4 (1H FY2017 4D five-year summary).
      - FY2015: EBITDA 4,947.9 / D&A 974.8 / EBIT 3,973 (FY2017 AR / FY2019 five-year summaries).
  - **FY2020**: uses the originally reported basis, which **includes Endeavour Drinks and Hotels**. It comes from the 1H FY2020 4D and the FY2020 AR.
    - The FY2021 reports restate FY2020 to continuing operations ex-Endeavour. For the half year, however, only revenue (26,716) and EBIT before significant items (1,331) were published, both in segment tables. Restated H1 statutory EBIT, finance costs and lease interest were never published.
    - The original basis also matches the FY2020 balance sheet, which includes Endeavour's assets and lease liabilities.
    - Restated FY2020 continuing operations ex-Endeavour (FY2021 AR): revenue 53,080, EBITDA 4,453, D&A 1,968, EBIT before significant items 2,485, statutory EBIT 2,026, finance costs 671, lease interest 529.
    - Derived H1 FY2020 ex-Endeavour (1H FY2021 4D segment note): revenue 26,716, EBIT before significant items 1,331, D&A ≈ 1,003 (1,248 less Endeavour Drinks 127 and Hotels 118).
  - **FY2026**: comes from the FY2026 reports (1H FY2026 4D and FY2026 AR).
- Share counts come from each period's own report (fully paid ordinary shares note). Undrawn facilities come from the year's own annual report (FY2017 from the FY2017 AR note 4.7 table).

## Definitions
- **revenue**: income-statement revenue from continuing operations, i.e. revenue from the sale of goods and services **including other operating revenue**.
  - FY2012–FY2017 vintages: "Total (operating) revenue" = sale of goods + other operating revenue.
  - From the FY2019 reports onward, other operating revenue is included in "Revenue from the sale of goods and services" (later just "Revenue").
  - Excludes "other revenue"/"other income" (rental income, sundry) and finance income, both of which sit inside EBIT.
  - The FY2017 figures (FY2018 vintage) present agency sales net (55,034 vs 55,668.6 originally). FY2016 is still gross, so FY2017/FY2016 revenue growth is understated by about 1%.
- **ebit_underlying**: Woolworths' "EBIT before significant items", continuing operations.
  - Significant items by year:
    - FY2013: 58.6 at EBIT level, plus US 144A bond redemption costs in finance costs.
    - FY2015: 426.0 (General Merchandise transformation, business transformation, redundancy and property portfolio review, including the $88.7m accelerated depreciation). H1 had 148.2 (General Merchandise transformation provision); the remaining 277.8 fell in H2.
    - FY2016: 951.1 at continuing level (operating model changes, store network optimisation, BIG W impairment), all in H2. The Home Improvement impairment of 3,249.5 in H1 sits in discontinued operations.
    - FY2019: 371 (BIG W network review), in H2.
    - FY2020: 591. H1 had 131 (salaried team remediation 80, Endeavour transformation 51).
    - FY2021: +59 (Quantium gain, transaction costs, Metro impairment, supply chain), in H2.
    - FY2022: H1 −145 (pay remediation 123, demerger share-based payments 46, trust share gain +24); FY +1 at continuing EBIT level. The $6,387m demerger gain is in discontinued operations.
    - FY2023: 117. H1 had 76.
    - FY2024: 1,607. H1 had 1,714 (NZ Food impairment 1,505, Endeavour significant influence loss 209), partly offset in H2 by the put-option revaluation gain.
    - FY2025: 569, in H2.
    - FY2026: 698 at EBIT, all in H1 (payroll remediation 710, other +12); total before tax is 718 including about 20 in finance costs.
  - In all other periods, statutory equals underlying at the continuing EBIT level.
- **ebitda_underlying**: company-reported EBITDA before significant items.
  - Sources: OFR tables, five-year summaries and segment notes. From FY2024 it is labelled "EBIT before depreciation, amortisation and significant items".
  - `ebitda_underlying − d_and_a = ebit_underlying` holds exactly in every row; there are no mismatches.
- **d_and_a**: depreciation and amortisation consistent with EBITDA.
  - FY2015 excludes $88.7m accelerated depreciation in significant items.
  - From FY2023, the segment-note total includes D&A recognised in cost of sales (e.g. H1 FY2026 1,546 = 1,338 expense + 208 in cost of sales). Earlier-year totals are also OFR/segment totals.
- **ebit_statutory**: income-statement EBIT (continuing operations), after significant items. Examples: H1 FY2024 −22 (NZ impairment); FY2016 1,494.9.
- **net_finance_costs**: income-statement net financing/finance costs, net of interest income.
  - FY2012–FY2017 include Woolworths Notes (hybrid) interest. The Notes were redeemed during H1 FY2017; the five-year summaries show no Notes interest after FY2017.
  - From FY2020 they include interest on lease liabilities.
  - FY2013 (379.8) includes about 82 of US 144A bond redemption costs. The before-significant-items figure is 297.5.
- **lease_interest**: "Interest expense – leases" / "interest on leases" from the finance-cost note, FY2020 onward. FY2020 includes Endeavour.
- **npat_statutory**: profit attributable to equity holders of the parent, **including discontinued operations**.
  - FY2016: −1,234.8 (Home Improvement exit).
  - FY2019: 2,692, including the Petrol sale gain.
  - H1 FY2022: 7,063, including the $6,387m Endeavour demerger gain.
  - FY2024: 108 (NZ impairment).
- **operating_cash_flow**: net cash provided by operating activities (group, including discontinued operations). Restated figures used:
  - FY2018: 2,994 per the FY2019 AR (2,930 originally).
  - H1 FY2025: 1,945 per the 1H FY2026 4D, after reclassifying $46m of lease interest to lease principal (1,899 originally).
- **capex**: payments for property, plant and equipment (including property development) and intangible assets; excludes business acquisitions. FY2014 uses the FY2015 AR restated cash flow.
- **dividends_paid**: cash dividends paid to Woolworths shareholders (cash flow statement, net of DRP). Excluded:
  - off-market buy-backs: FY2019 $1,701m (May 2019) and H1 FY2022 $2,000m (Oct 2021), including their dividend components;
  - dividends paid to non-controlling interests.
- **net_debt_excl_leases**: current + non-current borrowings minus cash and cash equivalents.
  - This equals Woolworths' "cash and borrowings" line (e.g. H1 FY2019 1,253; H1 FY2021 491; FY2020 and FY2021 both 1,863).
  - Company "net debt" additionally includes debt-hedging derivatives: FY2026 3,753 vs 3,664 here; FY2025 4,115 vs 4,236.
- **lease_liabilities**: current + non-current lease liabilities from FY2020 (AASB 16). Blank before.
  - FY2020 (14,728) includes Endeavour's hotel and liquor leases. The FY2020 profit announcement and AR summary table misprinted this as 14,278; the 11 Sep 2020 ASX correction confirms 14,728.
- **undrawn_facilities**: committed bank loan facilities unused at balance date.
  - FY2012–FY2017 come from the financing-arrangements note tables (bank loan facilities only; overdrafts of $30–42m excluded). FY2018+ use "total undrawn committed facilities".
  - H1 values are blank except H1 FY2015 (2,400, from the "$2.4 billion" commentary in the half-year report, rounded).
- **shares_outstanding_m**: fully paid ordinary shares on issue at period end, including shares held in trust.

## Restatements used (original → restated)
- H1 FY2016: Petrol and Home Improvement reclassified to discontinued (1H FY2017 4D). Total revenue 32,085.6 → 28,417.8; EBIT −1,792.9 → 1,522.8 (continuing).
- FY2016: Petrol reclassified (FY2017 AR). EBITDA restated to 3,431.3, EBIT before significant items 2,446.0.
- H1 FY2017: agency net presentation in the 1H FY2018 4D comparatives; revenue 29,163.4 → 28,831. NPAT attributable 725.3 → 704: after the April 2017 Lowe's arbitration award, the $21m discontinued-operations loss previously attributed to non-controlling interests was re-presented to equity holders (1H FY2018 4D discontinued-operations note 3).
- FY2017: agency net presentation (FY2018 AR). Revenue 55,668.6 → 55,034.
- FY2018: other operating revenue folded into sales (FY2019 AR). Revenue 56,965 → 56,944; OCF 2,930 → 2,994.
- H1 FY2018: revenue 29,925 → 29,907 (1H FY2019 4D).
- FY2019: salaried team remediation (FY2020 AR / 1H FY2020 4D).
  - H1 EBIT 1,445 → 1,419; H1 NPAT 979 → 961; H1 equity 11,264 → 11,062.
  - FY EBIT before significant items 2,724 → 2,722; statutory 2,353 → 2,351; NPAT 2,693 → 2,692; equity 10,669 → 10,484.
  - As a result, derived H2 FY2019 EBIT (1,303) is about 24 higher than on the original basis.
- FY2021: Endeavour Group discontinued (FY2022 vintage).
  - H1 FY2021: revenue 35,845 → 29,535; EBIT 2,092 → 1,554; D&A 1,323 → 1,056; finance costs 412 → 331.
  - FY2021 revenue: 55,694 in the FY2021 AR → 55,733 in the FY2022 AR (Australian B2B re-presentation).
- FY2023: distribution-centre costs moved from CODB to gross profit and Woolworths at Work moved to Australian Food (announced 10 Aug 2023). No EBIT impact.
- H1 FY2024: segment restatements (1H FY2025 4D), totals unchanged.
- H1 FY2025: W Living / Australian Food segment changes and OCF reclassification (1H FY2026 4D).

## Structural breaks (structural_break = 1)
- **FY2016 H1**:
  - Home Improvement and Petrol are excluded from the P&L. FY2015 rows include both (FY2015 petrol sales ≈5.6bn, Home Improvement ≈1.9bn sales with an EBIT loss of ≈0.2bn).
  - The H1 NPAT includes the Masters impairment.
  - The Home Improvement exit was completed in FY2017–FY2018 and the Petrol sale in April 2019. Both stay out of the P&L throughout FY2016–FY2019 but remain in balance sheets and cash flows until disposal.
- **FY2020 H1**: AASB 16 (modified retrospective, no restatement of FY2019).
- **FY2021 H1**: Endeavour Drinks and Hotels excluded from the P&L. FY2020 rows include them.
- **FY2022 H1**:
  - The Endeavour demerger was implemented 1 July 2021, so the balance sheet and cash flows exclude Endeavour from here on.
  - The demerger gain is in NPAT.
  - Other events in the half: the $2bn buy-back and the PFD acquisition.
- Not flagged (judged comparable), with reasons:
  - FY2013: 53 weeks; SCA Property Group demerger of shopping-centre assets in Dec 2012, with negligible P&L effect.
  - FY2017: EziBuy sold June 2017 (in "Other"); agency re-presentation is revenue-only.
  - FY2019 and FY2024: 53 weeks. FY2024 also has the NZ impairment and Petstock acquisition (about 1–2% of revenue).
  - FY2023–FY2026: segment re-presentations only.

## Quality checks performed
- CSV parses with the exact v2 header. 27 rows: FY2012–FY2014 `FY`; FY2015–FY2026 `H1` + `H2`; every row has a source.
- `ebitda_underlying − d_and_a − ebit_underlying = 0` in all rows.
- H1 + H2 = reported FY for every flow item by construction. The H1 and FY of each year come from the same vintage and basis.
- Seasonality: H1 revenue > H2 revenue every year, and H1 EBIT > H2 EBIT every year. BIG W is profitable mainly in H1.

## Documents (data/sources/WOW/; .txt = pdftotext -layout extraction)
ASX announcements platform:
- ar2013.pdf – FY2013 Annual Report – https://announcements.asx.com.au/asxpdf/20130927/pdf/42jnlfh700y1zr.pdf
- ar2014.pdf – https://announcements.asx.com.au/asxpdf/20140922/pdf/42scj0nszw1lc0.pdf
- ar2015.pdf – https://announcements.asx.com.au/asxpdf/20150911/pdf/43184gp45jl059.pdf
- ar2018.pdf – https://announcements.asx.com.au/asxpdf/20180820/pdf/43xg7r9n1jcrxh.pdf
- ar2019.pdf – https://announcements.asx.com.au/asxpdf/20190829/pdf/447zlz9gr2dl58.pdf
- ar2020.pdf – https://announcements.asx.com.au/asxpdf/20200827/pdf/44lz1whghh3n2j.pdf
- ar2021.pdf – https://announcements.asx.com.au/asxpdf/20210826/pdf/44zr8nzjjpzzzz.pdf
- ar2022.pdf – https://announcements.asx.com.au/asxpdf/20220825/pdf/45d7yz2bkp8myp.pdf
- ar2023.pdf – https://announcements.asx.com.au/asxpdf/20230823/pdf/05sy13nfnjncx2.pdf
- ar2024.pdf – https://announcements.asx.com.au/asxpdf/20240828/pdf/0674dp9pljntx1.pdf
- ar2025.pdf – https://announcements.asx.com.au/asxpdf/20250827/pdf/06ndfrjp1s1gn0.pdf
- ar2026.pdf – https://announcements.asx.com.au/asxpdf/20260826/pdf/07373b6rz18h2x.pdf
- h15_fr.pdf – 1H FY2015 Half Year Financial Report – https://announcements.asx.com.au/asxpdf/20150227/pdf/42wxtqd8jb0m3r.pdf
- h19_4d.pdf – https://announcements.asx.com.au/asxpdf/20190220/pdf/442rnz4r0d2xbb.pdf
- h20_4d.pdf – https://announcements.asx.com.au/asxpdf/20200226/pdf/44fg8gd73ytsmx.pdf
- h21_4d.pdf – https://announcements.asx.com.au/asxpdf/20210224/pdf/44szkzgphyzzpr.pdf
- h22_4d.pdf – https://announcements.asx.com.au/asxpdf/20220223/pdf/4568f1zjb9r79f.pdf
- h23_4d.pdf – https://announcements.asx.com.au/asxpdf/20230222/pdf/45lvt2s75b6gdv.pdf
- h24_4d.pdf – https://announcements.asx.com.au/asxpdf/20240221/pdf/060lzyvl5n1pgx.pdf
- h25_4d.pdf – https://announcements.asx.com.au/asxpdf/20250226/pdf/06fynss2c9cd74.pdf
- h26_4d.pdf – https://announcements.asx.com.au/asxpdf/20260225/pdf/06wqkgb87m06w2.pdf
- Results announcements (cross-checks): fy19_ann, fy20_ann, fy21_ann, fy22_ann, fy23_ann, fy24_ann, fy25_ann, fy26_ann, h19_ann … h26_ann, fy15_4e, fy16_4e.
  - The URLs are in the same announcements.asx.com.au/asxpdf/ tree, e.g. fy26_ann https://announcements.asx.com.au/asxpdf/20260826/pdf/07373jqxb0dm0p.pdf and h26_ann https://announcements.asx.com.au/asxpdf/20260225/pdf/06wqlgwmdtnk12.pdf.
- Corrections: fy20_corr.pdf (lease-liability transposition, 11 Sep 2020), h23_corr.pdf (H1 FY2023 EPS/share-count correction, no impact on data used), fy23_repchg.pdf (10 Aug 2023 reporting changes).

Wayback Machine captures (web.archive.org/web/<timestamp>id_/<url>) of woolworthsgroup.com.au:
- ar2016.pdf – https://www.woolworthsgroup.com.au/content/dam/wwg/investors/reports/2016/185865_annual-report-2016.pdf
- ar2017.pdf – https://www.woolworthsgroup.com.au/content/dam/wwg/investors/reports/2017/188795_annual-report-2017.pdf
- h16_4d.pdf – …/investors/investor-news/2016/2016.02.26 HY16 Appendix 4D.pdf
- h17_4d.pdf – …/investors/investor-news/2017/2017.02.22 HY17 Appendix 4D and Half-Year Financial Report.pdf
- h18_4d.pdf – …/investors/investor-news/2018/2018.02.23 Appendix 4D and 2018 Half-Year Financial Report.pdf
- Half-year and FY profit announcements 2015–2018 (h15_ann, h16_ann, h17_ann, h18_ann, fy15_ann, fy16_ann, fy17_ann, fy18_ann) under …/investors/investor-news/ and …/investors/reports/.
- Five-year summaries (cross-checks; restated multi-period tables) under …/investors/five-year-summary/:
  - fys_h2019, fys_h2020, fys_h2021, fys_h2023 (half-year);
  - fys_f2018, fys_f2019, fys_f2021, fys_f2024 (full-year).

## Lease cash flows (WOW_leases.csv)
- Principal: "Repayment of (principal component of) lease liabilities"; interest: "Interest paid – leases", from the 4D/results-announcement cash flow. Total-group cash flows (FY2020–FY2021 include Endeavour Group, unlike the restated continuing-ops P&L in the main file).
- 1H F20/F21 principal includes $54m/$50m prepaid lease interest recognised against the liability (per 4D footnote).
- 1H F25 uses originally reported 674/356 to match the unrestated F25 full year (1H F26 restated 1H F25 to 720/310). H2 = FY − H1; H2 lease interest paid is lower than H1 due to rent payment timing.

## v3 additions: KPIs, working capital, events, debt profile (WOW_kpis.csv, WOW_wc.csv, WOW_events.csv, meta `debt_profile`)

**Sources**
- Profit announcements: `h15_ann`…`h26_ann` and `fy15_ann`…`fy26_ann`.
- Half-year reports: `h*_4d` and `h15_fr`.
- Annual reports: `ar2013`–`ar2026`.
- Five-year summary: `fys_f2024`.
- The HY16 announcement text extract is unreadable, so its page was taken from a `pdftotext` re-extract of `h16_ann.pdf`.

**KPI definitions and breaks**
- `aus_food_sales` has three bases:
  - FY2012–FY2015: "Australian Food and Liquor" (FY2013 is 53 weeks).
  - FY2016 onward: "Australian Food", which excludes liquor. H1 FY2016 is the restated figure (18,195) shown as the comparative in the HY17 announcement.
  - FY2023 onward: includes Woolworths at Work. H1 FY2023 uses the restated 24,560 from the HY24 comparative; the original was 24,385.
- H2 = FY − H1, with both taken from the same reporting year's basis.
- Half years are 27 weeks (H1) versus 25–26 weeks (H2). FY2019 and FY2024 are 53-week years.
- `aus_food_comp_sales_pct`:
  - FY2013–H1 FY2016: Australian Food and Liquor.
  - FY2016 FY to FY2022: Australian Food (supermarkets).
  - FY2023 onward: Woolworths Food Retail (stores + eCom).
  - FY2012 not found.
  - H1 FY2016 (−0.8) is on the Food and Liquor basis, while FY2016 (−1.3) is Food only.
- `aus_food_comp_transactions_pct`, `aus_food_items_per_basket_pct` and `aus_food_avg_item_price_pct` (change in average prices including tobacco) are filled only where a half-year or full-year figure appears in the text.
- `aus_food_ebit_margin`: Australian Food "EBIT to sales". FY2021 and FY2022 use the restated values from the F24 five-year summary. FY2012–FY2016 are not collected; the segment then included liquor/petrol.

**Gaps (main)**
- From FY2016 Woolworths reports comparable sales, transactions, items per basket and average prices quarterly. Quarters cannot be aggregated into halves, so they were not used.
- As a result there are no comparable-sales figures for H2 FY2024 or for FY2025 and FY2026 (H1, H2 and FY). The values exist only by quarter in the sources:
  - They can be read from the operating-metrics tables, e.g. fy25_ann p.10, h26_ann p.7, fy26_ann p.6.
- Transactions: only H1 FY2018, FY2018, FY2019, FY2020 and H1 FY2021.
- Items per basket: only FY2019, FY2020 and H1 FY2021.
- Average prices: FY2015–H1 FY2022 where stated.
- WC: complete for all 27 periods. Current trade and other receivables are used; non-current receivables are excluded.

**Events**
- Rating actions:
  - S&P A- → BBB+ on 28 Aug 2015, then BBB+ → BBB on 4 May 2016.
  - Moody's → Baa2 on 1 Mar 2016.
  - The June 2015 negative outlooks are dated 28 Aug 2015, the first company disclosure.
  - Moody's earlier A3 → Baa1 step (2015) is not recorded: date not found.
- No equity raises 2011–2026.
- Not captured: guidance downgrades and smaller divestments (EziBuy, Summergate, MyDeal closure).
- Woolworths gives no magnitude for the Endeavour demerger beyond the $6,387m gain.

**Debt profile**
- The maturity buckets are undiscounted contractual cash flows of borrowings, including interest; face values are not disclosed.
- Fixed-rate share after hedging is not disclosed (null).
- `committed_facilities_total` = borrowings $5,161m + undrawn committed facilities $3,069m. This is derived.

## Cost structure (contract v4)

File: `WOW_costs.csv`, one FY row for FY2012–FY2026 (52/53-week years, `period_end` as in `WOW.csv`). A$m. Each value is the current-year column of that year's annual report (not later restatements), continuing operations. The PDF page for every line is in `source`.

**New document.** `ar2012.pdf` is the FY2012 Annual Report, fetched from ASX (https://announcements.asx.com.au/asxpdf/20120924/pdf/428xcsbzvrrnd1.pdf, cover letter 24 Sep 2012). `ar2012.txt` is its `pdftotext -layout` extraction. Before this, FY2012 was only available locally as FY2013 comparatives.

**Statements and notes used**
- Woolworths presents its income statement by function (cost of sales, branch, administration). The by-nature lines come from the expense notes:
  - FY2012–FY2014: note 2(c).
  - FY2015–FY2016: note 6.
  - FY2017–FY2022: notes 6.2.1 (employee), 4.8/4.9 or 3.3 (lease expense), and the segment note's continuing-operations D&A.
  - FY2023–FY2026: notes 2.3/2.4 (branch & administration expenses, employee benefits, D&A).
- `total_expenses` = cost of sales + branch expenses + administration expenses (+ the FY2026 "Other expenses" line, which is excluded as a significant item; see below). Other revenue/income and finance costs are outside the total.
- `materials` = cost of sales.
  - FY2023 onward, distribution-centre running costs were moved into cost of sales. The notes then disclose the employee benefits and D&A inside cost of sales (FY2023 $1,225m / $269m; FY2024 $1,257m / $326m; FY2025 $1,293m / $379m; FY2026 $1,336m / $414m).
  - Those amounts are subtracted from materials so they are not double counted with `employee` and `d_and_a`, which are group totals. This keeps materials on the pre-FY2023 goods-plus-freight basis. Materials share: 73.2% in FY2022, 74.2% in FY2023.
- `employee` = total employee benefits expense, all functions.
- `occupancy`:
  - FY2012–FY2019: operating lease rental expense (minimum + contingent).
  - FY2020–FY2022 (AASB 16): variable lease payments + short-term lease expense, from the lease note's profit-or-loss amounts.
  - FY2023–FY2026: the "Occupancy expenses" line of note 2.3.1, called "Occupancy (service) expenses" in FY2026. This line is broader (it includes outgoings), so occupancy steps up from 0.2% to 1.0% of total in FY2023. That is a definitional break, not a cost change.
- `d_and_a` = total D&A excluding impairment. From FY2020 it includes lease-asset depreciation.

**Exclusions (significant items removed from the total, and from lines where the filing allocates them)**
- FY2012: $139.7m PPE/goodwill impairments listed in note 2(c).
- FY2015: $425.9m.
  - $165.1m was in cost of sales, so materials is reduced by that amount.
  - $88.7m accelerated depreciation is removed from D&A.
  - The $43.0m redundancy cannot be separated from the employee expense.
- FY2016: $958.6m. $39.5m of it was in cost of sales and is removed from materials. It includes the $521.3m impairment.
- FY2019: $371m BIG W network review.
  - $16m was in cost of sales and is removed from materials.
  - The FY2019 minimum lease payments include BIG W exit lease costs. The filing does not quantify them, so occupancy is left as reported.
- FY2020: $591m. Of this, $185m salaried-team remediation is removed from employee expense, as stated in note 6.2.1.
- FY2021: net significant-item gain of $59m inside branch/admin ($221m Quantium gain less $162m costs) is added back to the total.
- FY2022: net gain of $1m is added back to the total. The $46m demerger share-based payments are removed from employee expense. The $165m payroll remediation is not stated to be in employee expense, so it is retained.
- FY2023: $117m in total.
  - $28m was in cost of sales and is removed from materials.
  - The $61m payroll remediation is not allocated to the employee line, so employee is unadjusted.
- FY2024: $1,607m in branch/admin.
- FY2025: $569m. $153m is removed from employee expense (note 2.3.2 footnote).
- FY2026: the $698m "Other expenses" line is excluded. The $710m payroll remediation is removed from employee expense (note 2.3.2).

**Scope changes**
- Continuing operations exclude Dick Smith (FY2012), Home Improvement (FY2016), Petrol (FY2017–FY2018), and Endeavour Group (from FY2021, demerged). FY2020 still includes Endeavour.
- Because each year uses its own report, `total_expenses` in some years differs from the restated revenue base in `WOW.csv`. Examples: FY2012 total revenue in the FY2012 AR was $55,268.7m, against $54,916m restated in `WOW.csv`; FY2017 excludes Petrol.

**Blanks:** none.

**Share jumps > 10 pp:** none. The largest moves are AASB 16 in FY2020 (occupancy 3.9% → 0.2%, D&A 2.1% → 4.1%) and the FY2023 occupancy definition step (+0.8 pp).

### Contracted services (v4.1)

- `contracted` is filled for FY2023–FY2026 only. The source is the contract-labour line of note 2.3.1 (branch & administration expenses). This is the same note already used for occupancy, employee and D&A, so no new pages are needed.
  - FY2023: "Contract labour" $832m.
  - FY2024–FY2026: "Contract labour and consultancy fees" $825m, $759m and $711m. The consultancy fees cannot be separated, so the whole line is used.
- The line sits in branch/administration, outside cost of sales, so it does not overlap `materials`. From FY2024, significant items are shown as separate lines in note 2.3.1, so the contracted line is clean. In FY2023 the $89m of branch/admin significant items is not allocated by line, so contracted is unadjusted.
- Blank for FY2012–FY2022. Notes 2(c), 6 and 6.2.1/3.3 have no freight, distribution, transport or contractor line, and freight/distribution costs sit inside cost of sales.
- Share of total: 1.4% in FY2023 and 1.0% in FY2026. The series starts in FY2023 because that is when the line was first disclosed, not because costs changed.
