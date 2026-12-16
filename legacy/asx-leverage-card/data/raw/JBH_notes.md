# JBH (JB Hi-Fi Limited) – fundamentals notes

Coverage: half-years 1H FY2012 – 2H FY2026 (30 rows, H1 = six months to 31 December, H2 = six months to 30 June). Halves were easily available for FY2012–FY2014 so no FY rows are used. A$ millions, no currency conversion. The latest reported period is FY2026 (released Aug 2026); 1H FY2027 is not yet reported.

## Documents used (saved in `data/sources/JBH/`, text extracts alongside)
All from the JB Hi-Fi investor site https://investors.jbhifi.com.au/reports-and-presentations (PDFs hosted at `https://assets.ctfassets.net/xa93kvziwaye/...`):
- Half-year Appendix 4D / financial reports: `4D-2012.pdf` (1H FY12), `4D-2013.pdf`, `4D-2014-1.pdf`, `4D-2015.pdf`, `4D-2016.pdf`, `Appendix-4D-and-Financial-Report-2017-Half-Year.pdf`, `...2018-Half-Year.pdf`, `Appendix-4D_Dec18_FINAL.pdf`, `...2020-Half-Year.pdf`, `4D-HY21.pdf`, `Appendix-4D_Dec21.pdf`, `...2023-Half-Year.pdf` … `...2026-Half-Year.pdf`.
- Full-year Appendix 4E / annual financial reports: `4E-2012.pdf`, `4e-2013.pdf`, `4E-2014-1.pdf`, `4E-2015.pdf`, `4E-2016.pdf`, `4E-2017.pdf`, `Appendix-4E-and-Financial-Report-2018-Full-Year.pdf`, `4E_FY19.pdf`, `...2020-Full-Year.pdf`, `...2021-Full-Year.pdf`, `...2022-Full-Year.pdf`, `4E_140823.pdf` (FY23), `Appendix_4E_and_Financial_Rerport_2024_Full_Year.pdf`, `Appendix_4E_and_Financial_Report_2025_Full_Year.pdf`, `Appendix_4E_and_Financial_Report_2026_Full_Year.pdf`. Annual reports (2012, 2013, 2015, 2017, 2018, 2022, 2024, 2026 summary `1b049c41-....pdf`) kept for cross-checks.
- Results presentations (underlying reconciliations, 5-year histories): notably `Results-Presentation-2017-Half-Year-Results.pdf` (Appendix I), `FY17-Results-Presentation.pdf` (Appendix I + 5-year P&L), `Results-Presentation-HY20-Half-Year-Results.pdf` (statutory EBITDA, 5-half history).

## Sourcing approach
- Each H1 row uses the comparative column of the following year's half-year report (most recent restatement) except 1H FY2016 and 1H FY2026 (own reports). Each FY uses the comparative column of the following year's Appendix 4E (FY2016 and FY2026 from their own reports). Comparatives were checked against originals: only trivial differences (e.g. 1H FY2025 capex 38.7 → 38.9 and equity 1,620.4 → 1,620.2 restated in the 1H FY2026 report; FY2016 EBITDA shown as 262.7/D&A 41.5 in FY2017 4E segment note because a $0.6m impairment was reclassified — the company's own 5-year history keeps 262.1/40.9, which is used).
- **H2 flows = FY − H1** (JBH does not report second halves). Balance-sheet items for H2 are the 30 June balance sheet.
- FY2012–FY2016 reports are in $'000; values were rounded to $0.1m and H2 computed from the rounded FY and H1 values so that H1 + H2 = FY exactly for revenue and underlying EBIT.

## Definitions
- **revenue**: income-statement "Revenue" (= OFR "Total sales"). Excludes other income and interest revenue.
- **ebit_statutory**: JBH's EBIT = PBT + finance costs − interest revenue (segment/capital-management note definition, "EBIT excludes the effects of interest revenue, finance costs and income tax"). From FY2020 finance costs include interest on lease liabilities, so EBIT is before lease interest — no add-back needed.
- **ebit_underlying**: equal to statutory except:
  - 1H FY2017: 180.8 (statutory 165.5 + $14.1m TGG transaction fees + $1.2m implementation costs; 1H FY17 presentation Appendix I).
  - FY2017: 306.3 (statutory 268.2 + $22.4m TGG transaction/implementation costs + $15.8m NZ goodwill/asset impairment; FY2017 OFR). 2H FY2017 derived: 125.5 underlying, 102.7 statutory.
  - FY2020: 503.0 = statutory 483.3 + $19.7m pre-tax JB Hi-Fi NZ impairment (ROU assets $14.4m, fixed assets $5.3m; FY2020 4E note 6), recognised at 30 June 2020 (2H). JBH's own FY2020 "underlying" EBIT ($486.5m) also excluded AASB 16; it is not used, to keep the post-AASB 16 basis consistent with 1H FY2020 and later.
  - FY2025: 707.8 = statutory 694.1 + $13.7m ACCC penalty/costs (The Good Guys), recognised in 2H FY2025 (1H FY2025 4D only disclosed it as a contingent liability). 2H FY2025: 287.9 underlying / 274.2 statutory.
- **ebitda_underlying**: company EBITDA (segment note; "EBITDA further excludes depreciation, amortisation and impairment charges"). Adjusted for the same underlying items where they sit above EBITDA: 1H FY2017 203.9 (company 5-half history), FY2017 360.3 ("EBITDA pre-transaction and implementation costs"), FY2025 966.6 (952.9 + 13.7). FY2020 EBITDA 718.0 already excludes the NZ impairment. 1H FY2020 EBITDA 372.1 (statutory, post-AASB 16, HY20 presentation).
- **d_and_a**: EBITDA − EBIT ("depreciation and impairment" line), excluding the impairments treated as underlying adjustments (FY2017 53.9 excl. $15.8m; FY2020 215.0 = 234.7 − 19.7). Check `ebitda_underlying − d_and_a − ebit_underlying`: zero except ±0.1 rounding in FY2012 H2, FY2014 H2, FY2015 H1/H2, FY2016 H1/H2 ($'000 rounding) and FY2017 H2 (company-rounded underlying figures).
- **net_finance_costs**: finance costs (incl. lease interest from FY2020) − interest revenue. ebit_statutory − net_finance_costs = PBT.
- **lease_interest**: "interest on leases" (segment note / cash flow), from 1H FY2020; blank before AASB 16.
- **npat_statutory**: profit attributable to owners of JB Hi-Fi Limited (FY2013–FY2014 and FY2025–FY2026 exclude small non-controlling interests).
- **operating_cash_flow**: net cash inflow from operating activities. **capex**: payments for plant and equipment (no intangible/software payments reported). **dividends_paid**: dividends paid to owners (cash flow statement).
- **net_debt_excl_leases**: borrowings (bank loans, current + non-current, carrying amount; e&s asset finance $1.3m at Dec 2024) − cash and cash equivalents. Mostly net cash. Company "net debt" in presentations uses face value of term debt (e.g. Dec 2016 $299.0m vs 298.9 here).
- **lease_liabilities**: current + non-current lease liabilities (FY2020 onward).
- **undrawn_facilities**: 30 June only. FY2012–FY2020: "headroom in total borrowing facilities (excluding security indemnity guarantees)"; FY2021–FY2026: undrawn amount in OFR/borrowings note (FY2026: $270.0m of $270.0m).
- **total_equity**: total equity (incl. NCI where present). **shares_outstanding_m**: ordinary shares on issue at period end (share-capital notes); 31 Dec 2011 derived as 98,530,763 (30 Jun 2011) + 302,880 shares issued on option exercise in 1H FY2012 (1H FY2012 4D note 8).

## Structural breaks
- **1H FY2017 (flag = 1)**: The Good Guys acquired 28 Nov 2016 (~$870m; ~$395m entitlement offer plus acquisition debt). TGG contributes ~1 month to 1H FY2017, 7 months to FY2017, and a full year only from FY2018, so 2H FY2017, 1H FY2018 and 2H FY2018 are also not like-for-like with the prior-year halves. Shares 98.9m → 114.4m; net cash → net debt (peak $486m June 2017).
- **1H FY2020 (flag = 1)**: AASB 16 adopted 1 July 2019 (no restatement). EBITDA +$191m (FY2020 rent reversal), ROU depreciation +$175m, lease interest ~$25m p.a., lease liabilities ~$0.8bn recognised.
- **Not flagged**: e&s 75% acquisition (2 Sep 2024, 1H FY2025): ~$230m annual revenue (FY2026 segment revenue $273.1m, 2.5% of group) — immaterial. AASB 15/AASB 9 (1 July 2018): JBH reports no change to revenue-recognition timing. FY2022 $250m off-market buy-back (shares 114.9m → 109.3m) is a capital-structure change, not an operating break.

## Seasonality and plausibility
- 1H (Christmas) carries ~55–57% of revenue and ~60–75% of EBIT (e.g. FY2026: 1H EBIT 454.0 vs 2H 280.4). Covid inflated FY2021 1H and 2H FY2020.
- Operating cash flow is front-loaded: December payables for Christmas stock inflate 1H OCF and December cash; 2H OCF is negative in FY2012, FY2014–FY2018 and FY2022 (e.g. 2H FY2022 −222.8 after 1H 850.2). Use full-year or rolling measures for cash-flow leverage.
- Net debt peaked after the TGG acquisition (June 2017 $486m) and was repaid by June 2020; net cash since then.

## Gaps / ambiguities
- undrawn_facilities blank for all H1 rows (not disclosed in half-year reports).
- No other gaps. lease_interest/lease_liabilities blank before FY2020 by design (pre-AASB 16; no finance leases).

## Lease cash flows (JBH_leases.csv)
- Principal: financing "Payment of lease liabilities"; interest: operating "Interest on lease liabilities" (cash flow statement). FY2023 full year from FY2024 4E comparatives. H2 = FY − H1. All periods H1 FY2020–H2 FY2026 populated.

## v3 additions: KPIs, working capital, events, debt profile (JBH_kpis.csv, JBH_wc.csv, JBH_events.csv, meta `debt_profile`)

**Documents downloaded to sources/JBH/**
- From investors.jbhifi.com.au (ctfassets):
  - `HY19-Investor-Presentation.pdf`
  - `Results-Presentation-HY20-Half-Year-Results.pdf`
  - `Results-Presentation_HY22.pdf`
  - `Results-Presentation-2024-Half-Year-Results.pdf`
  - `Results-Presentation-2025-Half-Year-Results.pdf`
  - `Results_Presentation_2026_Half_Year_Results.pdf`
  - `Company-Announcement-2016-Half-Year-Results.pdf`
  - `Company-Announcement_HY22-Release-Buy-Back.pdf`
  - `Company-Annoucement-2020-Half-Year-Results.pdf`
  - `Acquisition-of-The-Good-Guys-Announcement_Sep16.pdf`
  - `2016-Macquarie-Australia-Presentation.pdf`
- Each has a `.txt` extract.

**KPI definitions and breaks**
- `jb_au_sales` and `good_guys_sales` are segment-note "revenue from external customers" from the 4D/4E reports. H2 = FY − H1.
- FY2012–16 use the "Australia" geographic segment (A$000, converted to A$m). It includes Clive Anthonys and JB Hi-Fi HOME and equals JB Aust on the FY2017 basis.
- The Good Guys was acquired on 28 Nov 2016, so H1 FY2017 covers about one month (28 Nov–31 Dec 2016).
- `jb_au_comp_sales_pct`: FY2012 halves are JB Hi-Fi branded stores in Australia; Clive Anthonys is excluded.
- `good_guys_comp_sales_pct`:
  - FY2017 covers 28 Nov 2016–30 Jun 2017 against the same period in FY2016, so it is not a full fiscal year.
  - H1 FY2018 compares with July–December 2016, which was pre-acquisition.
  - FY2018 is against FY2017 pro forma.

**Gaps**
- JB Australia comparable sales H1 FY2016: only the consolidated comp (+5.2%) was disclosed; FY2016 is an FY row.
- The Good Guys comparable sales H1 FY2017: only the December 2016 month was disclosed.
- H2 rates:
  - Stated for JB Australia in FY2012–15, FY2017 and FY2018.
  - Elsewhere the full-year figure is given as an FY row.
- Store counts and JB NZ / e&s KPIs were not collected.
- WC: complete for all 30 periods. Trade and other receivables are current. The change in the H1 FY2022 comparative presentation (receivables restated in Appendix 4D Dec 2021) is taken as reported in each period's own document.

**Events**
- Dividend cuts, measured as DPS against the prior corresponding period:
  - FY2012 final;
  - H1 FY2022 interim;
  - FY2023 final;
  - H1 FY2024 interim;
  - FY2024 final.
- The Good Guys acquisition (A$870m) was funded partly by a ~A$394m entitlement offer (13 Sep 2016).
- A$250m off-market buy-back (14 Feb 2022).
- JBH has no public credit rating, so there are no rating events.
- Not recorded:
  - impairments (none material);
  - the e&s acquisition (Aug 2024; judged small relative to the group);
  - CEO changes.

**Debt profile**
- Nil borrowings at 30 June 2026.
- A$270m undrawn facilities: $200m trade finance, $20m overdraft, $50m term facility expiring Dec 2027.
- Covenants are leverage and fixed charges cover; thresholds are not disclosed.

## Cost structure (contract v4)

File: `JBH_costs.csv`, one FY row for FY2012–FY2026 (`period_end` 30 June). A$m; FY2012–FY2016 statements are in $'000 and are converted. Each value is the current-year column of that year's Appendix 4E / financial report (files listed above; FY2023 = `4E_140823.pdf`). PDF pages are in `source`.

**Statements and notes used.** JB Hi-Fi presents its statement of profit or loss **by function**: cost of sales, sales & marketing, occupancy, administration, other. The by-nature lines come from the expenses note ("Profit before income tax includes the following specific expenses": note 5, or note 4 in FY2015 and note 6 from FY2021), plus the leases note 16 from FY2020.
- `total_expenses` = cost of sales + sales & marketing + occupancy + administration + other expenses (+ FY2017 acquisition costs, excluded below), less impairment of PPE, leasehold improvements, right-of-use assets and goodwill. Other income and finance costs are outside the total.
- `materials` = cost of sales (function-based; includes inventory shrinkage).
- `employee` = total employee benefits expense from the expenses note.
- `occupancy`:
  - FY2012–FY2019: rental expense relating to operating leases (minimum lease payments) from the expenses note.
  - FY2020 onward: "Property lease expense" (short-term, low-value and variable rent) from note 16(c).
  - The face-statement "Occupancy expenses" line is not used. It is a functional line that includes outgoings and, from FY2020, right-of-use depreciation, which would double count `d_and_a`.
- `d_and_a`, excluding impairment:
  - FY2012–FY2015: depreciation of plant & equipment and leasehold improvements, from the expenses note.
  - FY2016–FY2019: the expenses note no longer lists depreciation, so it comes from the PPE note / cash-flow reconciliation of the same report.
  - FY2020 onward: PPE depreciation plus right-of-use depreciation.

**Exclusions**
- Impairments removed from the total: FY2012 $1.0m; FY2013 $1.6m; FY2015 $1.1m; FY2016 $0.6m; FY2018 $0.7m; FY2019 $1.5m; FY2021 $7.6m; FY2022 $4.5m; FY2023 $1.9m; FY2024 $1.9m; FY2025 $3.3m; FY2026 $0.2m.
- FY2017: the separately presented $22.4m "Acquisition transaction and implementation expenses" (The Good Guys) and $15.8m NZ goodwill/PPE impairment.
- FY2020: $20.3m NZ impairment (PPE $5.9m, right-of-use $14.4m).

**Scope:** The Good Guys is consolidated from 28 November 2016, so the FY2017 total rises 43%. Shares are unchanged.

**Blanks:** none.

**Share jumps > 10 pp:** none. AASB 16 in FY2020 moves occupancy from 3.0% to 0.1% and D&A from 0.8% to 2.9%.

### Contracted services (v4.1)

- `contracted` is blank for every year FY2012–FY2026. The function-based statement and the "Profit before income tax includes the following specific expenses" note (note 5/6) only disclose finance costs, employee benefits, depreciation/impairment and lease amounts.
- No freight, delivery, distribution or contractor line is disclosed. Those costs sit in cost of sales (already in `materials`) or in sales & marketing, administration or other expenses.
