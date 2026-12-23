"""Tests for annual-report extraction (arf.extract). Page snippets are verbatim excerpts of pdftotext -layout output
from ASX-lodged annual reports: Wesfarmers 2015 (idsId 01662739), GPT 2020 (02341065), CBA 2019 (02131104),
BHP 2016 (01780698)."""
from arf.extract import checks, llm, locate
from arf.schema import BY_NAME, FIELD_NAMES

SIGNS = {f: BY_NAME[f].sign for f in FIELD_NAMES}

WES_INCOME = """\
            Income statement
            for the year ended 30 June 2015


                                                                                                                             CONSOLIDATED
                                                                                                                                    RESTATED
                                                                                                                           2015         2014




For personal use only
                                                                                                                  Note       $m           $m

            Continuing operations
            Revenue                                                                                                1     62,447       60,181

            Expenses
            Raw materials and inventory                                                                                  (43,045)     (41,424)
            Employee benefits expense                                                                              2      (8,198)      (7,746)
            Depreciation and amortisation                                                                          2      (1,219)      (1,082)
            Impairment expenses                                                                                    2         (41)        (734)
            Other expenses                                                                                         2      (2,941)      (3,178)
            Total expenses                                                                                               (59,100)     (57,698)

            Other income                                                                                           1        330          247
            Share of profits/(losses) of associates and joint ventures                                            18         82             65

            Earnings before interest and income tax expense (EBIT)                                                        3,759        2,795
            Finance costs                                                                                          2        (315)        (346)

            Profit before income tax                                                                                      3,444        2,449
            Income tax expense                                                                                     3      (1,004)        (939)

            Profit from continuing operations                                                                             2,440        1,510
            Profit after tax for the period from discontinued operations                                                       -       1,179

            Profit attributable to members of the parent                                                                  2,440        2,689
            Basic earnings per share                                                                              13      216.1        234.6
"""

WES_BALANCE = """\
            Balance sheet
            as at 30 June 2015
                                                                            CONSOLIDATED
                                                                          2015        2014
                                                                  Note      $m          $m
            Assets
            Current assets
            Cash and cash equivalents                              4       711        2,067
            Receivables - Trade and other                          5      1,463       1,584
            Inventories                                            6      5,497       5,336
            Total current assets                                          9,093       9,311
            Non-current assets
            Property                                               7      2,475       2,419
            Plant and equipment                                    7      7,730       7,533
            Goodwill                                               8     14,708      14,510
            Intangible assets                                      8      4,601       4,446
            Total non-current assets                                     31,309      30,416
            Total assets                                                 40,402      39,727
            Liabilities
            Current liabilities
            Trade and other payables                                      5,761       5,417
            Interest-bearing loans and borrowings                 14      1,913        745
            Total current liabilities                                     9,726       8,229
            Non-current liabilities
            Interest-bearing loans and borrowings                 14      4,615       4,320
            Total non-current liabilities                                 5,895       5,511
            Total liabilities                                            15,621      13,740
            Net assets                                                   24,781      25,987
            Equity
            Issued capital                                        12     21,844      22,708
            Retained earnings                                     12      2,742       2,901
            Total equity                                                 24,781      25,987
"""

WES_CASHFLOW = """\
                   Cash flow statement
                   for the year ended 30 June 2015
                                                                                                                                2015             2014
                                                                                                               Note               $m               $m
                   Cash flows from operating activities
                   Receipts from customers                                                                                    67,484           67,603
                   Payments to suppliers and employees                                                                        (62,369)         (63,021)
                   Interest received                                                                                               27             110
                   Borrowing costs                                                                                               (283)            (344)
                   Income tax paid                                                                                             (1,102)          (1,172)
                   Net cash flows from operating activities                                                      4              3,791           3,226
                   Cash flows from investing activities
                   Payments for property, plant and equipment and intangibles                                    4             (2,239)          (2,233)
                   Acquisition of subsidiaries, net of cash acquired                                                             (339)             (36)
                   Net cash flows (used in)/from investing activities                                                          (1,898)            952
                   Cash flows from financing activities
                   Proceeds from borrowings                                                                                       930             888
                   Repayment of borrowings                                                                                       (722)          (1,591)
                   Equity dividends paid                                                                                       (2,597)          (2,160)
                   Net cash flows used in financing activities                                                                 (3,249)          (3,444)
                   Cash and cash equivalents at end of year                                                      4                711           2,067
"""

CONTENTS = """\
               Contents
               Income statements                                                                                                         112
               Statements of comprehensive income                                                                                        113
               Balance sheets                                                                                                            114
               Statements of cash flows                                                                                                  117
               Notes to the financial statements                                                                                         119
"""

GPT_NPAT_LINE = ("               Net (loss)/profit for the year                                                      "
                 "                               (21 3.1)      880.0\n")
CBA_EPS_LINE = ("                  Basic                                                                       "
                "                                      473. 7           518. 8              549. 9\n")

BHP_EMPLOYEE = """\
               4 Expenses and other income
                                                                                                                                           2016               2015
                                                                                                                                          US$M               US$M
                Employee benefits expense:
                  Wages, salaries and redundancies                                                                                       3,414               4,537
                  Employee share awards                                                                                                     140                203
                  Social security costs                                                                                                       2                   2
                  Pension and other post-retirement obligations                                                                             232                358
                  Less employee benefits expense classified as exploration and evaluation expenditure                                       (86)               (129)
"""


GPT_TAX_PAID_LINE = ("                  Income taxes refunded/(paid)                                                 "
                     "                                      1.3             (10.2)\n")
BHP_INCOME = """\
                Expenses excluding net finance costs                                                            4    (35,487)     (37,010)    (36,523)
                (Loss)/profit from equity accounted investments, related impairments and expenses              28      (2,104)        548        1,185
                Financial expenses                                                                                     (1,161)      (702)       (995)
                (Loss)/profit before taxation                                                                         (7,259)      8,056       21,735
                Income tax benefit/(expense)                                                                           1,297       (2,762)     (6,266)
                Royalty-related taxation (net of income tax benefit)                                                    (245)       (904)        (514)
                Total taxation benefit/(expense)                                                                5      1,052      (3,666)      (6,780)
"""
CBA_INCOME = """\
               Interest expense                                                         2.1           (16,468)        (15,802)          (15,649)       (17,405)        (16,585)
               Net interest income                                                                     18,120          18,342           17,546          16,054          16,411
               Loan impairment expense                                                  3.2            (1,201)          (1,079)          (1,095)        (1,058)              (963)
               Operating expenses                                                       2.4           (11,373)        (11,029)          (10,133)       (10,633)        (10,703)
"""


def item(f, b, v, s="m", neg=False, p=1, label=""):
    return {"f": f, "b": b, "v": v, "s": s, "neg": neg, "p": p, "l": label}


def values(resp_items, pages=None):
    return llm.combine(llm.to_items({"values": resp_items}, pages), SIGNS)


# ---- parsing and unit conversion -----------------------------------------------------------------------------
def test_parse_number_brackets_commas_dashes():
    assert llm.parse_number("(1,004)") == -1004
    assert llm.parse_number("62,447") == 62447
    assert llm.parse_number("(21 3.1)") == -213.1
    assert llm.parse_number("\u2212 5.5") == -5.5
    assert llm.parse_number("-") == 0.0
    assert llm.parse_number("\u2014") == 0.0
    assert llm.parse_number("n/a") is None


def test_scale_conversion_to_millions():
    v = values([item("total_assets", "cur", "40,402,000", s="k"), item("cash", "cur", "1.2", s="bn"),
                item("shares_on_issue", "cur", "1,886,044,698", s="u")])
    assert v[("total_assets", "current")].value == 40402
    assert v[("cash", "current")].value == 1200
    assert abs(v[("shares_on_issue", "current")].value - 1886.044698) < 1e-9


def test_pos_fields_are_magnitudes_and_lines_sum():
    v = values([item("employee_expense", "cur", "(8,198)", neg=True),
                item("intangibles", "cur", "14,708", label="Goodwill"),
                item("intangibles", "cur", "4,601", label="Intangible assets")])
    assert v[("employee_expense", "current")].value == 8198
    assert v[("intangibles", "current")].value == 19309


def test_pos_field_deduction_line_from_printed_sign():
    # the model returned the deduction without its brackets and without a flag; the page shows "(129)"
    v = values([item("employee_expense", "pri", x, p=1) for x in ("4,537", "203", "2", "358", "129")],
               {1: BHP_EMPLOYEE})
    assert v[("employee_expense", "comparative")].value == 4971


def test_signed_fields_take_sign_from_page():
    pages = {1: GPT_NPAT_LINE, 2: WES_CASHFLOW, 3: GPT_TAX_PAID_LINE, 4: WES_INCOME, 5: BHP_INCOME, 6: CBA_INCOME}
    v = values([
        item("npat", "cur", "213.1", p=1),                                  # brackets dropped in transcription
        item("income_tax_paid", "cur", "1,102", neg=True, p=2),             # payment printed (1,102)
        item("income_tax_paid", "pri", "1.3", neg=True, p=3, label="Income taxes refunded/(paid)"),
        item("cfo", "cur", "3,791", neg=True, p=2),                         # spurious flag ignored
        item("income_tax_expense", "cur", "(1,004)", neg=True, p=4),        # bracketed expense on bracket page
        item("income_tax_expense", "pri", "1,052", p=5, label="Total taxation benefit/(expense)"),  # benefit
        item("credit_impairment_expense", "cur", "(1,201)", neg=True, p=6),
    ], pages)
    assert v[("npat", "current")].value == -213.1
    assert v[("income_tax_paid", "current")].value == 1102
    assert v[("income_tax_paid", "comparative")].value == -1.3
    assert v[("cfo", "current")].value == 3791
    assert v[("income_tax_expense", "current")].value == 1004
    assert v[("income_tax_expense", "comparative")].value == -1052
    assert v[("credit_impairment_expense", "current")].value == 1201


def test_expense_convention_and_printed_sign():
    assert llm.expense_convention(WES_INCOME) is True
    assert llm.expense_convention(CBA_INCOME) is True
    assert llm.expense_convention(GPT_NPAT_LINE) is None
    assert llm.printed_sign("213.1", GPT_NPAT_LINE) is True
    assert llm.printed_sign("880.0", GPT_NPAT_LINE) is False
    assert llm.printed_sign("999", GPT_NPAT_LINE) is None


def test_duplicate_lines_counted_once():
    v = values([item("cash", "cur", "711", p=93), item("cash", "cur", "711", p=93)])
    assert v[("cash", "current")].value == 711


# ---- provenance ---------------------------------------------------------------------------------------------
def test_provenance_found_and_split_digits():
    assert checks.provenance_ok("(1,004)", WES_INCOME)
    assert checks.provenance_ok("1,004", WES_INCOME)
    assert checks.provenance_ok("(213.1)", GPT_NPAT_LINE)
    assert checks.provenance_ok("473.7", CBA_EPS_LINE)
    assert checks.provenance_ok("-", WES_INCOME)
    assert not checks.provenance_ok("10,090", WES_INCOME)
    assert not checks.provenance_ok("2,440", None)


def test_label_check():
    assert checks.label_ok("3,444", "Profit before income tax", WES_INCOME) is True
    assert checks.label_ok("3,444", "PLACEHOLDER", WES_INCOME) is False


# ---- report checks ------------------------------------------------------------------------------------------
def wes_report(**override):
    cur = {"total_assets": "40,402", "total_liabilities": "15,621", "total_equity": "24,781",
           "total_current_assets": "9,093", "cash": "711", "npat": "2,440", "profit_before_tax": "3,444",
           "income_tax_expense": "(1,004)", "cfo": "3,791"}
    cur.update(override)
    items = [item(f, "cur", v, p=1) for f, v in cur.items()]
    items += [item("npat", "pri", "2,689", p=1), item("profit_before_tax", "pri", "2,449", p=1),
              item("income_tax_expense", "pri", "(939)", p=1), item("profit_discontinued", "pri", "1,179", p=1)]
    return values(items)


PAGES = {1: WES_INCOME + WES_BALANCE + WES_CASHFLOW}


def test_clean_report_passes():
    flags, report = checks.check_report(wes_report(), PAGES, "nonfin", 2015, "2015-06-30", "AUD")
    assert report == []
    assert all(v == [] for v in flags.values())


def test_balance_sheet_and_npat_failures():
    flags, report = checks.check_report(wes_report(total_liabilities="13,740"), PAGES, "nonfin", 2015,
                                        "2015-06-30", "AUD")
    assert "bs_balance:current" in report
    assert "bs_balance" in flags[("total_assets", "current")]
    flags, report = checks.check_report(wes_report(npat="1,510"), PAGES, "nonfin", 2015, "2015-06-30", "AUD")
    assert "npat_pbt_tax:current" in report
    assert checks.needs_escalation(report)


def test_subtotal_scale_and_comparative_checks():
    v = wes_report(total_current_assets="9,093,000")  # not on page either -> prov
    flags, report = checks.check_report(v, PAGES, "nonfin", 2015, "2015-06-30", "AUD")
    assert "subtotal" in flags[("total_current_assets", "current")]
    assert "prov" in flags[("total_current_assets", "current")]
    prev = {"npat": 2689.0, "profit_before_tax": 2449.0, "income_tax_expense": 939.0, "total_assets": 39.727}
    flags, report = checks.check_report(wes_report(), PAGES, "nonfin", 2015, "2015-06-30", "AUD", prev)
    assert "x1000_yoy:total_assets" in report
    prev = {"npat": 2600.0, "profit_before_tax": 2449.0, "income_tax_expense": 939.0}
    flags, _ = checks.check_report(wes_report(), PAGES, "nonfin", 2015, "2015-06-30", "AUD", prev)
    assert flags[("npat", "comparative")] == ["cmp_diff"]


def test_period_and_missing_core():
    v = wes_report()
    del v[("cfo", "current")]
    _, report = checks.check_report(v, PAGES, "nonfin", 2015, "2014-06-30", "AUD")
    assert "missing:cfo" in report and "period" in report


# ---- page location ------------------------------------------------------------------------------------------
def test_compact_keeps_figures_and_order():
    c = locate.compact(WES_INCOME)
    assert "For personal use only" not in c
    assert len(c) < len(WES_INCOME) * 0.7
    line = next(ln for ln in c.splitlines() if ln.startswith("Income tax expense"))
    assert line.split()[-2:] == ["(1,004)", "(939)"]


def test_locate_primary_statements():
    pages = [CONTENTS, WES_INCOME, WES_BALANCE, WES_CASHFLOW, BHP_EMPLOYEE]
    chosen = locate.select_pages(pages)
    assert chosen["income"] == [2]
    assert chosen["balance"] == [3]
    assert chosen["cashflow"] == [4]
    assert locate.score_page(CONTENTS)["income"] < 4


AFI_TAX_FOOTNOTE = ("               * Total tax expense                                                                   "
                    "      85,973         18,641             85,978         18,636\n")


def test_expense_sign_from_label():
    # plain-printed "Total tax expense" on a page whose expense lines are bracketed is still an expense
    pages = {1: WES_INCOME + AFI_TAX_FOOTNOTE}
    v = values([item("income_tax_expense", "cur", "85,973", p=1, label="Total tax expense")], pages)
    assert v[("income_tax_expense", "current")].value == 85973


def test_fiscal_year_of_balance_date():
    from arf.extract.run import fiscal_year_of
    assert fiscal_year_of("2015-06-30") == 2015
    assert fiscal_year_of("2017-01-01") == 2016  # 53-week year ending in the first days of January
    assert fiscal_year_of("2019-03-31") == 2019
    assert fiscal_year_of("") is None


# ---- half-year (interim) reports, SPEC_v2 §5 ---------------------------------------------------------------------
# Real page text: AGL H1 FY2015 balance sheet (idsId 01597948 p41), CBA H1 FY2023 results pack (02631372 p74,
# p97-101: summary balance sheet, then income statement, comprehensive income, untitled balance sheet, equity,
# cash flow statement).
from pathlib import Path  # noqa: E402

from arf.extract import run as extract_run  # noqa: E402

FIX_H1 = Path(__file__).parent / "fixtures" / "asx_h1"


def _h1_page(name: str) -> str:
    return (FIX_H1 / name).read_text()


def test_locate_h1_condensed_statement_titles():
    agl = _h1_page("AGL_H1FY2015_page0041.txt")  # 'Condensed consolidated Statement of Financial Position'
    assert not locate._title_hit(agl, "balance") and locate._title_hit(agl, "balance", h1=True)
    assert locate.score_page(agl, h1=True)["balance"] > locate.score_page(agl)["balance"]


def test_locate_h1_statement_block_brings_in_untitled_balance_sheet():
    pages = [_h1_page(f"CBA_H1FY2023_page{p}.txt") for p in ("0074", "0097", "0098", "0099", "0100", "0101")]
    h1 = locate.select_pages(pages, h1=True)
    assert h1["income"] == [2] and h1["cashflow"] == [6]
    assert 4 in h1["balance"]  # the balance sheet (no title in the text) sits between them
    assert locate.select_pages(pages)["income"] == []  # FY mode penalises half-year pages, unchanged


def test_h1_prompt_and_schema():
    sys_h1 = llm.system_prompt("nonfin", "H1")
    assert "half-year (interim) financial report" in sys_h1 and "prior_balance_date" in sys_h1
    assert llm.system_prompt("nonfin") == llm.SYSTEM + llm.field_lines(llm.fields_for("nonfin")) + \
        "\n\nSector group of this entity: nonfin.\n"
    assert "prior_balance_date" in llm.response_schema("bank", "H1")["required"]
    assert "prior_balance_date" not in llm.response_schema("bank")["properties"]
    assert "first half of the financial year ending in 2015 (H1 FY2015)" in llm.build_prompt("AGL", 2015, {}, None, "H1")


AGL_H1 = {1: _h1_page("AGL_H1FY2015_page0041.txt")}


def test_h1_period_check():
    v = values([item("total_assets", "cur", "15,923"), item("total_assets", "pri", "14,134")], AGL_H1)
    ok = checks.check_report(v, AGL_H1, "nonfin", 2015, "2014-12-31", "AUD", period="H1")[1]
    assert "period" not in ok
    # a June year-end company's half to 31 December 2014 is FY2015, not FY2014
    assert "period" in checks.check_report(v, AGL_H1, "nonfin", 2014, "2014-12-31", "AUD", period="H1")[1]
    # half-year end read at selection disagrees with the transcribed one
    assert "period" in checks.check_report(v, AGL_H1, "nonfin", 2015, "2014-12-31", "AUD", period="H1",
                                           expected_end="2014-06-30")[1]


def _h1_report(fy=2015, period_end="2014-12-31"):
    return extract_run.Report("AGL", fy, "2015-02-25", "01597948", FIX_H1, "nonfin", period="H1",
                              period_end=period_end)


def test_h1_fact_rows_label_comparatives_by_their_own_period():
    resp = {"period_end": "2014-12-31", "prior_period_end": "2013-12-31", "prior_balance_date": "2014-06-30",
            "currency": "AUD", "values": [item("total_assets", "cur", "15,923"), item("total_assets", "pri", "14,134"),
                                           item("npat", "cur", "180"), item("npat", "pri", "(10)")]}
    rec = {"model": "m", "response": resp}
    v = llm.combine(llm.to_items(resp, AGL_H1), SIGNS)
    rows = extract_run.fact_rows(_h1_report(), rec, v, {}, [("01597948", 41)])
    got = {(r["basis"], r["field"]): (r["fiscal_year"], r["period"], r["period_end"]) for r in rows}
    assert got[("current", "total_assets")] == (2015, "H1", "2014-12-31")
    assert got[("current", "npat")] == (2015, "H1", "2014-12-31")
    assert got[("comparative", "npat")] == (2014, "H1", "2013-12-31")
    assert got[("comparative", "total_assets")] == (2014, "FY", "2014-06-30")  # prior year end
    assert all(r["page"] == 41 for r in rows)
    # a balance-sheet comparative at the half-year one year earlier stays H1
    assert extract_run.comparative_balance_period("2014-12-31", "2013-12-31", 2015) == ("H1", 2014)
    assert extract_run.comparative_balance_period("2014-12-31", "", 2015) == ("FY", 2014)


def test_h1_comparatives_checked_like_with_like():
    resp = {"prior_period_end": "2013-12-31", "prior_balance_date": "2014-06-30", "currency": "AUD"}
    prev = {"2013-12-31": ("AUD", {"npat": 211.0, "total_assets": 13900.0})}  # earlier half-year report
    ref = {"2014-06-30": ("AUD", {"npat": 634.0, "total_assets": 14134.0})}  # annual report FY2014
    assert extract_run.h1_reference(resp, prev, ref) == {"npat": 211.0, "total_assets": 14134.0}
    assert extract_run.h1_reference(resp | {"currency": "NZD"}, prev, ref) is None
