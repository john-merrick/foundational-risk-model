# SHL (Sonic Healthcare Limited): fundamentals notes

Coverage: FY rows FY2012-FY2014; H1/H2 rows FY2015 through H2 FY2026 (half to 30 June 2026, the latest reported period at 11 Dec 2026; H1 FY2027 is due Feb 2027). June year end, A$ millions; Sonic reports in A$, so no currency conversion was needed. 27 rows.

## Sourcing approach
- Primary sources are the ASX Appendix 4D half-year reports (H1) and Appendix 4E preliminary final reports (FY), which contain the full income statement, balance sheet, cash flow statement, Sonic's results table (underlying EBITDA, non-recurring items, net interest expense) and the debt facilities table ("available funds/liquidity").
- **H1 rows** use the 4D's current column for balance-sheet items. Flow items use the following year's 4D comparative column. No H1 restatements were found apart from H1 FY2013 revenue, which is not used.
- **FY figures** come from the following year's 4E comparative column, so they carry the latest restatement. FY2026 comes from its own 4E. **H2 = FY − H1** for every flow item, including underlying EBITDA and lease interest. H2 balance-sheet items are the 30 June balance sheet.
- The annual reports are used only for: the FY2015 restatement explanation, lease interest (FY2020-FY2026) and the FY2026 debt maturity and interest-rate risk profile.
- Checks: ebit_statutory (= EBITDA − D&A) equals profit before tax + net interest expense for every row, including derived H2 rows (all within A$0.1m). ebitda_underlying − d_and_a = ebit_underlying by construction. H1 + H2 = FY for revenue and underlying EBIT by construction, using the same restated FY basis.

## Definitions
- **revenue**: income-statement "Revenue from operations" (Sonic's headline revenue).
  - It includes interest income (e.g. H1 FY2015 A$2.0m, FY2024 A$24.8m, FY2026 A$15.0m).
  - It excludes non-recurring gains that Sonic presents as "Other income": FY2016 A$34.8m property sales, FY2019 A$50.4m GLP Systems sale, FY2024 A$32.3m USA West division sale, FY2026 A$106.7m Brisbane hub lab sale-and-leaseback.
  - FY2012 = A$3,345.6m as restated in the FY2013 4E, where Sonic folded the former "other income" line (A$23.1m) into revenue. FY2012's own 4E headline figure was also 3,345.6.
  - From FY2019 revenue is on an AASB 15 basis (US bad-debt reclassification, −A$9.3m in FY2019).
- **ebitda_underlying**: Sonic's "EBITDA pre non-recurring items / Underlying EBITDA" (statutory-currency column), using the latest restated presentation:
  - FY2012: pre acquisition costs (627.7; statutory 624.1).
  - FY2013: pre acquisition and USA cost-out costs (652.1; statutory 646.8).
  - FY2014: pre USA cost-out costs (735.7; statutory 733.0).
  - FY2015-FY2018: pre non-recurring restructure and acquisition costs. FY2016 underlying also excludes the A$34.8m property gain.
  - FY2019: 1,051.5 as restated in the FY2020 4E. It excludes the GLP gain (+50.4) and non-recurring costs (−27.1) but no longer adds back the AASB 15 impact (the FY2019 4E showed 1,060.8). H1 FY2019 = 480.4 from the H1 FY2020 4D comparative (originally 484.9).
  - FY2020: pre non-recurring costs (1,425.1 statutory AASB 16 basis).
  - FY2021-FY2023: Sonic presented no non-recurring items, so underlying = statutory.
  - FY2024: 1,602.2 = EBITDA before the West division gain (per FY2024/FY2025 4E). Sonic separately mentions ~A$14m acquisition/restructuring costs as a "normalisation" but does not exclude them from its underlying measure.
  - FY2025: 1,747.1 as restated in the FY2026 4E (excludes acquisition 4.8 and restructuring 17.3). The FY2025 4E itself showed no split.
  - FY2026: 1,933.1. It excludes net non-recurring items of −51.2: sale-and-leaseback gain +106.7, US debtors adjustment −33.0, Australian wage remediation −14.0, software intangibles impairment −82.8, acquisition −8.2, restructuring −13.6, digital transformation −6.3.
  - H1 periods from H1 FY2021 onward: no H1 split published, so H1 underlying = statutory. H1 items therefore fall into the derived H2 underlying figure: H1 FY2024 acquisition/restructuring costs ~0.2% of revenue (~A$9m), H1 FY2025 acquisition costs ~A$2m, H1 FY2026 acquisition costs ~A$8m (plus unquantified US restructuring). H2 underlying is overstated by these amounts.
- **ebit_underlying** = ebitda_underlying − d_and_a. **ebit_statutory** = Sonic's statutory EBITDA − d_and_a = PBT + net interest expense.
  - Non-recurring items, including the FY2026 A$82.8m intangible impairment and the gains, sit inside Sonic's statutory EBITDA.
  - Interest income is outside EBIT because it is netted in net interest expense.
  - Post-AASB 16 EBIT is before lease interest.
- **d_and_a** = income-statement depreciation (pre-FY2020 "depreciation and amortisation of physical assets", incl. finance-lease amortisation; from FY2020 incl. right-of-use depreciation) + amortisation of intangibles. Impairments are excluded.
- **net_finance_costs** = Sonic's "net interest expense" = borrowing costs expense − interest income (incl. lease interest from FY2020).
- **lease_interest**: blank before FY2020. Sonic never discloses half-year lease interest, so two proxies are used:
  - FY2020: statutory net interest less Sonic's "excluding AASB 16" net interest (H1 52.5 − 39.3 = 13.2; FY 106.9 − 78.5 = 28.4; H2 = 15.2). The FY2020 AR shows finance charges on capitalised leases of A$28.9m.
  - FY2021+: segment-note "allocated interest expense". Sonic states segment NPBT is after lease interest but before interest on debt and non-lease interest income.
    - H1 values come from the 4D: H1 FY2021 17.0 (from the H1 FY2022 comparative), 16.4, 18.4, 25.1, 30.8, 38.1.
    - FY values come from the annual report segment note: FY2021 32.9 (FY2022 AR comparative), 33.2, 39.5, 54.5, 66.7, 79.6.
    - H2 = FY − H1.
  - This allocated measure runs ~5-8% above the annual reports' "finance charges on capitalised leases": FY2021 31.0, FY2022 31.1, FY2023 37.6, FY2024 50.8, FY2025 62.0, FY2026 75.3.
- **npat_statutory**: profit attributable to members of Sonic Healthcare Limited.
- **operating_cash_flow**: net cash inflow from operating activities (Sonic's "cash generated from operations").
- **capex**: payments for PP&E + payments for intangibles (gross). FY2017 intangibles restated 72.2 → 75.8 and FY2020 98.2 → 89.1 in the following 4E; restated values used, and H2 is derived from them.
- **dividends_paid**: "Dividends paid to Company's shareholders (net of Dividend Reinvestment Plan)". Share buy-backs are excluded: A$302.5m in FY2022 and more in FY2023, which drove shares down from 479.7m to 468.3m.
- **net_debt_excl_leases** = current + non-current interest-bearing liabilities (pre-FY2020 incl. minor finance leases; from FY2020 lease liabilities are a separate line) − cash and cash equivalents.
  - Sonic's own "net interest bearing debt" is built from facility drawings and differs slightly, e.g. 30 Jun 2026 3,069 vs 3,064.7 here; 31 Dec 2025 3,600 vs 3,597.2; 30 Jun 2024 2,349 vs 2,342.9.
- **lease_liabilities**: current + non-current AASB 16 lease liabilities from H1 FY2020.
- **undrawn_facilities** = "Available funds / Available liquidity" from the 4D/4E debt facilities table less cash, i.e. undrawn committed bank facility headroom in A$ (half-yearly, A$m whole numbers).
  - Sonic nets drawings made in currencies outside the matching limit. 30 Jun 2020 = 175 after netting A$231m of AUD/GBP drawings; Dec 2024/Dec 2025 include negative CHF headroom of −130/−614.
- **shares_outstanding_m**: fully paid ordinary shares on issue at period end (contributed equity note).

## Restatements used (original → restated)
- FY2012 revenue 3,322.5 + other income 23.1 → revenue 3,345.6 (FY2013 4E).
- **FY2015** (FY2015 Annual Report / FY2016 4E): non-recurring items 13.8 → 36.1, statutory EBITDA 716.9 → 694.6, PBT 485.5 → 463.3, NPAT 363.3 → 347.7, equity 3,341.7 → 3,326.0. The ~€15m German KV debtor provision was booked after the 4E was released. It falls entirely in H2 FY2015 statutory EBIT. Underlying EBITDA 730.7 (4E) is unchanged.
- FY2019 underlying EBITDA 1,060.8 → 1,051.5 and H1 FY2019 484.9 → 480.4 (AASB 15 impact no longer excluded; FY2020 4E / H1 FY2020 4D).
- FY2025 underlying EBITDA: statutory 1,725.0 → 1,747.1 (FY2026 4E).
- Capex: FY2017 and FY2020 intangibles payments as above.

## Structural breaks (structural_break = 1)
- **H1 FY2016**: Medisupport (Switzerland, 2 Jul 2015) and KLD (Belgium, 3 Jul 2015) acquisitions; goodwill +A$622m.
- **H2 FY2019**: Aurora Diagnostics (USA) acquired 30 Jan 2019, funded by debt and a H1 FY2019 equity raising. H2 FY2019 statutory EBIT also contains the A$50.4m GLP Systems gain.
- **H1 FY2020**: AASB 16 adopted 1 Jul 2019 with no restatement of comparatives.
- **H1 FY2024**: wave of European acquisitions (SYNLAB Suisse/Medisyn, MLD, Diagnosticum, later Dr Risch, Pathologie Enge, Pathology Watch) adding ~A$655m annual revenue; goodwill +A$852m in H1 (+A$1,244m in FY2024).
- **H1 FY2026**: LADR Laboratory Group (Germany, 1 Jul 2025) and Cairo Diagnostics (USA); goodwill +A$838m.
- Not flagged:
  - COVID-19 testing surge FY2021-FY2022 and run-off FY2023-FY2024. Economic, not a break, but it dominates FY2021-FY2023 margins: COVID revenue H1 FY2022 A$1,343m, FY2022 A$2,429m, H1 FY2023 A$379m, FY2023 A$485m, H1 FY2024 A$39m.
  - AASB 15 (FY2019, −A$9.3m).
  - Labco Germany (Dec 2013) and the Healthscope WA/ACT pathology acquisitions (FY2013), judged moderate.
  - The USA West division sale (FY2024).

## Latest debt profile (FY2026 Annual Report, interest-rate risk and liquidity notes, pp.133-136)
- Gross borrowings excl. leases A$3,718.4m (balance sheet current 331.7 + non-current 3,386.7). This is bank loans 1,792.2 (variable) + USPP notes 1,925.3 (fixed coupon).
- Due within 12 months: A$331.7m (USPP 330.1 + minor).
- Due within 24 months: A$958.1m (adds bank loans of A$626.5m maturing in 1-2 years; no USPP in that bucket). In July 2026 Sonic signed a EUR245m facility to refinance EUR200m of bank debt maturing November 2026.
- Floating share ≈ 0.48: no interest rate swaps at 30 June 2026 or 2025. Sonic states fixed-rate USPP notes were ~52% of bank loans + USPP notes (2025: ~60%).
- Available liquidity A$1,633m (cash 654 + undrawn bank facilities 979); lease liabilities A$2,121.4m.

## Documents downloaded (data/sources/SHL/)
ASX announcement PDFs (https://www.asx.com.au/asxpdf/...); `.txt` files are pdftotext -layout extracts.
- asx_hy2012 Half Yearly Report and Accounts (Dec 2011): https://www.asx.com.au/asxpdf/20120221/pdf/424gzg211s7gc0.pdf
- asx_pf2012 Preliminary Final Report FY2012: https://www.asx.com.au/asxpdf/20120821/pdf/4284gy6n8mjdfm.pdf
- asx_hy2013: https://www.asx.com.au/asxpdf/20130219/pdf/42d3c1x83jnx4n.pdf
- asx_pf2013: https://www.asx.com.au/asxpdf/20130820/pdf/42hs18zk90b77z.pdf
- asx_hy2014: https://www.asx.com.au/asxpdf/20140218/pdf/42msj1lwhj9tc7.pdf
- asx_pf2014: https://www.asx.com.au/asxpdf/20140819/pdf/42rklmbw7nh66t.pdf
- asx_hy2015: https://www.asx.com.au/asxpdf/20150217/pdf/42wn3qg1hd2htm.pdf
- asx_pf2015: https://www.asx.com.au/asxpdf/20150818/pdf/430l1ctl9q2fql.pdf
- asx_hy2016: https://www.asx.com.au/asxpdf/20160217/pdf/43535hphdbsl6x.pdf
- asx_pf2016: https://www.asx.com.au/asxpdf/20160817/pdf/439cl7dntxnqg8.pdf
- asx_hy2017: https://www.asx.com.au/asxpdf/20170215/pdf/43g0fmc0trxfm4.pdf
- asx_pf2017: https://www.asx.com.au/asxpdf/20170816/pdf/43lfmzf8nbbttj.pdf
- asx_hy2018: https://www.asx.com.au/asxpdf/20180215/pdf/43rll1d14hqljk.pdf
- asx_pf2018: https://www.asx.com.au/asxpdf/20180816/pdf/43xcwsjw7m9mss.pdf
- asx_hy2019: https://www.asx.com.au/asxpdf/20190220/pdf/442rzwknxm0w27.pdf
- asx_pf2019: https://www.asx.com.au/asxpdf/20190820/pdf/447mhth1rqynp0.pdf
- asx_hy2020: https://www.asx.com.au/asxpdf/20200219/pdf/44f6xht15lmxss.pdf
- asx_pf2020: https://www.asx.com.au/asxpdf/20200820/pdf/44lpsf4vzxks6r.pdf
- asx_hy2021: https://www.asx.com.au/asxpdf/20210218/pdf/44srzhysgs0jhb.pdf
- asx_pf2021: https://www.asx.com.au/asxpdf/20210823/pdf/44zktjqh4hqy62.pdf
- asx_hy2022: https://www.asx.com.au/asxpdf/20220221/pdf/45659q6qxnpjtx.pdf
- asx_pf2022: https://www.asx.com.au/asxpdf/20220824/pdf/45d6711js5l65x.pdf
- asx_hy2023: https://www.asx.com.au/asxpdf/20230216/pdf/45lnrrfpw157zk.pdf
- asx_pf2023: https://www.asx.com.au/asxpdf/20230817/pdf/05sqpn7vs328kh.pdf
- asx_hy2024: https://www.asx.com.au/asxpdf/20240220/pdf/060kp3fb4njfs1.pdf
- asx_pf2024: https://www.asx.com.au/asxpdf/20240822/pdf/066x17lmz95cm9.pdf
- asx_hy2025: https://www.asx.com.au/asxpdf/20250220/pdf/06fqkxbvzhbtk7.pdf
- asx_pf2025: https://www.asx.com.au/asxpdf/20250821/pdf/06n4bmpfzlcw4w.pdf
- asx_hy2026: https://www.asx.com.au/asxpdf/20260219/pdf/06wgzj13bpcwy7.pdf
- asx_pf2026: https://www.asx.com.au/asxpdf/20260820/pdf/072zf1hqfn6sy8.pdf

Annual reports (Sonic investor site, base https://investors.sonichealthcare.com/FormBuilder/_Resource/_module/T8Ln_c4ibUqyFnnNe9zNRA/):
- ar2015.pdf: docs/Reports/AR/sonic-healthcare-limited-2015-annual-report-online.pdf (FY2015 restatement, OFR "EBITDA and non-recurring items")
- ar2020.pdf: docs/reports/fr/Annual-Report-2020-inc-financial-report.pdf
- ar2021.pdf: docs/Reports/AR/SHL_AnnualReport_2021.pdf
- ar2022.pdf: docs/Reports/AR/SHL_AnnualReport_2022.pdf
- ar2023.pdf: docs/Reports/AR/SHL_Annual_Report_2023.pdf
- ar2024.pdf: docs/Reports/AR/SHL_AnnualReport_2024.pdf
- ar2025.pdf: docs/Reports/AR/SHL_AnnualReport_2025.pdf
- ar2026.pdf: docs/Reports/AR/shl-annual-report-2026.pdf (segment note allocated interest; finance charges on capitalised leases; financial risk management note)

## v3 additions: KPIs, working capital, events, debt profile
Page references `p.N` are PDF page indices of the text extract.

### KPIs (`SHL_kpis.csv`)
- **laboratory_revenue / imaging_revenue / lab_revenue_anz|usa|europe.** A$m statutory revenue from the "Revenue breakdown" table in each Appendix 4D/4E.
  - Laboratory revenue is the sum of the Pathology/Laboratory lines (Australia, NZ, USA, Europe; ANZ combined from FY2020).
  - Imaging is the "Radiology"/"Imaging" line: Australia, plus NZ in FY2013–FY2014.
  - H2 = FY (4E) − H1 (4D), derived.
  - Segment naming changes: "Pathology" → "Laboratory" (FY2015) and "Imaging" → "Radiology" (FY2022). These are naming only.
  - Laboratory includes COVID-19 testing revenue (1H21–FY23 spike).
- **organic_revenue_growth_pct.** Group organic revenue growth at constant currency, as stated by the company (approximate "~" figures kept).
  - It is disclosed only for 1H18, 1H19, 1H20, 1H21, 1H22, 1H25 and 1H26.
  - Full-year figures are stored on the H2 row as `organic_revenue_growth_pct_fy`, because the company never reports H2-only growth: FY2015, FY2019, FY2020, FY2022, FY2025 and FY2026.
  - FY2021–FY2022 figures include COVID testing.
  - FY2023–FY2024 report only base-business (ex-COVID, working-day adjusted) organic growth, so those are stored as `organic_base_revenue_growth_pct` (H1) and `_fy` (H2).
- **Gaps:**
  - Group organic growth is missing for FY2012–FY2014, 1H15–1H17, FY2016–FY2018 and FY2021: only market/division organic rates are given in those periods.
  - FY2023–FY2024 group total organic growth is not stated.

### Working capital (`SHL_wc.csv`)
Current "Receivables", "Inventories" and "Payables" come from the consolidated balance sheet in each 4D/4E ($000 converted to A$m).

### Events (`SHL_events.csv`)
- **Included:**
  - Equity raises:
    - 13 Dec 2018 institutional placement, $600m at $19.50.
    - Share Purchase Plan announced 18 Dec 2018, $328m.
    - Neither discount is disclosed.
  - Aurora (US$540m EV), Medisupport ($391m) and LADR ($789m consideration incl. $371m scrip; announced 9 Dec 2024).
  - The November 2014 FY15 guidance downgrade (to 2–4% EBITDA growth from ~5%). The date is the AGM date; the filing states only "November 2014".
  - Goldschmidt → Newcombe CEO transition (20 Nov 2025).
  - FY2026 $82.8m software impairment.
- **Not found in any period:**
  - Dividend cuts. Interim and final DPS never fell; the FY2020 final was flat at 51c.
  - Agency rating actions: no rating is disclosed.
  - Covenant waivers.
- The Medisupport date is the completion date, not the announcement date.

### Debt profile (meta `debt_profile`)
- As at 30 June 2026 (AR2026 OFR).
- Drawn debt by maturity year is not disclosed, so `maturity_ladder` is empty. The facility-limit expiry schedule (local currency, by calendar year) is in `maturity_ladder_note`.
- Drawn = net debt excl. AASB 16 ($3,069m) + cash ($654m) = $3,723m.
- Covenants: bank net debt/EBITDA <3.5x; interest cover >3.25x; USPP gearing <55%.
- No credit rating is disclosed.
- `input_hedging` is not applicable.


## Cost structure (contract v4)
File: `SHL_costs.csv`. Sonic presents its consolidated income statement by nature. Every line comes from that statement (A$'000 converted to A$m, current-year column of that year's annual report), except as noted for occupancy and the acquisition-cost exclusions.

Added documents: the FY2012–FY2014 and FY2016–FY2019 (concise) annual reports were not held locally. They were downloaded from Sonic's investor site and saved as `data/sources/SHL/ar{2012,2013,2014,2016,2017,2018,2019}.pdf`, with `.txt` extracts made by `pdftotext -layout`:
- ar2012.pdf: https://investors.sonichealthcare.com/FormBuilder/_Resource/_module/T8Ln_c4ibUqyFnnNe9zNRA/docs/Reports/AR/sonic-healthcare-limited-2012-annual-report-online.pdf
- ar2013.pdf: https://investors.sonichealthcare.com/FormBuilder/_Resource/_module/T8Ln_c4ibUqyFnnNe9zNRA/docs/Reports/AR/sonic-healthcare-limited-2013-annual-report-online.pdf
- ar2014.pdf: https://investors.sonichealthcare.com/FormBuilder/_Resource/_module/T8Ln_c4ibUqyFnnNe9zNRA/docs/Reports/AR/sonic-healthcare-limited-2014-annual-report-online.pdf
- ar2016.pdf: https://investors.sonichealthcare.com/FormBuilder/_Resource/_module/T8Ln_c4ibUqyFnnNe9zNRA/docs/Reports/AR/sonic-healthcare-limited-2016-annual-report-online.pdf
- ar2017.pdf: https://investors.sonichealthcare.com/FormBuilder/_Resource/_module/T8Ln_c4ibUqyFnnNe9zNRA/docs/Reports/AR/sonic-healthcare-limited-2017-annual-report-online.pdf
- ar2018.pdf: https://investors.sonichealthcare.com/FormBuilder/_Resource/_module/T8Ln_c4ibUqyFnnNe9zNRA/docs/Reports/AR/sonic-healthcare-limited-2018-annual-report-online.pdf
- ar2019.pdf: https://investors.sonichealthcare.com/FormBuilder/_Resource/_module/T8Ln_c4ibUqyFnnNe9zNRA/docs/Reports/AR/sonic-healthcare-limited-2019-annual-report-online.pdf

Their income statements match the Appendix 4E statements line for line. FY2015 uses `ar2015.pdf` (it includes the post-4E German debtor provision).

- **total_expenses** = total revenue (incl. other income) − profit before tax − borrowing costs. This equals the sum of all operating expense lines (labour, consumables, leases/rent, depreciation, amortisation, repairs, transport, utilities, other). Other-income gains (FY2016 property, FY2019 GLP, FY2024 West division, FY2026 sale-and-leaseback) sit in revenue, not expenses, so they do not affect the total.
- **Exclusions**, where the filing puts them on a line:
  - acquisition-related costs inside "other expenses": FY2012 3.5, FY2013 2.8 (4E income-statement parenthetical), FY2014 2.1 (AR business combinations note);
  - the FY2026 82.8 "impairment loss on intangible assets" line.
  - Sonic's other non-recurring restructuring/acquisition costs (about 4–36 a year, e.g. FY2015 36.1 incl. the German debtor provision; FY2026 US debtors 33.0, wage remediation 14.0, acquisition/restructuring/digital 28.1) are quantified only in the results commentary and are not allocated to lines. They stay in the total and in whichever line holds them (≤1% of costs).
- **materials** = consumables used.
- **employee** = labour and related costs (incl. equity remuneration).
- **occupancy**:
  - to FY2019: operating lease rental expense;
  - FY2020–FY2022: the income-statement "lease expense" line (= note 4 total of short-term, low-value and variable leases);
  - FY2023–FY2026: lease expense and repairs were folded into "other expenses" on the face of the income statement, so the note 4 "total lease expense" figure is used. Note 4 is the "profit before income tax includes" breakdown of the same statement.
- **d_and_a** = depreciation (pre-FY2020 "depreciation and amortisation of physical assets", including finance-lease amortisation; from FY2020 including right-of-use depreciation) + amortisation of intangibles. This matches `SHL.csv` d_and_a.
- Utilities, transport, repairs and other stay in "other".

Blanks: none.

Year-to-year moves (no share moves more than 10 pp):
- FY2019 → FY2020: AASB 16 moves occupancy from 6.5% to 0.9% and D&A from 5.1% to 10.1%.
- FY2020 → FY2021: materials 18.6% → 23.7% as COVID-19 testing consumables surged. They fall back to 17.9% in FY2023 as COVID testing ended.

Latest year (FY2026): materials 18.1%, employee 53.4%, occupancy 0.7%, D&A 8.8%.

| FY | Source (PDF pages) |
|---|---|
| 2012 | SHL ar2012.pdf p.52 (Consolidated Income Statement); asx_pf2012.pdf p.9 (4E income statement, acquisition costs) |
| 2013 | SHL ar2013.pdf p.54 (Consolidated Income Statement); asx_pf2013.pdf p.9 (4E income statement, acquisition costs) |
| 2014 | SHL ar2014.pdf p.64 (Consolidated Income Statement); ar2014.pdf p.75 (acquisition costs) |
| 2015 | SHL ar2015.pdf p.66 (Consolidated Income Statement) |
| 2016 | SHL ar2016.pdf p.62 (Consolidated Income Statement) |
| 2017 | SHL ar2017.pdf p.64 (Consolidated Income Statement) |
| 2018 | SHL ar2018.pdf p.64 (Consolidated Income Statement) |
| 2019 | SHL ar2019.pdf p.64 (Consolidated Income Statement) |
| 2020 | SHL ar2020.pdf p.71 (Consolidated Income Statement); p.101 (note 4 Expenses) |
| 2021 | SHL ar2021.pdf p.69 (Consolidated Income Statement); p.96 (note 4 Expenses) |
| 2022 | SHL ar2022.pdf p.69 (Consolidated Income Statement); p.96 (note 4 Expenses) |
| 2023 | SHL ar2023.pdf p.69 (Consolidated Income Statement); p.96 (note 4 Expenses) |
| 2024 | SHL ar2024.pdf p.69 (Consolidated Income Statement); p.96 (note 4 Expenses) |
| 2025 | SHL ar2025.pdf p.69 (Consolidated Income Statement); p.96 (note 4 Expenses) |
| 2026 | SHL ar2026.pdf p.68 (Consolidated Income Statement); p.95 (note 4 Expenses) |

### Contracted services (v4.1)

- `contracted` = "Transportation" on the face of the consolidated income statement (by nature) already cited (specimen courier and transport costs); no new pages.
- No separate laboratory-services, outsourced-service, referral or subcontractor line is disclosed; consumables (`materials`) and other lines are not touched. Note 4 lists only finance costs, D&A, leases, superannuation, bad debts and repairs.
- Values (A$m from $'000): FY12 89.9; FY13 93.0; FY14 106.3; FY15 111.8; FY16 129.7; FY17 125.9; FY18 137.8; FY19 158.6; FY20 177.2; FY21 181.7; FY22 206.1; FY23 217.0; FY24 249.8; FY25 267.6; FY26 327.3 (3.3% of total expenses).
