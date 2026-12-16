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
