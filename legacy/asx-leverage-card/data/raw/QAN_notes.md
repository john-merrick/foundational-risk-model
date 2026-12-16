# QAN (Qantas Airways) — fundamentals notes

Coverage (contract v2): `FY` rows FY2012–FY2014; `H1` (six months to 31 December) and `H2` (six months to 30 June) rows FY2015–FY2026 (latest reported period = H2 FY2026, 30 June 2026). 27 rows. All amounts A$ millions (Qantas reports in AUD; no conversion needed). Shares in millions.

## Documents downloaded (`data/sources/QAN/`)
Base URL: `https://investor.qantas.com/FormBuilder/_Resource/_module/doLLG5ufYkCyEPjF1tpgyw/file/annual-reports/`

| File | URL suffix |
|---|---|
| QAN_AR_2012.pdf | 2012AnnualReport.pdf |
| QAN_AR_2013.pdf | 2013AnnualReport.pdf |
| QAN_AR_2014.pdf | 2014AnnualReport.pdf |
| QAN_AR_2015.pdf | 2015_qantas_annual_report.pdf |
| QAN_AR_2016.pdf | 2016AnnualReport.pdf |
| QAN_AR_2017.pdf | 2017AnnualReport.pdf |
| QAN_AR_2018.pdf | 2018-Annual-Report.pdf |
| QAN_AR_2019.pdf | 2019-Annual-Report-ASX.pdf |
| QAN_AR_2020.pdf | 2020-Annual-Report-ASX.pdf |
| QAN_AR_2021.pdf … QAN_AR_2026.pdf | 2021-Annual-Report.pdf … 2026-Annual-Report.pdf |

Interim reports (Appendix 4D + consolidated interim financial report), base `https://investor.qantas.com/FormBuilder/_Resource/_module/doLLG5ufYkCyEPjF1tpgyw/file/`. Note Qantas' legacy file names use the calendar year of the December balance date (e.g. `2014HYResults.pdf` = half-year to 31 Dec 2014 = 1H FY2015); our file names use the fiscal year.

| File | Half-year ended | URL suffix |
|---|---|---|
| QAN_HY_2015.pdf | 31 Dec 2014 | half-year-results/2014HYResults.pdf |
| QAN_HY_2016.pdf | 31 Dec 2015 | half-year-results/2016HYResults.pdf |
| QAN_HY_2017.pdf | 31 Dec 2016 | half-year-results/2017-1H17-Appendix4D-and-Consolidated-Interim-Financial-Report.pdf |
| QAN_HY_2018.pdf | 31 Dec 2017 | half-year-results/2018HYFinancialReport.pdf |
| QAN_HY_2019.pdf | 31 Dec 2018 | half-year-results/2019HYFinancialReport.pdf |
| QAN_HY_2020.pdf | 31 Dec 2019 | 2020HY/HY20-Interim-Financial-Report.pdf |
| QAN_HY_2021.pdf | 31 Dec 2020 | 2021HY/HY21-Interim-Financial-Report.pdf |
| QAN_HY_2022.pdf | 31 Dec 2021 | 2022HY/1H22-Appendix-4D.pdf |
| QAN_HY_2023.pdf | 31 Dec 2022 | 2023HY/1H23-Appendix-4D.pdf |
| QAN_HY_2024.pdf | 31 Dec 2023 | 2024HY/1H24-Appendix-4D.pdf |
| QAN_HY_2025.pdf | 31 Dec 2024 | 2025HY/QAN-1H25-Appendix-4D-and-Interim-Financial-Report.pdf |
| QAN_HY_2026.pdf | 31 Dec 2025 | `https://investor.qantas.com/DownloadFile.axd?file=/Report/ComNews/20260226/03061502.pdf` (ASX release 26 Feb 2026) |
| QAN_HY_2026_MediaRelease.pdf | 31 Dec 2025 | `https://investor.qantas.com/DownloadFile.axd?file=/Report/ComNews/20260226/03061508.pdf` (context only) |

`QAN_AR_YYYY.txt` / `QAN_HY_YYYY.txt` = `pdftotext -layout` extracts. Page references in the CSV `source` column are **PDF page numbers** (form-feed index of the extract), not printed folio numbers.

## Sourcing rule
- **FY rows (FY2012–FY2014) and FY totals used for H2 derivation**: fiscal year Y comes from the **comparative column of the FY(Y+1) Annual Report** (latest restatement) except FY2026 (FY2026 AR current year). Undrawn facilities for FY2014 and FY2017 come from the same-year AR (current column), and FY2012 total equity from the FY2014 AR restated opening balance sheet.
- **H1 flows** (six months to 31 Dec of year Y−1): comparative column of the **1H FY(Y+1) interim report** (latest restatement), except H1 FY2026 (1H FY2026 report current column). H1 and FY are therefore on the same restated basis in every year (AASB 15 for FY2018, AASB 16/IFRIC hedging for FY2019, IFRIC cloud computing for FY2021).
- **H2 flows = FY − H1** (Qantas does not report the second half directly); stated as "H2 flows derived FY−H1" in `source`.
- **H1 balance sheet** (31 Dec): current column of the same-year interim report (interim comparatives only show the prior 30 June), except total equity where a later interim restated it (31 Dec 2018: AASB16-restated 2,925 vs 3,359 reported; 31 Dec 2020: cloud-computing-restated 668 vs 759 reported, both from the next interim's statement of changes in equity). **H2 balance sheet** = 30 June, as in the FY rows of v1.

## Field definitions
- **revenue**: statutory "Revenue and other income" (= "Revenue" in the Group Underlying Income Statement every year). Consistent FY2012–FY2026.
- **ebit_underlying**: Qantas "Underlying EBIT" (Underlying PBT before net finance costs). Post-AASB16 lease interest is in net finance costs, so EBIT is before lease interest — no add-back needed.
- **ebitda_underlying**:
  - FY2019–FY2026: Qantas-reported consolidated "Underlying EBITDA" from the segment note (defined as underlying earnings before tax, D&A, net finance costs and impairment).
  - FY2012–FY2018: Qantas reported Underlying **EBITDAR** (pre-AASB16). Field is derived as Underlying EBIT + Underlying D&A, which equals EBITDAR less non-cancellable aircraft operating lease rentals (checked: e.g. FY2018 3,536 − 272 = 3,264; FY2016 3,436 − 461 = 2,975). Aircraft operating lease rentals are therefore **expensed above EBITDA pre-FY2019**.
- **ebit_statutory**: "Statutory profit/(loss) before income tax expense and net finance costs".
- **d_and_a**: underlying D&A from the underlying income statement / segment note (statutory D&A differs in some years, e.g. FY2026 2,278 vs 2,248; FY2020 2,045 vs 2,021; FY2019 restated statutory 1,996 vs underlying 1,936).
- **net_finance_costs**: statutory net finance costs (finance costs incl. lease interest and unwinding of discount on provisions, less finance income; net of interest capitalised).
- **lease_interest**: "Interest expense on leases / lease liabilities" in the annual net finance costs note. Blank FY2012–FY2018 (pre-AASB16) and **blank in all H1/H2 rows**: interim reports do not disclose lease interest expense (only cash "interest paid (lease liabilities)", which differs from the expense, e.g. FY2026 paid 88 vs expense 92), so neither H1 nor H2 (= FY − H1) can be filled. Annual values: FY2019 101 (restated), FY2020 96, FY2021 75, FY2022 73, FY2023 65, FY2024 77, FY2025 92, FY2026 92.
- **npat_statutory**: statutory profit/(loss) attributable to **members of Qantas** (contract definition; v1 used profit incl. NCI). FY values: FY2012 −245, FY2013 1, FY2015 557, FY2017 852, FY2023 1,746, FY2024 1,255 differ from total profit by $1–4m of NCI; other years identical.
- **operating_cash_flow**: net cash from operating activities (post-AASB16 includes lease interest paid; lease principal is in financing).
- **capex**: payments for PP&E and intangible assets (excludes separately-disclosed interest capitalised on qualifying assets).
- **dividends_paid**: dividends paid to Qantas shareholders (excludes NCI dividends of $1–4m in some years). No dividends paid FY2012–FY2016 and FY2021–FY2024 (Qantas resumed dividends with the FY2016 final, paid in FY2017; suspended during COVID; resumed FY2025).
- **net_debt_excl_leases**: total interest-bearing liabilities (current + non-current) − cash and cash equivalents. Not Qantas' headline "Net Debt" (which adds capitalised aircraft lease liabilities). Matches Qantas' "net on balance sheet debt" exactly for FY2018–FY2023 (3,054; 2,980; 3,173; 4,609; 2,617; 1,998); for FY2024–FY2026 Qantas' figure also includes the fair value of debt hedges (3,311 / 4,165 / 5,362 vs ours 3,317 / 4,187 / 5,337).
- **lease_liabilities**: current + non-current AASB16 lease liabilities (FY2019 onward).
- **undrawn_facilities**: committed undrawn facilities (revolving credit / syndicated standby facility plus committed secured/unsecured funding lines). Excludes the uncommitted CP/MTN programme and the $7m overdraft. FY2012: 300 standby + 58 committed secured; FY2013: 630 RCF + 52 committed secured; FY2014: 630 RCF + 500 committed secured; FY2015 940, FY2016 1,040, FY2017 1,000 RCF; FY2018 **not disclosed** (blank); FY2019–FY2026 per the "Undrawn facilities" note (these are the H2 values). H1: only 31 Dec 2014 is disclosed precisely ($720m, 1H FY2015 review of operations); other interims give only rounded text ("$1 billion" Dec 2015; "$1.6 billion committed undrawn" Dec 2020 and Dec 2021) → blank.
- **total_equity**: total equity incl. NCI.
- **shares_outstanding_m**: H2/FY = exact closing counts from the annual issued-capital note. H1: exact for Dec 2014 (no movement in half), Dec 2015 (2,196,330,250 − 133,929,900 share consolidation from the Nov 2015 capital return; buy-back started only in Feb 2016), Dec 2019 (1,570,505,939 − 79,712,857), Dec 2020/Dec 2021 (1,886,044,698), Dec 2024/Dec 2025 (1,513,199,279). Rounded to millions as disclosed in the interim EPS note: Dec 2017 1,745, Dec 2018 1,626, Dec 2022 1,817, Dec 2023 1,638. **Dec 2016 1,832 is derived**: 1,918.8m − ~87.0m bought back ($275m at weighted average $3.16, 1H FY2017 report p.29); accuracy about ±0.3m.

## Structural breaks
- **FY2019 H1 = 1 (AASB 16)**. Qantas adopted AASB 16 from 1 July 2019 using the full retrospective method. The 1H FY2020 interim report restates the six months to 31 Dec 2018 (Note 10: D&A 856→1,025, operating lease rentals 135 removed, net finance costs 91→141, statutory EBIT 826→832, NPAT 498→463, OCF 1,254→1,435) and the FY2020 AR restates FY2019. Both FY2019 halves therefore use AASB16 flows and are not comparable with FY2018 and earlier halves (AASB 117); the flag sits on the first such period, H1 FY2019. Underlying EBIT H1 FY2019 871→916 restated. FY effects (FY2020 AR Note 38): operating lease rentals ($264m) removed, statutory D&A +$340m, finance costs +$97m (lease interest $101m total incl. former finance leases), statutory EBIT 1,450→1,474 (+$65m AASB16, −$41m IFRIC fair value hedge decision), statutory NPAT 891→840, lease liabilities $1,752m recognised, equity 3,436→3,014. Underlying EBIT 1,487→1,608. Former finance-lease/hire-purchase liabilities ($1,241m at 30 June 2019) were mostly reclassified to "Other loans – secured", so borrowings fell only $87m (5,224→5,137).
  - **31 Dec 2018 balance sheet (H1 FY2019) is mixed**: no restated 31 Dec 2018 balance sheet was published. cash 1,494 and interest-bearing liabilities 5,010 (net debt 3,516) are as originally reported (pre-AASB16, including finance-lease liabilities; on the June 2019 evidence the restated figure would be ~$90m lower), lease_liabilities blank, total_equity is the restated 2,925 from the 1H FY2020 statement of changes in equity (reported 3,359). 30 June 2019 (H2 FY2019) onward is fully AASB16.
  - For reference, AASB16-restated 30 June 2018 balance sheet (FY2020 AR Note 38, PDF p.122): interest-bearing liabilities 4,655, lease liabilities 1,766, net assets 3,584 (not used in the CSV because the FY2018 P&L was not restated).
- Not flagged (minor restatements, documented): AASB 15 (FY2018 restated in FY2019 AR: revenue 17,060→17,128, underlying EBIT 1,786→1,747, statutory NPAT 980→953, equity 3,959→3,955; H1 FY2018 restated in the 1H FY2019 report: revenue 8,660→8,699, underlying EBIT 1,063→1,046, NPAT 607→595; 31 Dec 2017 balance sheet not restated); revised AASB 119 (FY2013 restated in FY2014 AR: underlying EBIT 372→366, statutory EBIT 204→198, NPAT 6→2, equity 5,954→5,840; FY2012 equity 5,889→5,468); IFRIC cloud-computing decision (FY2021 restated in FY2022 AR: D&A 1,929→1,877 statutory, underlying EBIT −1,525→−1,473, NPAT −1,728→−1,692, equity 516→443; H1 FY2021 restated in the 1H FY2022 report: underlying D&A 974→949, underlying EBIT −888→−863, NPAT −1,081→−1,063, 31 Dec 2020 equity 759→668). FY2020 and earlier were not restated for the cloud-computing decision. H1 FY2015 revenue re-presented 8,071→8,058 in the 1H FY2016 report (aligns with FY2015 annual presentation; EBIT unchanged).
- Not flagged (economic, not accounting): COVID-19 demand collapse FY2020–FY2022; FY2014 $2.56bn Qantas International CGU impairment + $387m specific impairments (statutory only; lowers D&A from FY2015); Jetstar Asia closure (July 2025, FY2026); share-count changes from buy-backs, the FY2016 capital return/share consolidation, the June 2020 $1.36bn placement and FY2021 SPP.

## Quality checks
- `ebitda_underlying − d_and_a − ebit_underlying` = 0 for all FY rows FY2012–FY2014 and all halves FY2015–FY2019, FY2020 H1, FY2021 H1, FY2022 H1, FY2026 H1/H2. Mismatches = underlying impairment/(reversal) that Qantas shows between EBITDA and EBIT: FY2020 H2 +21, FY2021 H2 +13, FY2022 H2 +38, FY2023 H1 +5 / H2 −4, FY2024 H1 +3 / H2 −3, FY2025 H1 −12 / H2 −1 (annual: FY2023 +1, FY2024 0, FY2025 −13).
- H1 + H2 = reported FY for every flow by construction (H2 derived); H1 values checked against the H1 reported in the originating interim report (differences only where a later restatement applies, listed above).
- Seasonality: H1 (Jul–Dec) revenue and EBIT exceed H2 in most years pre- and post-COVID (e.g. FY2026 H1 EBIT 1,586 vs H2 762; FY2018 1,046 vs 701); FY2022 reverses (Delta/Omicron lockdowns in H1). H2 FY2020 shows the COVID collapse (revenue 4,793, underlying EBIT −505).
- `ebit_underlying − net_finance_costs` reproduces reported Underlying PBT exactly for FY2016–FY2026 annual totals (e.g. FY2026 2,064; FY2021 −1,774) and for every H1 except H1 FY2016 (underlying net finance costs 110 vs statutory 111). FY2012–FY2015 differ by 1–7 because Qantas' underlying net finance costs differed slightly from statutory (170/180/206/258 vs 176/187/204/259).
- Revenue, statutory PAT, underlying EBIT, OCF and net on-balance-sheet debt cross-checked against the Five-Year History tables in the FY2022 and FY2026 ARs.

## Latest-year debt profile (meta)
- Gross debt excl. leases 30 June 2026: $8,611m (current $504m, non-current $8,107m) — Note 22(B).
- Debt maturing within 12m: $504m = current interest-bearing liabilities (carrying amount). The Note 27 liquidity table only gives undiscounted contractual flows incl. interest in "<1 year" ($980m for borrowings) and "1–3 years" buckets, so a 24-month figure is not available (null).
- Floating share 0.55: Note 27(A)ii states fixed/floating on (non-statutory) Net Debt is 45%/55%, treating cash as floating (FY2025: 55%/45%). This is a net-exposure measure including capitalised aircraft leases, not a gross-borrowings ratio. Sensitivity: +100bp → −$37m PBT on variable-rate instruments net of cash.
- Committed undrawn facilities $2,074m ($1,200m RCF + $874m committed term loan available to March 2027); total liquidity > $13.3bn incl. $8.0bn unencumbered assets.

## Ambiguities
- FY2018 shares: FY2018 AR shows 1,683m, FY2019 AR opening shows 1,684m (rounding); exact closing count 1,683,567,880 used.
- FY2020 underlying EBITDA: FY2020 AR reported 2,416 (impairment inside EBITDA); FY2021 AR re-presented 2,437 with a separate $21m impairment line — latest (2,437) used.

## Lease cash flows (`QAN_leases.csv`)
- Coverage: H1 FY2019 (first AASB 16 period, full-retrospective restated comparatives in the 1H FY2020 interim report / FY2020 AR) to H2 FY2026; all 16 rows populated, no gaps. H1 values from the following year's interim-report comparative column (current column for 1H FY2026); FY values from the following year's AR comparatives (FY2026 AR for FY2026); H2 = FY − H1. No later restatement of these lines was found (each comparative equals the originally reported figure).
- `lease_principal_paid` = financing cash flow "Repayments of lease liabilities" (renamed "Principal repayments of lease liabilities" from the FY2026 reports). Gross: excludes the separate "Principal proceeds from lease receivables" (sub-leases) line shown from 1H FY2026 (1H FY2026 $4m, FY2026 $7m, FY2025 $9m, 1H FY2025 $5m).
- `lease_interest_paid` = operating cash flow "Interest paid (lease liabilities)". Lease-note reconciliations confirm the split (FY2026 AR Note 17(C): principal repayments $319m, interest repayments $88m vs interest expense $92m; FY2020 AR: lease repayments $449m = $367m principal + $82m interest).
- Lumpy items inside principal: aircraft lease buyouts (exercise of purchase options) are paid through lease liabilities — $322m in FY2023 (falls mainly in H2: H2 FY2023 454) and $409m in FY2024 (mostly H1: 1H FY2024 509; the interim report describes "$505 million in net aircraft and non-aircraft lease repayments including lease buyouts"). These are not recurring rent; a bank-basis covenant model may want to treat them as capex-like. Half-year split of the buyout amounts is not disclosed.
- COVID rent deferrals: FY2020 repayments exclude $60m deferred ($46m principal, $14m interest); FY2021 repayments include $49m deferred from FY2020, FY2022 $7m and FY2023 $2m deferred from FY2021. Rental waivers ($13m FY2020, $31m FY2021, $1m FY2022) reduced lease liabilities without cash. A further $24m aircraft lease buyout agreed in FY2026 is payable in December 2026 (H1 FY2027).
- Excluded: "Aircraft lease refinancing" outflow of $88m in H1 FY2019 (shown in investing in the 1H FY2020 comparatives, in financing in the FY2020 AR comparatives) — a refinancing of an aircraft operating lease, not a lease-liability repayment line.
- Lease interest *expense* (accrual) is only disclosed annually (see `lease_interest` caveat in meta); the cash interest above is available every half.

## Input cost: fuel (`QAN_inputs.csv`)
- Coverage: every period in `QAN.csv` (FY2012–FY2014 FY rows; H1/H2 FY2015–FY2026); 27 rows, no gaps.
- Line: "Fuel" in the Group Underlying Income Statement Summary (Review of Operations), the same table and restated comparative column used for `revenue` and `ebit_underlying` (FY totals from the following year's AR; H1 from the following year's interim report; H2 = FY − H1). Restatements (AASB 119 FY2013, AASB 15 FY2018, AASB 16/IFRIC FY2019, IFRIC cloud-computing FY2021) did not change the fuel line.
- Definition: fuel expense net of realised effective hedging (fuel and FX cash flow hedges recycled from the hedge reserve, plus option time value as cost of hedging); includes carbon costs (stated explicitly from the FY2026 AR). Until 1H FY2017 Qantas excluded mark-to-market "ineffectiveness and non-designated derivatives relating to other reporting periods" from underlying fuel, so underlying fuel differs from statutory fuel in FY2012–FY2016 and 1H FY2017 (differences −$109m to +$38m; listed in meta `input_cost.definition`). FY2020 $571m and 1H FY2021 $3m losses on de-designated fuel/FX hedges (COVID groundings) sit in items not included in Underlying PBT, not in this line.
- Hedging: options/collars/swaps mainly on the crude component plus FX hedges of the USD cost; up to two years of consumption may be hedged within policy parameters (FY2013 policy: ≤80% for 12 months, ≤40% for months 13–24). FY2026 fuel ($5,724m, +$721m) reflects the Middle East conflict price spike from March 2026 (H2 FY2026 $3,110m vs H1 $2,614m) net of a ~$400m hedging benefit.
- Plausibility: fuel is 18–29% of revenue except the COVID trough (13–15% in FY2021–1H FY2022 when flying collapsed). `revenue − ebit_underlying − input_cost` is positive in every period. Pre-FY2019 rows are pre-AASB 16 (non-cancellable aircraft operating lease rentals sit in other costs), which does not affect the fuel line.

## Generative-model inputs (v3): `QAN_kpis.csv`, `QAN_wc.csv`, `QAN_events.csv`, meta `debt_profile` / `input_hedging`

- KPIs: Group operating statistics table (Review of Operations) in each annual report (FY rows, FY totals) and interim report (H1). `ask_m`, `rpk_m`, `passengers_m` (source '000 → millions) for every period; H2 = FY − H1 (labelled "Derived" in source). Each value is the current-period column of its own report; where a later report restated a comparative (e.g. FY2017 AR restated FY2016 passengers 51,426k → 52,681k; 1H FY2017 passengers 26,758k became 27,379k in the 1H FY2018 report) the original figure is kept, so H2 FY2017 passengers (26.9m) mixes FY-restated and H1-original bases.
- `load_factor_pct` (revenue seat factor) and `unit_revenue_c_per_ask` (RASK, ticketed passenger revenue / ASK; first reported 1H FY2016) are rates: FY2012–FY2014 FY rows and H1 values only; H2 left blank (not reported, not derived).
- `yield_c_per_rpk`: Qantas reported Group yield only to 1H FY2016 (FY2012–FY2014 "excluding FX", 1H FY2015 "excluding FX", 1H FY2016 "constant FX"); replaced by RASK thereafter → blank from FY2016 H2 on.
- Gaps: `fuel_price_effective`, `fuel_consumed_ml`/`fuel_barrels_m` (not tabulated in the reports; fuel A$ cost is in `QAN_inputs.csv`), `loyalty_billings` (not extracted). Group yield after 1H FY2016 and all H2 rates as above.
- WC: current Receivables / Inventories / Payables from the consolidated balance sheet of each report (H1 from interim, H2/FY from annual). Payables includes revenue-related items Qantas reports within Payables; revenue received in advance is a separate line and excluded.
- Events: 31 rows (FY2012 → FY2026) incl. 5 Dec 2013 Moody's review → S&P BB+ (6 Dec 2013) → Moody's Ba2 (9 Jan 2014); return to investment grade (S&P BBB- 17 Nov 2015, Moody's Baa3 29 Feb 2016); dividend resumption Aug 2016; COVID: guidance not provided/buy-back cancelled 10 Mar 2020, $201m interim dividend deferred 19 Mar 2020 (revoked Jun 2020), $1.36bn placement 25 Jun 2020 + $71.7m SPP; FY20 impairments $1,428m; dividends reinstated 27 Feb 2025; all buy-backs. Three rows have a blank `date` because the source gives only the month/period: Moody's upgrade to Baa2 (FY2017), Aug 2019 off-market buy-back ($443m), May 2022 Moody's outlook negative → stable (the earlier move to negative outlook during COVID is not dated in sources). ASX/agency releases used are saved in `data/sources/QAN/QAN_ASX_*.pdf`.
- Not captured: earnings guidance downgrades before COVID (e.g. Dec 2013 profit warning appears only as context of the rating actions), restructuring costs as a separate event (FY14 $394m fleet restructuring noted in the impairment row).
- `debt_profile` (30 Jun 2026): no face-value maturity ladder by fiscal year is disclosed; the ladder holds the liquidity-risk table buckets (<1y, 1–3y, 3–5y, >5y) of undiscounted contractual cash flows including interest for bank and other loans (sum $11,894m vs $8,611m carrying). Fixed share 45% is measured by Qantas on Net Debt incl. aircraft leases (consistent with meta floating 0.55). Committed undrawn $2,074m; total committed facilities not disclosed. Moody's Baa2 stable (only agency cited since FY2019).
- `input_hedging`: hedged percentages for the next 12/24 months are not disclosed in the FY2026 annual report → null; description gives policy and FY26 hedge benefit.

## Cost structure (contract v4)

File: `QAN_costs.csv`, one FY row per year FY2012–FY2026 (30 June year end). A$m, statutory, from each year's own annual report (`QAN_AR_{year}.pdf`, current-year column). Page numbers are PDF pages.

**Statement used.** Qantas presents expenditure by nature on the face of the Consolidated Income Statement. The Other expenditure note analyses the "Other" line: note 3 to FY2019, note 7 FY2020–FY2025, note 8 in FY2026. All lines come from these two places.

| Year | Income statement | Other expenditure note |
|---|---|---|
| 2012 | p.67 | p.87 |
| 2013 | p.100 | p.119 |
| 2014 | p.70 | p.82 |
| 2015 | p.51 | p.62 |
| 2016 | p.54 | p.64 |
| 2017 | p.58 | p.67 |
| 2018 | p.54 | p.63 |
| 2019 | p.60 | p.70 |
| 2020 | p.60 | p.76 |
| 2021 | p.68 | p.84 |
| 2022 | p.68 | p.83 |
| 2023 | p.66 | p.78 |
| 2024 | p.68 | p.80 |
| 2025 | p.68 | p.79 |
| 2026 | p.70 | p.83 |

**Definitions**
- **total_expenses**: "Expenditure" (before net finance costs and tax), less the separately reported items below. The equity-accounted share of associates stays in the total because Qantas reports it inside Expenditure.
  - Excluded: impairments, redundancies/restructuring, and net gains/losses on disposal.
  - Also excluded: the hedge de-designation face line in FY2020–FY2022 (COVID-19). The earlier recurring "ineffective and non-designated derivatives" lines (FY2012–FY2017) stay in.
  - Also excluded: legal penalties shown as their own lines: the ACCC settlement in FY2024 (128) and legal settlement provisions in FY2026 (114). The FY2025 AR shows no such line.
  - Each row's `scope_note` lists the exclusions.
- **materials**: Fuel. "Aircraft operating variable" (landing fees, maintenance, catering etc.) and contract-work materials stay in other.
- **employee**: "Manpower and staff related" through FY2022; renamed "Salaries, wages and other benefits" from FY2023. Discretionary bonuses and discount-rate effects on provisions are reported in Other expenditure and stay in other.
- **occupancy**: depends on the year.
  - FY2012–FY2013: the "Property" line. It then still included non-aircraft operating lease rentals; the FY2014 AR split them out, and its restated 2013 total of 261 + 229 ≈ the old 482.
  - FY2014–FY2019: Property + Non-aircraft operating lease rentals.
  - FY2020+: "Property occupancy and utility expenses". The leases note gives group-wide short-term/variable lease expense without an asset-class split, so it is not added and stays in other. Occupancy therefore falls from 444 to 176 with AASB 16 (−1.5 pp of the total).
- **d_and_a**: the "Depreciation and amortisation" face line, which includes right-of-use depreciation from FY2020. Aircraft operating lease rentals (pre-AASB 16) stay in other.

**Blanks**: none.

**Jumps > 10 pp**: D&A share FY2020 14.5% → FY2021 25.8%. COVID-19 grounded most flying, so fuel and variable costs collapsed while depreciation stayed largely fixed. It reverts to 16.9% in FY2022 and 10.3% in FY2023. The fuel share swings 20.5% → 11.2% → 17.3% → 26.6% over FY2020–FY2023 for the same reason; each move is under 10 pp.

### Contracted services (v4.1)

- **contracted** = the "Aircraft operating variable" face line of the Consolidated Income Statement (same page as the other lines), current-year column of each year's own AR: FY2012 2,980; FY2013 3,066; FY2014 3,142; FY2015 3,206; FY2016 3,362; FY2017 3,436; FY2018 3,596; FY2019 3,995; FY2020 3,520; FY2021 1,555; FY2022 2,328; FY2023 3,996; FY2024 4,839; FY2025 5,645; FY2026 6,115. Later restatements are not used, e.g. FY2025 restated to 5,655 in the FY2026 AR.
- The line covers aviation and landing charges, passenger handling and other aircraft operations, and maintenance (FY2026 AR note 5 split: 2,802 / 2,249 / 1,064). Fuel is a separate face line, so nothing overlaps with `materials`. No separately reported items sit in this line, so it is taken as reported.
- Capacity hire, aircraft lease rentals, selling and IT stay in other.
- Share of total_expenses: 19–27% (FY2012 19.2%, FY2021 20.8%, FY2026 26.3%). No blanks; no jump above 10 pp.
