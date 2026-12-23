# ASX half-year (H1) document coverage (generated 2026-12-16 by `arf.asx.docs.write_coverage_h1`)

Expected half-years: the first half of every fiscal year expected in `coverage.csv` (FY2008 onwards, see
`coverage_summary.md`). One interim report per ticker and fiscal year (`index_h1.csv`, `period=H1`): the half-year
financial report (Half Year Report / Interim Financial Report / Half Yearly Report and Accounts / Appendix 4D with
the half-year report), else an Appendix 4D or a results announcement only when its text contains at least
2 primary statements. `fiscal_year` is the fiscal year the half belongs to (half-year end parsed from
the document, matched to the full-year balance date 5-7 months later). 2990 documents indexed
(2990 downloaded, 128 OCR'd); 44 found half-years belong to fiscal years
not (yet) expected in `coverage.csv`. Row-level detail: `coverage_h1.csv`.

## By group

| group | tickers | expected | found | found_pct |
|---|---|---|---|---|
| bank | 7 | 121 | 112 | 92.6 |
| divfin | 25 | 350 | 314 | 89.7 |
| insurer | 8 | 139 | 125 | 89.9 |
| nonfin | 168 | 2492 | 2170 | 87.1 |
| reit | 17 | 242 | 225 | 93.0 |
| total | 225 | 3344 | 2946 | 88.1 |

## Current constituents vs distress cases

| kind | tickers | expected | found | found_pct |
|---|---|---|---|---|
| current | 200 | 3156 | 2785 | 88.2 |
| distress | 25 | 188 | 161 | 85.6 |
| total | 225 | 3344 | 2946 | 88.1 |

## By fiscal year

| fiscal_year | tickers | expected | found | found_pct |
|---|---|---|---|---|
| 2008 | 145 | 145 | 109 | 75.2 |
| 2009 | 145 | 145 | 116 | 80.0 |
| 2010 | 149 | 149 | 121 | 81.2 |
| 2011 | 158 | 158 | 125 | 79.1 |
| 2012 | 161 | 161 | 130 | 80.7 |
| 2013 | 167 | 167 | 134 | 80.2 |
| 2014 | 173 | 173 | 145 | 83.8 |
| 2015 | 177 | 177 | 146 | 82.5 |
| 2016 | 177 | 177 | 158 | 89.3 |
| 2017 | 181 | 181 | 163 | 90.1 |
| 2018 | 183 | 183 | 171 | 93.4 |
| 2019 | 182 | 182 | 173 | 95.1 |
| 2020 | 187 | 187 | 174 | 93.0 |
| 2021 | 194 | 194 | 183 | 94.3 |
| 2022 | 198 | 198 | 185 | 93.4 |
| 2023 | 198 | 198 | 184 | 92.9 |
| 2024 | 199 | 199 | 184 | 92.5 |
| 2025 | 202 | 202 | 185 | 91.6 |
| 2026 | 168 | 168 | 160 | 95.2 |
| total | 225 | 3344 | 2946 | 88.1 |

## Reasons for missing expected half-years

| reason | half_years |
|---|---|
| former_code_history_unavailable_before | 193 |
| no_half_year_document_headline | 122 |
| announcement_history_starts | 48 |
| candidates_rejected | 24 |
| no_announcements | 11 |

Reasons: `no_half_year_document_headline` - announcements exist in the 100 days after the half-year end but
none is classified as a half-year report / Appendix 4D / results document (e.g. US filers lodging only 10-Q
quarterly reports, or results packs shorter than 15 pages); `candidates_rejected` - candidates were downloaded but
had fewer than 2 primary statements in their text (results releases, 4D cover sheets), were
full-year documents, or were same-day companion statements without a half-year end in their text; `former_code_history_unavailable_before_<date>` / `announcement_history_starts_<date>` /
`no_announcements_<from>_to_<to>` - announcement history gaps (as in `coverage_summary.md`);
`selected_not_downloaded` - the PDF could not be downloaded.

## Tickers with most missing expected half-years

| ticker | expected | found | missing |
|---|---|---|---|
| JHX | 19 | 1 | 18 |
| VAU | 19 | 2 | 17 |
| RMD | 19 | 3 | 16 |
| NWS | 14 | 1 | 13 |
| OBM | 19 | 7 | 12 |
| PRN | 19 | 7 | 12 |
| SIG | 19 | 9 | 10 |
| EVT | 19 | 9 | 10 |
| GDG | 18 | 8 | 10 |
| QIN | 10 | 0 | 10 |
| PNI | 19 | 10 | 9 |
| SPK | 19 | 11 | 8 |
| CWY | 19 | 11 | 8 |
| ARB | 19 | 11 | 8 |
| CIA | 18 | 11 | 7 |
| CMM | 17 | 10 | 7 |
| ZIP | 16 | 9 | 7 |
| ALX | 16 | 9 | 7 |
| AGL | 19 | 12 | 7 |
| QUB | 18 | 12 | 6 |
| BOQ | 19 | 14 | 5 |
| AMC | 19 | 14 | 5 |
| ALQ | 19 | 14 | 5 |
| IFT | 15 | 10 | 5 |
| ARI | 8 | 3 | 5 |

## Selected document types

| doc_type | documents |
|---|---|
| half_year_report | 2545 |
| half_year_results | 259 |
| appendix_4d | 186 |

## Selection flags

| flag | documents |
|---|---|
| also_lodged | 216 |
| fy_end_not_indexed | 90 |
| rejected | 41 |
| h1_end_mismatch_fye | 19 |
| later_short_doc | 15 |
| companion_headline | 13 |
| lodged_after_period_end | 9 |
| correction_headline | 9 |
| fy_provisional | 8 |

Flags: `fy_end_not_indexed` - fiscal year from the ticker's year-end month (no indexed annual report for that year);
`h1_end_mismatch_fye(MM)` - the half-year end is not ~6 months before the usual year-end month (change of balance
date, transitional period): check before use; `lodged_<n>d_after_period_end` - lodged outside 0-150 days after the
half-year end; `fy_provisional` - no half-year end parsed from the text (fiscal year from the lodgement date);
`rejected` - other candidates of that half-year dropped (see reasons above).

<!-- notes: kept when the tables above are regenerated -->
