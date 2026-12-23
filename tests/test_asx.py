"""Tests for the ASX document pipeline (arf.asx): list parsing, headline classification, fiscal-year assignment,
document preference. Fixtures are trimmed copies of real ASX pages / report pages saved on 2026-12-16."""
from datetime import date
from pathlib import Path

import pytest

from arf.asx.announcements import parse_page
from arf.asx.docs import (classify, coverage_rows, doc_type, infer_fye_month, parse_period_end, part_number,
                          provisional_fy, select_ticker)
from arf.asx.universe import group_for

FIX = Path(__file__).parent / "fixtures" / "asx"


def test_parse_code_year_page():
    p = parse_page((FIX / "announcements_WES_2015.html").read_text())
    assert (p.company, p.code, p.delisted, p.other_issuer_ids) == ("WESFARMERS LIMITED", "WES", "", [])
    first = p.rows[0]
    assert first == {
        "code": "WES", "date": "2015-11-27", "time": "14:20", "price_sensitive": 0,
        "headline": "Appendix 3B - Employee Share Plans", "pages": 8, "ids_id": "01690480",
        "url": "https://www.asx.com.au/asx/v2/statistics/displayAnnouncement.do?display=pdf&idsId=01690480"}
    ps = [r for r in p.rows if r["price_sensitive"]]
    assert [(r["date"], r["headline"]) for r in ps] == [
        ("2015-10-22", "Quarterly Statement of Production, Development & Exploration")]


def test_parse_delisted_issuer_page():
    p = parse_page((FIX / "announcements_issuer7756_2016.html").read_text())
    assert p.code == "ARI" and p.company == "A.C.N. 004 410 833 LIMITED"
    assert p.delisted == "2019-04-08"
    assert p.other_issuer_ids == ["20815"]  # the code's later holder
    assert p.rows[2]["headline"] == "Group Companies Enter Into Deeds of Company Arrangement"
    assert p.rows[0]["time"] == "16:27"


def test_parse_unknown_code_page():
    p = parse_page((FIX / "announcements_WPL_2010_nomatch.html").read_text())
    assert not p.code_matched and p.rows == []


@pytest.mark.parametrize("headline,kind", [
    ("2015 Annual Report", "annual_report"),
    ("Annual Report to shareholders", "annual_report"),
    ("Annual Financial Report", "annual_report"),
    ("2020 Annual Report and date of 2021 Annual General Meeting", "annual_report"),
    ("2015 Annual Reports, Notice of AGM and Proxy Form", "annual_report"),
    ("Notice of AGM, Proxy form and Concise 2009 Annual Report", "annual_report_concise"),
    ("Annual Report on Form 10-K for year ended December 31, 2024", "annual_report_sec"),
    ("App 4E - Preliminary Final Report and 2015 Full-year Results", "appendix_4e"),
    ("Appendix 4E and Full Year Statutory Accounts", "appendix_4e"),
    ("Preliminary Final Report", "preliminary_final"),
    ("Financial Report year ended 30 June 2015", "full_year_statements"),
    ("AIA - FY19 Financial Statements", "full_year_statements"),
    ("AIA - FY22 Annual Results", "results_doc"),
    ("QBE 2010 Results", "results_doc"),
    ("Infratil Limited Results for the Year Ended 31 March 2018", "results_doc"),
    ("Annual Report, Sustainability Report and Newsletter", "annual_report"),
    ("Results of Meeting", None),
    ("2019 Drilling Results", None),
    ("Half Yearly Report and Accounts", None),
    ("Appendix 4D and Half-Year Financial Report", None),
    ("Notice of Annual General Meeting/Proxy Form", None),
    ("Wesfarmers 2015 Online Sustainability Report Released", None),
    ("Corporate Governance Statement and Appendix 4G", None),
    ("US Financial Reporting Requirements", None),
    ("2017 Annual Results presentation", None),
    ("AIA - FY19 Annual Results Announcement", None),
])
def test_classify(headline, kind):
    assert classify(headline) == kind


def test_doc_type_and_parts():
    assert doc_type("annual_report_concise") == "annual_report"
    assert doc_type("results_doc") == "full_year_statements"
    assert part_number("2012 Annual Report - Part 2") == 2
    assert part_number("Annual Report (1 of 3)") == 1
    assert part_number("2015 Annual Report") is None


def test_fye_inference_and_provisional_fy():
    # Life360: Appendix 4E in Feb/Mar, annual report Mar/Apr (December year end; real lodgement dates)
    life360 = [("appendix_4e", date(2020, 2, 27)), ("appendix_4e", date(2021, 2, 25)),
               ("annual_report", date(2021, 3, 31)), ("appendix_4e", date(2023, 3, 24)),
               ("annual_report", date(2023, 3, 31)), ("appendix_4e", date(2024, 3, 1)),
               ("annual_report", date(2025, 4, 17))]
    assert infer_fye_month(life360) == 12
    assert provisional_fy(12, date(2021, 3, 31)) == 2020
    # Wesfarmers: 4E in August, annual report in September/October (June year end)
    wes = [("appendix_4e", date(2015, 8, 20)), ("annual_report", date(2015, 9, 29)),
           ("appendix_4e", date(2016, 8, 18)), ("annual_report", date(2016, 10, 3))]
    assert infer_fye_month(wes) == 6
    assert provisional_fy(6, date(2015, 9, 29)) == 2015
    # ALS: March year end, annual report lodged in June
    assert provisional_fy(3, date(2013, 6, 28)) == 2013


def test_period_end_from_text_prefers_current_year():
    pages = [(FIX / f"4DX_FY2026_page{p}.txt").read_text() for p in ("0037", "0051", "0096")]
    assert parse_period_end(pages, date(2026, 9, 24)) == ("2026-06-30", 5)
    # a date on/after lodgement cannot be the reporting period of that document
    assert parse_period_end(pages, date(2026, 6, 30))[0] == "2025-06-30"


def _cand(date_s, headline, pages, ids):
    kind = classify(headline)
    return {"code": "AIA", "date": date_s, "time": "", "price_sensitive": "0", "headline": headline,
            "pages": str(pages), "ids_id": ids, "url": "", "ticker": "AIA", "kind": kind,
            "d": date.fromisoformat(date_s), "part": part_number(headline)}


def test_selection_prefers_full_statements_over_short_annual_review():
    # Auckland Airport FY2017 (real lodgements): 21-page 'Annual Report' review + 94-page financial statements
    cands = [_cand("2017-08-23", "2017 Annual Report", 21, "01886894"),
             _cand("2017-08-23", "2017 Financial Statements", 94, "01886895"),
             _cand("2018-08-23", "2018 Annual Report", 140, "X2018")]
    rows = select_ticker("AIA", cands, {})
    fy17 = [r for r in rows if r["fiscal_year"] == 2017]
    assert [(r["ids_id"], r["doc_type"]) for r in fy17] == [("01886895", "full_year_statements")]


def test_selection_prefers_annual_report_then_latest_full_relodgement():
    cands = [_cand("2015-08-20", "App 4E - Preliminary Final Report and 2015 Full-year Results", 60, "A"),
             _cand("2015-09-29", "2015 Annual Report", 140, "B"),
             _cand("2015-10-05", "2015 Annual Report - Correction", 140, "C"),
             _cand("2015-10-07", "2015 Annual Report - Addendum", 2, "D")]
    rows = select_ticker("WES", cands, {"C": {"period_end": "2015-06-30"}})
    assert [(r["fiscal_year"], r["ids_id"], r["period_end"]) for r in rows] == [(2015, "C", "2015-06-30")]
    assert "also_lodged=B" in rows[0]["flags"]


def test_selection_uses_period_end_from_text():
    # a report whose text says the year ended 31 December 2019 is FY2019 whatever the lodgement pattern suggests
    cands = [_cand("2020-06-30", "Annual Report", 80, "L"), _cand("2021-03-15", "Annual Report", 80, "M")]
    rows = select_ticker("X", cands, {"L": {"period_end": "2019-12-31"}, "M": {"period_end": "2020-12-31"}})
    assert [(r["fiscal_year"], r["ids_id"]) for r in rows] == [(2019, "L"), (2020, "M")]
    assert "lodged_182d_after_period_end" not in rows[0]["flags"]


def test_selection_long_sec_form_does_not_displace_annual_report():
    # BHP FY2022 (real lodgements): 248-page annual report, then the 1,098-page Form 20-F
    cands = [_cand("2022-09-06", "BHP Annual Report 2022", 248, "AR"),
             _cand("2022-09-07", "2022 US Annual Report (Form 20-F)", 1098, "F20")]
    rows = select_ticker("BHP", cands, {"AR": {"period_end": "2022-06-30"}, "F20": {"period_end": "2022-06-30"}})
    assert [(r["fiscal_year"], r["ids_id"]) for r in rows] == [(2022, "AR")]


@pytest.mark.parametrize("ig,group", [
    ("Banks", "bank"), ("Insurance", "insurer"), ("Equity Real Estate Investment Trusts (REITs)", "reit"),
    ("Financial Services", "divfin"), ("Real Estate Management & Development", "nonfin"), ("Materials", "nonfin"),
    ("Not Applic", "nonfin")])
def test_group_mapping(ig, group):
    assert group_for(ig) == group


def _cov(listed, have, ann_dates, stop=""):
    import pandas as pd
    from types import SimpleNamespace
    u = SimpleNamespace(ticker="T", group="nonfin", listed_date=listed, former_codes="")
    idx = pd.DataFrame([{"fiscal_year": str(y), "period_end": f"{y}-06-30", "doc_type": "annual_report",
                         "ids_id": f"i{y}", "path": "p"} for y in have])
    return {r["fiscal_year"]: (r["expected"], r["status"]) for r in coverage_rows(u, idx, ann_dates, stop)}


def test_coverage_expected_years_start_at_first_full_fy_after_listing():
    # listed 15 Dec 2019, June year end: FY2020 is partial, first full fiscal year is FY2021
    cov = _cov("2019-12-15", [2021, 2022], ["2019-12-15", "2026-12-10"])
    assert cov[2020] == (0, "not_expected") and cov[2021] == (1, "found")
    assert cov[2023] == (1, "missing")  # due and the company still announcing
    assert cov[2026] == (1, "missing")  # June 2026 report was due by October 2026


def test_coverage_stops_after_insolvency_only_for_delisted_companies():
    gone = _cov("2005-01-01", [2008, 2015], ["2007-01-02", "2019-04-08"], stop="2016-04-07")
    assert gone[2016] == (0, "not_expected") and gone[2014] == (1, "missing")
    alive = _cov("2005-01-01", [2008, 2015], ["2007-01-02", "2026-12-10"], stop="2017-07-03")
    assert alive[2018] == (1, "missing")  # still listed after a DOCA: later years are expected


# ---- half-year (interim) reports, SPEC_v2 §5 ---------------------------------------------------------------------
from arf.asx import docs as asx_docs  # noqa: E402
from arf.asx.docs import (classify_h1, coverage_rows_h1, h1_fiscal_year, parse_h1_end,  # noqa: E402
                          select_ticker_h1)

FIX_H1 = Path(__file__).parent / "fixtures" / "asx_h1"


@pytest.mark.parametrize("headline,kind", [  # real ASX headlines
    ("Half Yearly Report and Accounts", "h1_report"),
    ("Appendix 4D and Half-Year Financial Report", "h1_report"),
    ("Westpac 2009 Interim Financial Report", "h1_report"),
    ("Half-year Report Incorporating Appendix 4D", "h1_report"),
    ("BOQ_Profit Announcement_HY2010", "h1_results"),
    ("HY16 Directors Report and Consolidated Financial Report", "h1_report"),
    ('1H FY2019 Appendix 4D, Directors\' Report & Financial Report', "h1_report"),
    ("Appendix 4D", "appendix_4d"),
    ("Results Half Year 31 December 2015 and Appendix 4D", "appendix_4d"),
    ("CBA 2010 Interim Results PA Document", "h1_results"),
    ("Financial Results & Outlook Half Year Ended 31 December 2017", "h1_results"),
    ("Contact Energy - 2019 Interim Results", "h1_results"),
    ("Half Year Results Presentation", None),
    ("ANZ 2017 Half Year Results Investor Discussion Pack", None),
    ("Half Year Results Media Release", None),
    ("Interim Dividend Announcement", None),
    ("Half Year Results Announcement Date", None),
    ("Santos reports 3 percent lift in first half profit to A271m", None),
    ("CBA PA Half Year 311211 - Changes to comparative information", None),
    ("ANZ response to FSI Interim Report", None),
    ("2015 Annual Report", None),
    ("Q2 FY17 Results Materials", None),
])
def test_classify_h1(headline, kind):
    assert classify_h1(headline) == kind


def test_h1_end_from_text():
    sto = (FIX_H1 / "STO_H1FY2009_page0005.txt").read_text()  # 'FOR THE SIX MONTHS ENDED 30 JUNE 2009'
    bhp = (FIX_H1 / "BHP_H1FY2010_page0021.txt").read_text()  # 'for the half-year ended 31 December 2009'
    assert parse_h1_end([sto], date(2009, 8, 20)) == ("2009-06-30", 1)
    assert parse_h1_end([bhp], date(2010, 2, 10)) == ("2009-12-31", 1)
    assert parse_h1_end([bhp], date(2009, 12, 31)) == ("", 0)  # not before lodgement


@pytest.mark.parametrize("h1_end,fy_ends,fye,fy,flags", [
    ("2015-12-31", ["2015-06-30", "2016-06-30"], 6, 2016, []),  # June year end: half to Dec 2015 is FY2016
    ("2015-06-30", ["2014-12-31", "2015-12-31"], 12, 2015, []),  # December year end: half to June 2015 is FY2015
    ("2014-03-31", ["2013-09-30", "2014-09-30"], 9, 2014, []),  # bank, September year end
    ("2016-01-03", ["2016-06-26"], 6, 2016, []),  # 52-week half ending in January
    ("2026-12-31", [], 6, 2027, ["fy_end_not_indexed"]),
    ("2015-09-30", ["2015-06-30", "2016-06-30"], 6, 2016, ["h1_end_mismatch_fye(06)"]),
    ("2015-06-30", ["2015-06-30"], 6, 2015, ["h1_end_is_fy_end", "h1_end_mismatch_fye(06)"]),
])
def test_h1_fiscal_year(h1_end, fy_ends, fye, fy, flags):
    assert h1_fiscal_year(date.fromisoformat(h1_end), [date.fromisoformat(d) for d in fy_ends], fye) == (fy, flags)


def _h1cand(date_s, headline, pages, ids, code="BHP"):
    return {"code": code, "date": date_s, "time": "", "price_sensitive": "0", "headline": headline,
            "pages": str(pages), "ids_id": ids, "url": "", "ticker": code, "kind": classify_h1(headline),
            "d": date.fromisoformat(date_s), "part": None}


def test_h1_selection_rejects_candidates_without_statements():
    # BHP H1 FY2009 (real lodgement 2009-02-04): the results document carries the statements; a same-period
    # 'Half Yearly Report' whose text has no primary statements gives way to it
    cands = [_h1cand("2009-02-04", "BHP Billiton Results for Half Year Ended 31 December 2008", 36, "00924549"),
             _h1cand("2009-02-05", "Half Yearly Report", 12, "SHORT")]
    stats = {"00924549": {"period_end": "2008-12-31", "words_per_1k": "15.0", "statements": "3"},
             "SHORT": {"period_end": "2008-12-31", "words_per_1k": "15.0", "statements": "0"}}
    rows, rejected = select_ticker_h1("BHP", cands, stats, [date(2008, 6, 30), date(2009, 6, 30)], 6)
    assert [(r["fiscal_year"], r["ids_id"], r["doc_type"], r["period"]) for r in rows] == [
        (2009, "00924549", "half_year_results", "H1")]
    assert rejected == {2009: ["SHORT:without_statements"]} and "rejected=SHORT:without_statements" in rows[0]["flags"]
    # before download (no text statistics) the full report is preferred and the fiscal year is provisional
    rows, _ = select_ticker_h1("BHP", cands, {}, [], 6)
    assert [(r["fiscal_year"], r["ids_id"]) for r in rows] == [(2009, "SHORT")]
    assert rows[0]["flags"].startswith("fy_provisional")


def test_h1_companion_statements_lodged_with_half_year_documents(tmp_path, monkeypatch):
    # Suncorp 2009-02-24 (real headlines): the statements are 'Consolidated Financial Report' with no period hint;
    # BHP 2009-09-23: single-entity full-year accounts lodged with a 'Notice of Interim Dividend' are not candidates
    ann = tmp_path / "ann"
    ann.mkdir()
    (ann / "SUN.csv").write_text(
        "code,date,time,price_sensitive,headline,pages,ids_id,url\n"
        "SUN,2009-02-24,,0,Appendix 4D,7,a,\nSUN,2009-02-24,,0,Consolidated Financial Report,19,b,\n"
        "SUN,2009-02-24,,0,Media Release,4,c,\nSUN,2009-02-24,,0,Half Year Results 2009,17,d,\n"
        "SUN,2009-03-02,,0,Consolidated Financial Report,19,e,\n"
        "SUN,2009-09-23,,0,BHP Billiton Limited Single Entity Accounts Y/E 30 June 2009,44,f,\n"
        "SUN,2009-09-23,,0,BHP Billiton - Notice of Interim Dividend,1,g,\n")
    monkeypatch.setattr(asx_docs, "ANN_DIR", ann)
    got = {c["ids_id"]: c["kind"] for c in asx_docs.candidates_h1("SUN", ["SUN"])}
    assert got == {"a": "appendix_4d", "b": "h1_report", "d": "h1_results"}


def test_h1_coverage_expects_halves_of_expected_fiscal_years():
    import pandas as pd
    cov = pd.DataFrame([{"ticker": "T", "group": "nonfin", "fiscal_year": str(y), "period_end": f"{y}-06-30",
                         "expected": e, "status": "", "detail": d} for y, e, d in
                        [(2013, "0", "before_first_full_fy_after_listing_2013-01-01"), (2014, "1", ""), (2015, "1", ""),
                         (2016, "1", "")]])
    idx = pd.DataFrame([{"ticker": "T", "fiscal_year": "2014", "period_end": "2013-12-31",
                         "doc_type": "half_year_report", "ids_id": "h14", "path": "p"},
                        {"ticker": "T", "fiscal_year": "2017", "period_end": "2016-12-31",
                         "doc_type": "half_year_report", "ids_id": "h17", "path": "p"}])
    rows = coverage_rows_h1(cov, idx, {2015: "2015-06-28"}, ["2013-02-01", "2015-02-10", "2016-09-01"],
                            {2016: ["x:without_statements"]})
    got = {r["fiscal_year"]: (r["period_end"], r["expected"], r["status"], r["detail"]) for r in rows}
    assert got[2013][1:3] == (0, "not_expected")
    assert got[2014] == ("2013-12-31", 1, "found", "half_year_report:h14")
    assert got[2015] == ("2014-12-31", 1, "missing", "no_half_year_document_headline")
    assert got[2016] == ("2015-12-31", 1, "missing", "candidates_rejected:x:without_statements")
    assert got[2017] == ("2016-12-31", 0, "found", "half_year_report:h17:fy_not_in_coverage")


def test_h1_companion_without_half_year_end_is_rejected():
    # Tuas 2020-10-30: full-year statements lodged on the day of a half-year-hinted notice (text: 'year ended')
    c = _h1cand("2020-10-30", "Financial Statements", 40, "02302006", code="TUA") | {"kind": "h1_report",
                                                                                    "companion": True}
    rows, rejected = select_ticker_h1("TUA", [c], {"02302006": {"period_end": "", "words_per_1k": "14",
                                                                "statements": "3"}}, [date(2020, 7, 31)], 7)
    assert rows == [] and rejected == {2020: ["02302006:companion_without_half_year_end"]}


def test_h1_low_text_documents_need_ocr_not_rejection():
    # Steadfast (AUB) 'Half Year Accounts' 2013-02-25: 38 pages, 9,951 characters of text (scanned pages)
    c = _h1cand("2013-02-25", "Half Year Accounts", 38, "01385230", code="AUB")
    st = {"01385230": {"period_end": "2012-12-31", "words_per_1k": "18.6", "chars": "9951", "statements": "0"}}
    rows, rejected = select_ticker_h1("AUB", [c], st, [date(2013, 6, 30)], 6)
    assert [r["ids_id"] for r in rows] == ["01385230"] and "text_unreadable_needs_ocr" in rows[0]["flags"]
    # once OCR'd, a document still without statements is rejected
    rows, rejected = select_ticker_h1("AUB", [c], st, [date(2013, 6, 30)], 6, frozenset({"01385230"}))
    assert rows == [] and rejected == {2013: ["01385230:without_statements"]}
