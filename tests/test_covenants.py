"""Tests for covenant classes, disclosed covenants and the fair-value field (arf.covenants). Page snippets are verbatim
excerpts of pdftotext -layout output from ASX-lodged annual reports: Brambles 2008 (idsId 00881205), BWP 2026
(03126607), Dyno Nobel 2026 (03166004), GPT 2014 (01612318), Qube 2013 (01452470)."""
from pathlib import Path

from arf import covenants as C
from arf.extract.run import Report

BXB_COVENANTS = """\
                        Under the terms of its major borrowing facilities, Brambles is required to comply with the following financial covenants:
                        – the ratio of net debt to EBITDA is to be no more than 3.5 to 1; and
                        – the ratio of EBITDA to net finance costs is to be no less than 3.5 to 1.
                        The following definitions apply in the calculation of these financial covenants:
                        – EBITDA means Brambles’ consolidated operating profit (excluding exceptional items) before depreciation, amortisation, impairment, profit
                          of joint ventures and associates and certain fair value adjustments in respect of financial derivatives; and
                        – net debt means Brambles’ consolidated total borrowings, excluding the impact of fair value adjustments in relation to hedge accounting,
                          less cash and cash equivalents.
                        Brambles has complied with these financial covenants for 2008 and prior years. At balance date, under these definitions,
                        the ratios were:
"""

BWP_TENANT = """\
                  30 June 2026 (‘FY26’). The year represented an important                BWP delivered sound financial and operating performance in
                  period of progress for BWP, as we continued to deliver against          FY26, through the quality of the portfolio, the strength of tenant
                  our strategic priorities, advanced the transition to an internalised    covenants, embedded rental growth and an increased contribution
                  management structure, maintained a disciplined approach to              from large format retail (‘LFR’) assets.
"""

DNL_RATING = """\
          stability as a standalone Explosives business. Standard &
          Poor’s and Moody’s both increased their Net Debt to
          EBITDA downgrade threshold from 2.5x to 2.75x, reflecting
          the improved earnings and cash flow stability of the Group
          following its transition to a pure-play explosives business
"""

GPT_EXPENSES = """\
                  Depreciation expense                                                                                                     1.9           2.6
                  Amortisation expense                                                                                                     6.7           6.5
                  Finance costs                                                                                                          109.3        105.4
                  Net loss / (gain) on fair value movements of derivatives                                                                84.8        (14.5)
                  Total expenses                                                                                                         438.5        307.6
"""

QUB_RECON = """\
         40. Reconciliation of profit after income tax to net cash inflow from operating activities
                                                                                                               2013       2012
                                                                                                              $’000      $’000
         Profit /(loss) for the year                                                                         81,070      (1,470)
         Depreciation and amortisation                                                                       58,975     36,215
         Fair value adjustment to investment property                                                        (9,100)      4,182
"""


def _rep() -> Report:
    return Report("TST", 2008, "2008-09-01", "00000001", Path("."), "nonfin")


def test_financial_covenant_page_outranks_tenant_covenant_page():
    assert C.score_page(BXB_COVENANTS) >= 10
    assert C.score_page(BWP_TENANT) < 4
    assert C.select_pages(["", BWP_TENANT, BXB_COVENANTS]) == [3]


def test_parse_threshold_units():
    assert C.parse_threshold("3.5 to 1", "leverage") == (3.5, "3.5", "mult")
    assert C.parse_threshold("50%", "gearing") == (50.0, "50", "pct")
    assert C.parse_threshold("0.75", "gearing")[0] == 75.0  # gearing printed as a fraction
    assert C.parse_threshold(".60 to 1.00", "gearing")[0] == 60.0
    assert C.parse_threshold("$350,000,000", "other")[0] == 350000000.0
    assert C.parse_threshold("three times", "interest_cover")[0] is None


def _rec(covenants, pages_sent=(1,), statement=True, none=False):
    return {"model": "m", "pages_sent": list(pages_sent),
            "response": {"covenant_statement": statement, "statement_page": 1, "no_covenants": none,
                         "covenants": covenants}}


def _cov(metric, thr, comparator="<=", basis="net_debt_ebitda", p=1, name="", definition=""):
    return {"metric": metric, "name": name, "comparator": comparator, "threshold": thr, "definition": definition,
            "basis": basis, "facility": "major borrowing facilities", "p": p}


def test_cov_rows_keep_printed_covenant_and_blank_unprinted_threshold():
    rep = _rep()
    rows, report = C.cov_rows(rep, _rec([_cov("leverage", "3.5 to 1"), _cov("interest_cover", "4.0x", ">=")]),
                              [BXB_COVENANTS], [("00000001", 146)])
    assert rows[0]["threshold"] == 3.5 and rows[0]["check"] == "ok" and rows[0]["page"] == 146
    assert rows[1]["threshold"] == "" and rows[1]["check"].startswith("prov_fail")  # 4.0 is not on the page
    assert report == ["prov:1"]


def test_cov_rows_flag_threshold_without_lender_wording():
    rows, report = C.cov_rows(_rep(), _rec([_cov("leverage", "2.75x")]), [DNL_RATING], [("00000001", 14)])
    assert "no_context" in rows[0]["check"] and report == ["ctx:1"]


def test_cov_rows_reclassify_metric_from_printed_unit():
    page = "the ratio of Consolidated Funded Debt to Consolidated Funded Capitalisation does not exceed 55% (covenant)"
    rows, _ = C.cov_rows(_rep(), _rec([_cov("leverage", "55%")]), [page], [("00000001", 1)])
    assert rows[0]["metric"] == "gearing" and rows[0]["threshold"] == 55.0 and "metric_unit" in rows[0]["check"]
    page = "covenant: the tangible net worth ratio must not be greater than 0.5 to 1"
    rows, _ = C.cov_rows(_rep(), _rec([_cov("gearing", "0.5 to 1", name="Tangible net worth ratio")]), [page],
                         [("00000001", 1)])
    assert rows[0]["metric"] == "other"


def test_cov_rows_report_without_covenants():
    rows, _ = C.cov_rows(_rep(), _rec([], statement=True), [BXB_COVENANTS], [("00000001", 146)])
    assert [r["check"] for r in rows] == ["mention_only"] and rows[0]["metric"] == ""
    rows, _ = C.cov_rows(_rep(), _rec([], statement=False, none=True), [BXB_COVENANTS], [("00000001", 146)])
    assert rows[0]["check"] == "states_none"
    rows, _ = C.cov_rows(_rep(), _rec([], statement=False), [BXB_COVENANTS], [("00000001", 146)])
    assert rows[0]["check"] == "no_disclosure" and rows[0]["page"] == ""


def test_fair_value_signs():
    loss_gain = {"v": "84.8", "s": "m", "gain": False, "p": 1, "l": "Net loss / (gain) on fair value movements"}
    assert C.fv_item_value(loss_gain, GPT_EXPENSES) == (-84.8, [])  # plain under "loss/(gain)" = loss
    gain = dict(loss_gain, v="(14.5)", gain=True)
    assert C.fv_item_value(gain, GPT_EXPENSES) == (14.5, [])  # bracketed under "loss/(gain)" = gain
    recon = {"v": "(9,100)", "s": "k", "gain": True, "p": 1, "l": "Fair value adjustment to investment property"}
    value, flags = C.fv_item_value(recon, QUB_RECON)
    assert value == 9.1 and "recon" in flags and "sign" not in flags  # add-back: a deducted gain


def test_fair_value_scale_must_match_page_heading():
    item = {"v": "(9,100)", "s": "u", "gain": True, "p": 1, "l": "Fair value adjustment to investment property"}
    assert "scale" in C.fv_item_value(item, QUB_RECON)[1]
    assert C.page_scale(QUB_RECON) == "k" and C.page_scale(GPT_EXPENSES) is None


def test_fair_value_cross_year_mismatch_is_marked():
    a, b = _rep(), Report("TST", 2009, "2009-09-01", "00000002", Path("."), "reit")
    row = {"basis": "current", "fiscal_year": 2008, "value": 100.0, "check": "ok"}
    cmp_ok = {"basis": "comparative", "fiscal_year": 2008, "value": 102.0, "check": "ok"}
    assert C.fv_mismatched([a, b], {a.ids_id: ([row], []), b.ids_id: ([cmp_ok], [])}) == set()
    cmp_bad = dict(cmp_ok, value=-100.0)
    out = C.fv_mismatched([a, b], {a.ids_id: ([row], []), b.ids_id: ([cmp_bad], [])}, mark=True)
    assert out == {a.ids_id, b.ids_id} and row["check"] == cmp_bad["check"] == "cmp_diff"
