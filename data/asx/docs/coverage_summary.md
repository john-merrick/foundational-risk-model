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
- Entity-API rows have no page count, so the short-document rule of the selection does not apply to them.

### Distress cases

`data/universe/distress_cases.csv`: 26 cases (44 events), each from the company's own ASX announcement (date,
headline, link); recapitalisations were confirmed by reading the announcement (lender debt write-down/conversion,
lender-led refinancing, creditor scheme or US chapter 11). Outcomes for every candidate, including exclusions (ELD,
PBG, VPG, CER) and cases that cannot be verified from ASX (FGE, NXS, LNC, PPX), are in
`data/universe/distress_candidates_status.csv`. ASX 200 membership of the cases since 2008 comes from the
project's candidate list and was not re-verified from an official index record. Delisted cases have no ASX listing
date on record, so their expected years start at FY2008 (or the first announcement).

### OCR

Documents whose embedded text is unreadable (`pdftotext` gives undecodable glyphs or nothing) were OCR'd with
tesseract (`arf.asx.cli ocr`; log `ocr.csv`, `index.csv` column `ocr`).
