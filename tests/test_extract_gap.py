"""Tests for the EBITDA gap-fill extraction (arf.extract.gap, SPEC_v3 §2.1). Page fixtures are pdftotext pages of
ASX-lodged reports: Breville (BBG) H1 FY2012 (idsId 01269436, p5 directors' report, p14 segment note) and Dick Smith
(DSH) FY2015 (01651299, p57 cash flow statement)."""
from pathlib import Path

import pytest

from arf.extract import gap, llm
from arf.extract.run import Report

FIX = Path(__file__).parent / "fixtures" / "gap"
BBG5 = (FIX / "BBG_H1FY2012_page0005.txt").read_text()
BBG14 = (FIX / "BBG_H1FY2012_page0014.txt").read_text()
DSH57 = (FIX / "DSH_FY2015_page0057.txt").read_text()


@pytest.mark.parametrize("label,ok", [  # labels the model returned for `ebit`
    ("Operating profit", True), ("Results from operating activities", True), ("EBIT", True),
    ("Profit before tax and finance costs", True), ("Operating profit before financing costs", True),
    ("Profit before income tax and net finance expense", True), ("Profit before income tax (pre-finance)", True),
    ("Earnings from continuing operations before interest and tax", True), ("Profit/(loss) from operations", True),
    ("Profit before income tax", False), ("Profit before income tax expense", False), ("Segment EBIT", False),
    ("Underlying EBIT", False), ("Profit/(loss)", False), ("Profit/(loss) from continuing operations", False),
    ("Operating profit/(loss) before income tax", False), ("Profit before tax (continuing operations)", False),
])
def test_ebit_label(label, ok):
    assert gap.ebit_label_ok(label) is ok


def test_scope_and_needed_gaps():
    rows = [{"basis": "current", "field": f, "value": "1"} for f in ("revenue", "d_and_a", "finance_costs")]
    assert gap.missing_targets(rows) is None  # D&A and finance costs present: out of scope
    rows = [{"basis": "current", "field": f, "value": "1"} for f in ("revenue", "d_and_a")]
    assert gap.missing_targets(rows) == ["finance_costs", "impairment_expense", "ebit"]
    assert gap.needed(["finance_costs", "impairment_expense", "ebit"]) == ["finance_costs"]
    assert gap.needed(["d_and_a", "impairment_expense"]) == ["d_and_a"]
    assert gap.missing_targets([]) is None  # no facts at all (unreadable report): out of scope


def test_segment_note_preferred_over_directors_report_for_d_and_a():
    # Breville prints group D&A only in the segment note ('Less: depreciation and amortisation (22,058)')
    assert gap.gap_scores(BBG14, h1=True)["segment"] >= 4 > gap.gap_scores(BBG5, h1=True)["segment"]
    assert 2 in gap.gap_pages([BBG5, BBG14], h1=True)


def _values(items, pages):
    return llm.combine([i for i in llm.to_items({"values": items}, pages)], {f: "pos" for f in gap.GAP_FIELDS})


def test_checks_flag_cash_flow_line_and_provenance():
    pages = {1: DSH57}
    items = [{"f": "finance_costs", "b": "cur", "v": "4,111", "s": "k", "neg": False, "p": 1,
              "l": "Interest and other costs of finance paid"},
             {"f": "d_and_a", "b": "cur", "v": "14,999", "s": "k", "neg": False, "p": 1, "l": "Depreciation"}]
    flags, report = gap.gap_checks(_values(items, pages), pages, {"period_end": "2015-06-28"},
                                   [{"basis": "current", "field": "total_assets", "value": "508.521",
                                     "period_end": "2015-06-28"}])
    assert "cash_line" in flags[("finance_costs", "current")]
    assert flags[("d_and_a", "current")] == ["prov"]  # 14,999 is not printed on the page
    assert "cash_line:1" in report and "prov:1" in report


def test_rows_add_not_presented_and_align_to_original_facts():
    rep = Report("BBG", 2012, "2012-02-17", "01269436", FIX, "nonfin", period="H1", period_end="2011-12-31")
    resp = {"period_end": "2011-12-31", "prior_period_end": "2010-12-31", "currency": "AUD", "not_presented": ["ebit"],
            "values": [{"f": "d_and_a", "b": "cur", "v": "(22,058)", "s": "k", "neg": False, "p": 2,
                        "l": "Less: depreciation and amortisation"}]}
    pages = {1: BBG5, 2: BBG14}
    vals = _values(resp["values"], pages)
    orig = [{"basis": "current", "field": "revenue", "fiscal_year": "2012", "period_end": "2011-12-31", "period": "H1"},
            {"basis": "comparative", "field": "revenue", "fiscal_year": "2011", "period_end": "2010-12-31",
             "period": "H1"}]
    rows = gap.gap_rows(rep, {"model": "m", "response": resp}, vals, {}, ["ebit"], [("01269436", 5), ("01269436", 14)],
                        orig)
    got = {(r["basis"], r["field"]): (r["fiscal_year"], r["period_end"], r["period"], r["value"], r["page"], r["check"])
           for r in rows}
    assert got[("current", "d_and_a")] == ("2012", "2011-12-31", "H1", 22.058, 14, "ok")
    assert got[("current", "ebit")] == ("2012", "2011-12-31", "H1", "", "", "not_presented")
    assert got[("comparative", "ebit")] == ("2011", "2010-12-31", "H1", "", "", "not_presented")


def test_gap_prompt_rules():
    s = gap.gap_system("H1")
    assert "half-year (interim) financial report" in s and "not_presented" in s
    assert "never the cash-flow statement's interest paid line" in s
    assert set(gap.gap_schema()["properties"]["values"]["items"]["properties"]["f"]["enum"]) == set(gap.GAP_FIELDS)
