# FLT (Flight Centre Travel Group) — fundamentals notes

Coverage: FY rows FY2012–FY2014; H1/H2 rows FY2015–FY2026. The latest reported period is FY2026 (year to 30 June 2026, reported 26 Aug 2026). 1H FY2027 had not been reported at 11 Dec 2026. All amounts are A$ millions (FLT reports in AUD, $'000). Shares are in millions from the contributed-equity note.

## Documents (`data/sources/FLT/`)
`.txt` files are `pdftotext -layout` extracts. Page references in `source` are PDF page numbers (form-feed index of the extract).

| File | URL |
|---|---|
| FLT_AR2012 | https://www.asx.com.au/asxpdf/20120928/pdf/4290rbxwm4vzc6.pdf |
| FLT_AR2013 | https://www.asx.com.au/asxpdf/20130927/pdf/42jmw4w083splp.pdf |
| FLT_AR2014 (4E + AR) | https://www.asx.com.au/asxpdf/20140827/pdf/42rrxgsv4bsbyh.pdf |
| FLT_AR2015 (4E + financial report) | https://www.asx.com.au/asxpdf/20150827/pdf/430vrfy1pb0645.pdf |
| FLT_AR2016 | https://www.asx.com.au/asxpdf/20160825/pdf/439m08l6vnhtxs.pdf |
| FLT_AR2017 | https://www.asx.com.au/asxpdf/20170824/pdf/43lp35z567dkf0.pdf |
| FLT_AR2018 | https://www.asx.com.au/asxpdf/20180823/pdf/43xlgn07p6r89f.pdf |
| FLT_AR2019 | https://www.asx.com.au/asxpdf/20190822/pdf/447qb468bgp4x2.pdf |
| FLT_4E2020 (Appendix 4E, not used for figures) | https://www.asx.com.au/asxpdf/20200827/pdf/44lyw4xxzpn551.pdf |
| FLT_AR2020 | https://www.asx.com.au/asxpdf/20201001/pdf/44n7h134080kj1.pdf |
| FLT_AR2021 | https://www.asx.com.au/asxpdf/20210826/pdf/44zr060767shp7.pdf |
| FLT_AR2022 | https://www.asx.com.au/asxpdf/20220825/pdf/45d7pr8fpbs78p.pdf |
| FLT_AR2023 | https://www.asx.com.au/asxpdf/20230830/pdf/05t7vscf0czptz.pdf |
| FLT_AR2024 | https://cdn.prod.website-files.com/643e6b4601023f66d9745f21/66ce66359a3dbcc5670cea9a_FY24%20-%20FLT%20Annual%20report.pdf |
| FLT_AR2025 | https://cdn.prod.website-files.com/643e6b4601023f66d9745f21/68ae5196d516fa10c2eba65e_FLT%20ASX%20Announcement%20FY25%20Appendix%204E%20and%20Annual%20Report%20Reduced.pdf |
| FLT_AR2026 | https://cdn.prod.website-files.com/643e6b4601023f66d9745f21/6a8e231423aa6875aa641652_2026.08.26%20Appendix%204E%20and%20FY26%20Annual%20Report-compressed.pdf |
| FLT_HY2012/2013/2014_accounts (downloaded; not used, since FY2012–FY2014 are FY rows) | asxpdf/20120221/pdf/424gwl1j3x62zr.pdf, asxpdf/20130226/pdf/42d8ctv7r0h8sb.pdf, asxpdf/20140226/pdf/42mzr5qx5xg22b.pdf |
| FLT_HY2015_accounts | https://www.asx.com.au/asxpdf/20150224/pdf/42wt98qjx61l80.pdf |
| FLT_HY2016_accounts | https://www.asx.com.au/asxpdf/20160224/pdf/43596znc9twv6s.pdf |
| FLT_HY2017_accounts | https://www.asx.com.au/asxpdf/20170223/pdf/43g7csr009gbvg.pdf |
| FLT_HY2018_accounts | https://www.asx.com.au/asxpdf/20180222/pdf/43rsxytqn9ysh4.pdf |
| FLT_HY2019_accounts | https://www.asx.com.au/asxpdf/20190221/pdf/442t5jk6y2pbrk.pdf |
| FLT_HY2020_accounts | https://www.asx.com.au/asxpdf/20200227/pdf/44fhw9v1nqm7tj.pdf |
| FLT_HY2021_accounts | https://www.asx.com.au/asxpdf/20210225/pdf/44t1dwsxdv64tj.pdf |
| FLT_HY2022_accounts | https://www.asx.com.au/asxpdf/20220224/pdf/4569v07ff023nj.pdf |
| FLT_HY2023_accounts | https://www.asx.com.au/asxpdf/20230222/pdf/45lvpl68sh4d41.pdf |
| FLT_HY2024_accounts | https://cdn.prod.website-files.com/643e6b4601023f66d9745f21/65de63e0828dd08169809868_HY24%20-%20Half%20Year%20Fin%20Stats%20270224%2010.41pm.pdf |
| FLT_HY2025_accounts | https://cdn.prod.website-files.com/643e6b4601023f66d9745f21/67be44b5ed9c9f9457dfd3ab_FLT%20ASX%20announcement%20FY25%20Half%20Year%20Accounts.pdf |
| FLT_HY2026_accounts | https://cdn.prod.website-files.com/643e6b4601023f66d9745f21/699e1e9e730c9011f829704e_2026.02.25%20FY26%20Half%20Year%20Accounts.pdf |

ASX links were resolved through `https://www.asx.com.au/asx/v2/statistics/displayAnnouncement.do?display=pdf&idsId=<id>` from the ASX announcements search by year. FY2024–FY2026 documents come from https://www.fctgl.com/investors.

## Sourcing rule
- **H1 flows**: taken from the comparative column of the next half-year report where FLT restated them (1H FY2016, 1H FY2017, 1H FY2018, 1H FY2021, 1H FY2024, 1H FY2025, plus 1H FY2023 underlying PBT). Otherwise they come from the same-year half-year report.
- **FY flows**: taken from the next annual report's comparatives where FLT restated them (FY2016 reclassification, FY2017 gross tour revenue, FY2018 AASB 15). Otherwise they come from the same-year annual report. FY2020 is the exception: it uses the original FY2020 AR, not the IFRIC-restated FY2021 AR comparatives, so that it stays on the same basis as 1H FY2020, for which no restated figures exist.
- **H2 flows** = FY − H1. **Balance sheet**: H1 from the half-year report's own 31 December balance sheet; H2/FY from the 30 June balance sheet of the annual report used for the FY flows.

## Field definitions
- **revenue**: headline statutory revenue, which is not TTV. It is "Revenue from the sale of travel services" to FY2017 and "Revenue" (revenue from contracts with customers) from FY2018 (AASB 15 restated). Interest, rent and royalty income are excluded throughout ("other revenue" pre-FY2019, "other income" after). Tour-operations revenue is gross from 1H FY2017 (restated) onward and net of cost of sales before that; see structural breaks.
- **ebit_statutory**: statutory EBITDA − D&A, which equals PBT + finance costs − interest income. FY2012–FY2020 values match FLT's segment-note "Statutory EBIT". Impairment charges sit inside FLT's EBITDA, so they are inside EBIT.
- **ebit_underlying**: FLT does not publish underlying EBIT.
  - FY2012–FY2020 (incl. 1H FY2020): statutory EBIT + FLT's disclosed underlying adjustments. All of these sit above EBIT (impairments, ACCC fine/refund, FCGP/GPN revenue-alignment gains, property gains, disposal losses, supplier losses, COVID restructuring, fair-value gains/losses, AASB 15 transition). The FY2020 / 1H FY2020 AASB 16 transition adjustment ($6.572m / $2.145m) is **not** applied, so the figures stay on the reported post-AASB16 basis. FY2013 and FY2014 use FLT underlying PBT ($343.1m, $376.5m) + net finance costs.
  - From FY2021: FLT underlying PBT + statutory net finance costs − amortisation of convertible notes (the only finance-cost underlying adjustment). This equals FLT-reported Underlying EBITDA minus D&A excluding "amortisation and depreciation related to underlying adjustments".
  - FY2015 and 1H FY2015: underlying = statutory. FLT originally excluded Top Deck's first-year profit ($2.6m FY, $3.4m 1H) from underlying PBT and later reversed this, restating FY2015 underlying PBT to $366.3m = statutory (FY2016 AR p.25).
- **ebitda_underlying**: FLT-reported "Underlying EBITDA" for 1H FY2021 (restated) onward. Earlier periods (incl. FY2020) are derived as underlying EBIT + statutory D&A. FY2018 (462.7) and FY2019 (427.0) match FLT's later published Underlying EBITDA (FY2022 AR p.5).
- **d_and_a**: statutory D&A (incl. ROU depreciation from FY2020) less D&A that FLT classifies inside underlying adjustments: FY2024 $13.958m (Productive Ops $12.046m, Discova $1.561m, GoGo $0.351m), 1H FY2024 restated $1.074m, FY2025 $1.732m, 1H FY2025 $0.351m, FY2026 $1.390m, 1H FY2026 $1.047m. With this adjustment `ebitda_underlying − d_and_a = ebit_underlying` exactly in every row.
- **net_finance_costs**: total statutory finance costs (BOS interest, bank interest, lease interest from FY2020, convertible-note coupon and effective-interest amortisation from FY2021, make-good unwind) − interest income. Interest income comes from the segment note / underlying reconciliation. The figure is negative (net income) in FY2012, FY2013, FY2015, 1H FY2015, 1H FY2017, 1H FY2018 and 1H FY2019 because of interest earned on client cash.
- **lease_interest**: "Lease interest expense" in the finance-costs note, FY2020 onward.
- **npat_statutory**: profit attributable to company owners (members of FLT).
- **operating_cash_flow**: net cash from operating activities. Interest paid, including lease interest, is classified in operating; lease principal is in financing from FY2020.
- **capex**: payments for property, plant and equipment + payments for intangibles.
- **dividends_paid**: dividends paid to company owners (excludes NCI). None were paid in 1H FY2021–FY2023.
- **net_debt_excl_leases**: borrowings (current + non-current, incl. small BOS unsecured notes) + convertible notes (liability component) − cash and cash equivalents per balance sheet. Client creditor liabilities designated at FVTPL in FY2014–FY2015 are not debt and are excluded.
- **lease_liabilities**: current + non-current AASB 16 lease liabilities (FY2020 onward).
- **undrawn_facilities**: "Unused" bank loan (and leasing) facilities from the annual-report liquidity table (FY only). This line mixes committed and uncommitted lines. FY2026 committed undrawn = $225m syndicated facility + $36.5m receivables facility.
- **total_equity**: total equity incl. NCI.

## Structural breaks
- **1H FY2017 = 1**: tour-operations revenue was moved to a gross presentation, with comparatives restated from 1H FY2017. 1H FY2017 revenue went from $1,236.0m to $1,288.6m and FY2017 from $2,647.4m to $2,739.7m. FY2016 and earlier stay on the net basis (about 4% lower revenue presentation). Profit is unaffected.
- **1H FY2020 = 1**: AASB 16 was adopted using the modified retrospective approach, so no comparatives were restated. 1H FY2020 includes $66.3m ROU depreciation and $8.4m lease interest, and lease liabilities were $553.6m.
- **Not flagged** (documented in meta caveats):
  - AASB 15 (FY2019, full retrospective; FY2018 restated): revenue impact is under $2m.
  - FY2016 revenue reclassification: −0.9%.
  - IFRIC SaaS restatement: 1H FY2021 PBT +$4.4m, D&A −$6.4m.
  - Changes in underlying-adjustment scope (convertible-note amortisation from FY2024; Discova/Student Universe restatements).
  - COVID-19 collapse (2H FY2020–FY2022), the April 2020 equity raising (shares 101m → 199m), the FY2023 Scott Dunn placement/SPP, and the FY2025–FY2026 buy-backs: these are economic changes.
  - Small acquisitions and divestments (Top Deck, Scott Dunn, Iglu, Global Hotels, Pedal JV).

## Restatements used
| Period | Original | Restated (used) | Reason |
|---|---|---|---|
| 1H FY2016 revenue | 1,254.634 | 1,243.104 | reclassification (1H FY2017 report) |
| FY2016 revenue | 2,636.298 | 2,611.897 | reclassification (FY2017 AR) |
| 1H FY2017 revenue | 1,235.972 | 1,288.594 | tour revenue gross (1H FY2018 report) |
| FY2017 revenue | 2,647.364 | 2,739.734 | tour revenue gross (FY2018 AR) |
| 1H FY2018 revenue / PBT | 1,360.112 / 139.429 | 1,360.307 / 139.434 | AASB 15 (1H FY2019 report) |
| FY2018 revenue / PBT / equity | 2,921.440 / 363.493 / 1,554.442 | 2,922.985 / 364.272 / 1,514.555 | AASB 15 (FY2019 AR) |
| 1H FY2021 revenue / PBT / NPAT / OCF | 159.782 / −317.289 / −233.248 / −659.964 | 159.362 / −312.844 / −230.229 / −661.660 | IFRIC SaaS (1H FY2022 report) |
| 1H FY2024 underlying EBITDA / PBT | 189.145 / 106.164 | 191.168 / 109.261 | Discova Americas into UA (1H FY2025 report) |
| 1H FY2025 underlying EBITDA / PBT | 192.730 / 116.791 | 195.302 / 119.714 | Student Universe into UA (1H FY2026 report) |

## Quality checks
- The header matches the contract exactly. 27 rows: FY2012–FY2014 FY, FY2015–FY2026 H1+H2. Every row has a source.
- `ebitda_underlying − d_and_a − ebit_underlying = 0` in all rows.
- H1 + H2 = FY for revenue and underlying EBIT by construction (H2 = FY − H1 on the same basis).
- Checked against FLT's reported figures:
  - `ebit_underlying − net_finance_costs` reproduces FLT underlying PBT exactly for FY2012, FY2015, FY2018, FY2019, FY2021, FY2022, 1H FY2015, 1H FY2016, 1H FY2018, 1H FY2021 and 1H FY2022. It is within FLT's $0.1m rounding for FY2013, FY2014, FY2016, FY2017 (329.511 vs 329.5), 1H FY2017 (113.217 vs 113.2) and 1H FY2019 (140.410 vs 140.411).
  - From FY2023 it reproduces FLT underlying PBT once convertible-note amortisation is added back.
  - FY2020 and 1H FY2020 differ from FLT's figure by the AASB 16 transition adjustment.
  - `ebit_statutory − net_finance_costs` = statutory PBT in every period.
- Seasonality: 1H revenue is 46–49% of FY in normal years. 1H operating cash flow is usually negative because of client-cash timing (cash is low at 31 December), so `net_debt_excl_leases` is less negative at H1. COVID periods (FY2020–FY2022) are distorted.
- Gaps: undrawn facilities are blank for all H1 rows (not disclosed at half-year). Lease fields are blank pre-FY2020 (pre-AASB16). Dec-2017 and Dec-2020 balance sheets are as originally reported (pre-AASB15 and pre-IFRIC respectively).

## Generative-model inputs (v3): `FLT_kpis.csv`, `FLT_wc.csv`, `FLT_events.csv`, meta `debt_profile`

- `ttv` (A$m): headline results table of each annual report (FY) / half-year accounts (H1), A$000 in source; FY2012 and FY2013 from the FY2013 AR five-year summary (A$m, as printed); FY2020 from the Appendix 4E (`FLT_4E2020.pdf`). H2 = FY − H1. TTV is unaudited and "reduced by refunds" from FY2021; FY2019+ figures follow AASB 15 (small restatements of FY2018/1H FY2018 comparatives are not applied; own-report values kept).
- `revenue_margin_pct`: FY2012–FY2013 = company-reported "income margin" (five-year summary); FY2014 and every H1 = revenue / TTV from the same headline table (computed, stated in source). H2 blank (rate, not derived). Revenue basis changes with AASB 15 from FY2019 (margins ~12–13% → company's "revenue margin"), and post-COVID mix (≈10–11%).
- Gaps: `ttv_leisure`, `ttv_corporate` (segment TTV split by division not extracted; division reporting begins FY2022).
- WC: Trade (and other) receivables / Inventories / Trade and other payables (current) from the balance sheet, A$000 → A$m (3 dp). From FY2019 FLT shows "Trade receivables" (contract assets and other receivables are separate lines) and inventories are no longer on the balance-sheet face (moved into other assets) → inventories blank from FY2019 H2. FY2019 H2 taken from the primary balance sheet (FLT_AR2019 p.44; the automated pass first hit a restatement note).
- Events: COVID: guidance withdrawn 13 Mar 2020; interim dividend cancelled 25 Mar 2020; $701.4m placement + entitlement offer 6 Apr 2020 (27.3% discount); covenant waivers 30 Apr 2020; FY20 impairment $217.1m; convertible notes A$400m (Nov 2020), A$400m (Nov 2021), A$450m (Sep 2025) recorded as `equity_raise` with "equity-linked debt" in the description; dividend reinstated 30 Aug 2023; buy-backs 2025/2026. Two convertible rows use the issue date (announcement date not in sources).
- Not captured (no dated source in hand): pre-COVID guidance downgrades (e.g. FY2015, FY2016, FY2019), acquisitions below materiality (Scott Dunn 2022, Iglu 2025/26).
- `debt_profile` (30 Jun 2026): ladder from note B4/B5 (see `maturity_ladder_basis`); SFA covenants (net leverage, fixed charges cover). FLT has no credit rating in the sources; fixed-rate share not disclosed.

## Cost structure (contract v4)

File: `FLT_costs.csv`, one FY row per year FY2012–FY2026 (30 June year end). A$m, converted from the reported $'000 to 3 dp. Statutory, from each year's own annual report (`FLT_AR{year}.pdf`, current-year column). Page numbers are PDF pages.

**Statement used.** FY2013 onwards: the income statement face, which shows expenses by nature, plus the expenses note that splits "Other expenses" (note 5 in FY2013, note A4 from FY2014). FY2012: the FY2012 AR income statement is by function (cost of travel as principal, selling, administration/support), so employee, operating-lease rental and D&A come from that AR's note 5 "Profit before income tax includes the following specific expenses".

| Year | Income statement | Expenses note |
|---|---|---|
| 2012 | p.32 | p.47 |
| 2013 | p.38 | p.53 |
| 2014 | p.33 | p.44 |
| 2015 | p.33 | p.44 |
| 2016 | p.42 | p.53 |
| 2017 | p.42 | p.53 |
| 2018 | p.45 | p.58 |
| 2019 | p.41 | p.55 |
| 2020 | p.36 | p.53 |
| 2021 | p.48 | p.64 |
| 2022 | p.51 | p.67 |
| 2023 | p.40 | p.56 |
| 2024 | p.41 | p.56 |
| 2025 | p.42 | p.57 |
| 2026 | p.40 | p.56 |

**Definitions**
- **total_expenses**: the sum of the operating expense lines on the face. Excluded: finance costs, the impairment charge/reversal line, and the share of JV/associate results (shown as income from FY2016, so excluded in every year for consistency).
  - Further exclusions where the filing reports them separately: net loss on disposal of PP&E (FY2012 0.969; FY2013 1.087), ACCC penalties (FY2014 11.0, from the note A4 footnote; FY2018 13.25), NZ Holidays Act remediation (FY2018 8.004), and the loss on disposal of the Employment Office (FY2017 4.066).
- **materials**: depends on the year.
  - FY2012: "Cost of travel as principal" (201.8). The FY2013 AR netted principal travel into revenue.
  - FY2013–FY2017: blank (see below).
  - FY2018+: "Tour operations – cost of sales", later "Tour & hotel" / "Tour, hotel & cruise operations – cost of sales".
- **employee**: "Employee benefits" (note 5 / F1 total, incl. superannuation and share-based payments). In FY2020–FY2021 it is gross; COVID wage subsidies sit in other income.
- **occupancy**: depends on the year.
  - FY2012: rental expense relating to operating leases only, because the FY2012 AR does not disclose other occupancy costs.
  - FY2013–FY2019: rental expense relating to operating leases + "Other occupancy costs" (note 5/A4).
  - FY2020+ (AASB 16): "Other occupancy costs" + "Rent expense" (short-term/variable leases), both from note A4.
- **d_and_a**: the "Amortisation and depreciation" face line, later "Depreciation and amortisation". It includes the small borrowing-cost amortisation FLT books there (FY2012 1.2, FY2013 0.4) and right-of-use depreciation from FY2020.

**Blanks (5 cells)**: materials FY2013–FY2017. In those years' own reports FLT shows revenue from principal travel net, and no cost-of-sales line is disclosed. Tour-operations cost of sales first appears in the FY2018 AR, which restates only the FY2017 comparative (92.4); later restatements are not used.

**Jumps > 10 pp**
- Employee share FY2020 55.6% → FY2021 66.3%. COVID-19 border closures cut sales and marketing, tour cost of sales and other costs much faster than the retained workforce cost.
- Materials share FY2012 11.8% → blank in FY2013: a presentation change (gross → net principal travel), not a cost change. The same change is why the FY2013 employee share is 8.4 pp higher than FY2012's.
- D&A share FY2019 3.0% → FY2020 8.8% (+5.8 pp): AASB 16 moved shop rent into right-of-use depreciation, and occupancy fell from 8.7% to 3.7%.

### Contracted services (v4.1)

- **contracted** = "Independent agent consulting fees" (named "Independent agent consultant fees" from FY2025) in the "Other expenses" table of note A4, current-year column. These are commissions paid to independent home-based agents. FY2019 35.737; FY2020 32.467; FY2021 9.536; FY2022 29.912; FY2023 78.563; FY2024 95.079; FY2025 97.349; FY2026 96.688.
- **Blanks FY2012–FY2018**: in those years' own reports the fees are inside "Consulting fees". The FY2019 AR first split them out and restated FY2018 (22.980), but restatements are not used.
- "Consulting fees", renamed "Consulting and outsourcing fees" from FY2021, stays in other because outsourcing is not split from consulting. Sales and marketing, Communication and IT, and tour cost of sales (`materials`) are not included.
- Share of total_expenses: FY2019 1.3%, FY2021 0.8% (COVID-19), FY2023 3.6%, FY2026 3.6%.
