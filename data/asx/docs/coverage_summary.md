# ASX document coverage (generated 2026-12-16 by `arf.asx.docs.write_coverage`)

Universe: 225 tickers (200 current ASX 200 constituents,
25 historical distress cases). Expected fiscal years per ticker: from the later of FY2008
and the first full fiscal year after listing, to the latest fiscal year reported (or due, 120 days after
year end, while the company was still announcing); for distress cases, years ending after the first administration,
receivership or liquidation are not expected. One primary document per ticker-year (`index.csv`); 31 index
rows were OCR'd (`ocr=1`, see `ocr.csv`). Row-level detail: `coverage.csv`.

## By group

| group | tickers | expected | found | found_pct |
|---|---|---|---|---|
| bank | 7 | 121 | 121 | 100.0 |
| divfin | 25 | 350 | 322 | 92.0 |
| insurer | 8 | 139 | 129 | 92.8 |
| nonfin | 168 | 2492 | 2323 | 93.2 |
| reit | 17 | 242 | 232 | 95.9 |
| total | 225 | 3344 | 3127 | 93.5 |

## Current constituents vs distress cases

| kind | tickers | expected | found | found_pct |
|---|---|---|---|---|
| current | 200 | 3156 | 2961 | 93.8 |
| distress | 25 | 188 | 166 | 88.3 |
| total | 225 | 3344 | 3127 | 93.5 |

## By fiscal year

| fiscal_year | tickers | expected | found | found_pct |
|---|---|---|---|---|
| 2008 | 145 | 145 | 120 | 82.8 |
| 2009 | 145 | 145 | 124 | 85.5 |
| 2010 | 149 | 149 | 130 | 87.2 |
| 2011 | 158 | 158 | 136 | 86.1 |
| 2012 | 161 | 161 | 136 | 84.5 |
| 2013 | 167 | 167 | 147 | 88.0 |
| 2014 | 173 | 173 | 153 | 88.4 |
| 2015 | 177 | 177 | 160 | 90.4 |
| 2016 | 177 | 177 | 164 | 92.7 |
| 2017 | 181 | 181 | 171 | 94.5 |
| 2018 | 183 | 183 | 179 | 97.8 |
| 2019 | 182 | 182 | 179 | 98.4 |
| 2020 | 187 | 187 | 186 | 99.5 |
| 2021 | 194 | 194 | 193 | 99.5 |
| 2022 | 198 | 198 | 196 | 99.0 |
| 2023 | 198 | 198 | 194 | 98.0 |
| 2024 | 199 | 199 | 197 | 99.0 |
| 2025 | 202 | 202 | 198 | 98.0 |
| 2026 | 168 | 168 | 164 | 97.6 |
| total | 225 | 3344 | 3127 | 93.5 |

## Reasons for missing expected ticker-years

| reason | ticker_years |
|---|---|
| former_code_history_unavailable_before | 175 |
| no_full_year_document_headline | 32 |
| no_announcements | 10 |

Reasons: `former_code_history_unavailable_before_<date>` - the ticker changed ASX code and the announcement history
under the former code is not served by ASX before that date; `announcement_history_starts_<date>` - ASX lists no
announcements for the code before that date (no code change identified); `no_announcements_<from>_to_<to>` - no
announcement at all in the lodgement window (history gap); `no_full_year_document_headline` - announcements exist
but none is classified as an annual report / Appendix 4E / full-year statements; `selected_not_downloaded` - the
document was selected but the PDF could not be downloaded.

## Tickers with most missing expected years

| ticker | expected | found | missing |
|---|---|---|---|
| VAU | 19 | 3 | 16 |
| PRN | 19 | 7 | 12 |
| OBM | 19 | 8 | 11 |
| SIG | 19 | 9 | 10 |
| GDG | 18 | 9 | 9 |
| QIN | 10 | 1 | 9 |
| PNI | 19 | 11 | 8 |
| EVT | 19 | 11 | 8 |
| CWY | 19 | 11 | 8 |
| ALX | 16 | 9 | 7 |
| SPK | 19 | 12 | 7 |
| ZIP | 16 | 9 | 7 |
| ARB | 19 | 12 | 7 |
| AGL | 19 | 12 | 7 |
| CMM | 17 | 11 | 6 |
| ALQ | 19 | 14 | 5 |
| CIA | 18 | 13 | 5 |
| EVN | 19 | 15 | 4 |
| VAH | 12 | 8 | 4 |
| HUB | 18 | 14 | 4 |
| ARI | 8 | 4 | 4 |
| CAR | 16 | 12 | 4 |
| L1G | 19 | 15 | 4 |
| IFT | 15 | 11 | 4 |
| BJY | 19 | 16 | 3 |

<!-- notes: kept when the tables above are regenerated -->

## Notes

### ASX terms of use for announcement PDFs

Every announcement PDF is reached through ASX's terms page
(`https://www.asx.com.au/asx/v2/statistics/displayAnnouncement.do?display=pdf&idsId={ids_id}`, the `url` column of
`index.csv`). The page reads (text as served on 2026-12-16):

> "Real time company announcements are freely available on our site for investors' private and personal use. A
> distinction is drawn however where use is for a 'commercial' as opposed to 'private or personal' purpose. Should
> you wish to access and use this information for a commercial purpose, the express written authority of ASX is
> required."

It lists as professional or commercial use, among others, "You are seeking to access and use the information in
connection with any trade or business" and "You are employed by a bank, insurance company, fund or asset manager or
other organisation to perform functions related to trading or investment in financial products and you are
accessing and using the information in connection with your employment", and asks the user to confirm: "I confirm
that any content I access will not be used for any commercial purpose in the context as explained above, without
the express written authority of ASX." The page also refers to the ASX General Conditions
(http://www.asx.com.au/legal/general_conditions.htm). Whether this model is commercial use, and so needs ASX's
written authority, has to be decided by the project owner; queries go to info@asx.com.au.

Documents filed under a former ASX code are not served by that page ("Sorry, cannot display PDF"); they were
downloaded from the ASX website's company-research API file route
(`https://asx.api.markitdigital.com/asx-research/1.0/file/{documentKey}`, the `url` of those rows), which serves
the same lodged documents.

### Former ASX codes

`data/universe/code_changes.csv` lists 44 code changes of universe tickers since 2008, each from ASX's official
code-change list (current page for 2018 onwards; Wayback snapshots of the yearly ASX pages for 2008-2017) and, where
one exists, the company's own announcement. History under the former code comes from the ASX company-research API,
which only holds it for some entities (from late 2008):

- Available: CTX (Ampol, to 2019-05-29; nothing between 2019-05-29 and the switch to ALD, so FY2019 is missing),
  DRG (Bellevue Gold), MFG (Barrenjoey), IPL (Dyno Nobel), PTM (L1 Group), SCP (Region), SVW (SGH), ASK (Storage
  King), WPL (Woodside), SQ2 (Block), Z1P (Zip), MQA (Atlas Arteria, only 2009-01 to 2010-02).
- Not available (no entity-API items before the change): AGK, CPB, ARP, QRN, HWI, CRZ, MAB, TIX, MGY, MCW, TPI,
  CAH, AHD, ACK, INQ, IFZ, MYT, EGS, FTN, WIG, ASL, SIP, TEL, FDC, RRE, ZML; KIL (QUB) and RED (VAU) because the
  companies were delisted in 2026; OST (Arrium), VBA (Virgin Australia), TFC (Quintis) and MFS (Octaviar) because
  the companies are delisted. These years show as `former_code_history_unavailable_before_<date>`.
- Entity-API rows have no page count in the list; once a document is downloaded its page count is taken from the
  page text, so short notices (e.g. one-page "annual report" covers) are dropped at the next selection round.
- MQA (Atlas Arteria) history covers only 2009-01 to 2010-02 and DRG (Bellevue Gold) ends 2015-12, so their later
  pre-change years show as `no_announcements_<from>_to_<to>`.

### Distress cases

`data/universe/distress_cases.csv`: 26 cases (44 events), each from the company's own ASX announcement (date,
headline, link); recapitalisations were confirmed by reading the announcement (lender debt write-down/conversion,
lender-led refinancing, creditor scheme or US chapter 11). Outcomes for every candidate, including exclusions (ELD,
PBG, VPG, CER) and cases that cannot be verified from ASX (FGE, NXS, LNC, PPX), are in
`data/universe/distress_candidates_status.csv`. ASX 200 membership of the cases since 2008 comes from the
project's candidate list and was not re-verified from an official index record. Delisted cases have no ASX listing
date on record, so their expected years start at FY2008 (or the first announcement when no code change is known).
Three cases have no full-year document for FY2008 or later because they failed before lodging one: A.B.C. Learning
(ABS, FY June 2008), Babcock & Brown (BNB, FY December 2008) and Octaviar (OCV, FY June 2008); their events are in
`distress_cases.csv` but they contribute no statements.

### OCR

Documents whose embedded text is unreadable (`pdftotext` gives undecodable glyphs or nothing) were OCR'd with
tesseract (`arf.asx.cli ocr`; log `ocr.csv`, `index.csv` column `ocr`): 31 documents. Each page is rendered at 200 dpi
and read with `--psm 4`; only pages whose own text is unreadable are replaced. Documents over 200 pages are first
read at 80 dpi and only the span from just before the first primary statement to just after the last located
statement/key note (`arf.extract.locate`) is OCR'd (one document: NEM FY2025, pages 110-191).

### Selection change in this pass

Headlines of full statement packs lodged as "results" (e.g. "QBE 2010 Results", "Infratil Limited Results for the
Year Ended 31 March 2018", Meridian/Summerset/Origin/F&P full-year results packs) are now candidates of the lowest
rank (`kind=results_doc`, used only when at least 40 pages and nothing better was lodged), and "Newsletter" no longer
excludes a headline that names the annual report (APA FY2008-2016 now take the annual report). This added 59
index rows (58 new ticker-years) and replaced the document of 6 ticker-years.
