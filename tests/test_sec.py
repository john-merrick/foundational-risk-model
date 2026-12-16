"""Tests for SEC company-facts mapping (arf.sec, arf.sec_map).

Fixtures are verbatim subsets of SEC company facts / submissions JSON for Apple Inc. (CIK 320193), fetched
2026-12-16 from https://data.sec.gov/api/xbrl/companyfacts/CIK0000320193.json and
https://data.sec.gov/submissions/CIK0000320193.json: selected tags, periods ending 2008–2011 and 2017–2018, filed
before 2019. Apple's 10-K/A of 2010-01-25 retrospectively restated FY2008–09 (revenue recognition change), which
exercises the first-filed / restatement logic. Also verbatim subsets (same source and date) for Westpac Banking
Corp (CIK 719245, IFRS 20-F in AUD, 2021–2024) and Realty Income Corp (CIK 726728, REIT with an unclassified
balance sheet, 2022–2024).
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

from arf.schema import FACT_COLUMNS, fields_for
from arf.sec import (
    MIN_DAYS,
    collect_filings,
    company_rows,
    fiscal_year,
    point_in_time,
    snapshots,
)
from arf.sec_map import GAAP, IFRS, Diff, Sum, field_map, resolve, sic_group

FIX = Path(__file__).parent / "fixtures" / "sec"


@pytest.fixture(scope="module")
def facts() -> dict:
    return json.loads((FIX / "aapl_companyfacts_snippet.json").read_text())


@pytest.fixture(scope="module")
def sub() -> dict:
    return json.loads((FIX / "aapl_submissions_snippet.json").read_text())


@pytest.fixture(scope="module")
def rows(facts, sub) -> pd.DataFrame:
    return pd.DataFrame(company_rows(320193, sub, facts))


def _values(facts: dict, accn: str, end: str) -> dict[str, float]:
    """{tag: USD value} reported in one filing for one annual period ending `end`."""
    out = {}
    for tag, body in facts["facts"]["us-gaap"].items():
        for it in body["units"].get("USD", []):
            if it["accn"] == accn and it["end"] == end and (
                    "start" not in it or MIN_DAYS <= (pd.Timestamp(it["end"]) - pd.Timestamp(it["start"])).days):
                out[tag] = it["val"]
    return out


@pytest.mark.parametrize("sic,group", [
    ("3571", "nonfin"), ("6021", "bank"), ("6036", "bank"), ("6311", "insurer"), ("6411", "insurer"),
    ("6798", "reit"), ("6211", "divfin"), ("6099", "divfin"), ("6512", "nonfin"), ("6795", "nonfin"),
    ("6770", None), ("6189", None), ("6726", None), ("", None), (None, None),
])
def test_sic_group(sic, group):
    assert sic_group(sic) == group


def test_maps_cover_every_schema_field():
    for group in ("nonfin", "bank", "insurer", "reit", "divfin"):
        names = {f.name for f in fields_for(group)}
        assert set(field_map("us-gaap", group)) == names
        assert set(field_map("ifrs-full", group)) == names
    assert set(GAAP) == set(IFRS)


def test_precedence_prefers_cash_flow_total_over_ppe_note(facts):
    # FY2011 10-K tags both DepreciationAndAmortization (1,600m, PP&E note) and
    # DepreciationAmortizationAndAccretionNet (1,814m, cash flow statement).
    v = _values(facts, "0001193125-11-282113", "2011-09-24")
    assert v["DepreciationAndAmortization"] == 1_600_000_000
    assert resolve(GAAP["d_and_a"], v) == (1_814_000_000, "xbrl:DepreciationAmortizationAndAccretionNet")
    del v["DepreciationAmortizationAndAccretionNet"]
    assert resolve(GAAP["d_and_a"], v) == (1_600_000_000, "xbrl:DepreciationAndAmortization")


def test_diff_fallback_for_total_liabilities(facts):
    v = _values(facts, "0001193125-09-214859", "2009-09-26")
    reported = v.pop("Liabilities")
    v["LiabilitiesAndStockholdersEquity"] = v["Assets"]  # Apple's balance sheet total equals total assets
    got = resolve((Diff("LiabilitiesAndStockholdersEquity", "StockholdersEquity"),), v)
    assert got == (reported, "xbrl:LiabilitiesAndStockholdersEquity-StockholdersEquity")


def test_sum_min_present(facts):
    v = _values(facts, "0001193125-09-214859", "2009-09-26")
    assert resolve((Sum(("Assets", "NotTagged")),), v) == (v["Assets"], "xbrl:Assets")
    assert resolve((Sum(("Assets", "NotTagged"), min_present=2),), v) is None


def test_duration_selection_drops_quarters_inside_10k(facts):
    # The FY2009 10-K also tags quarterly revenue (e.g. 2008-09-28 to 2008-12-27); only annual periods survive.
    raw = facts["facts"]["us-gaap"]["SalesRevenueNet"]["units"]["USD"]
    assert any(it["form"] == "10-K" and it["start"] == "2008-09-28" and it["end"] == "2008-12-27" for it in raw)
    filings = collect_filings(facts)
    assert set(filings["0001193125-09-214859"]["dur"]) == {"2008-09-27", "2009-09-26"}
    for f in filings.values():
        assert f["form"] in ("10-K", "10-K/A")


def test_fiscal_year():
    assert fiscal_year("2009-09-26") == 2009
    assert fiscal_year("2021-01-02") == 2020  # 52/53-week year ending in early January
    assert fiscal_year("2020-01-31") == 2020


def test_first_filed_is_current_and_restatement_is_comparative(rows):
    rev = rows[(rows.field == "revenue") & (rows.fiscal_year == 2009)].sort_values("report_date")
    assert list(rev.basis) == ["current", "comparative"]
    assert list(rev.value) == [36537.0, 42905.0]  # original 10-K, then 10-K/A restatement
    assert list(rev.report_date) == ["2009-10-27", "2010-01-25"]
    assert list(rev.doc_ids_id) == ["0001193125-09-214859", "0001193125-10-012091"]
    # Unchanged values repeated in later 10-Ks are not re-emitted.
    rev10 = rows[(rows.field == "revenue") & (rows.fiscal_year == 2010)]
    assert list(rev10.basis) == ["current"] and list(rev10.value) == [65225.0]


def test_pre_xbrl_year_is_comparative_only(rows):
    # FY2008's own 10-K predates Apple's XBRL; its values appear only as prior-year columns.
    fy08 = rows[rows.fiscal_year == 2008]
    assert set(fy08.basis) == {"comparative"}
    rev = fy08[fy08.field == "revenue"].sort_values("report_date")
    assert list(rev.value) == [32479.0, 37491.0]


def test_output_columns_and_units(rows):
    assert set(FACT_COLUMNS) <= set(rows.columns)
    assert set(rows.ticker) == {"CIK0000320193"} and set(rows.currency) == {"USD"}
    assert set(rows.page) == {""} and rows.method.str.startswith("xbrl:").all()
    sh = rows[(rows.field == "shares_on_issue") & (rows.basis == "current") & (rows.fiscal_year == 2009)]
    assert sh.value.tolist() == [899.8055]  # 899,805,500 shares → millions
    assert set(rows.check) == {"ok"}


def test_point_in_time_on_snapshots_is_deterministic(facts):
    snaps = snapshots(collect_filings(facts), "nonfin")
    a = point_in_time(snaps)
    b = point_in_time(list(reversed(snaps)))
    key = lambda r: (r["period_end"], r["field"], r["report_date"], r["basis"])
    assert sorted(map(key, a)) == sorted(map(key, b))


def _load(stem: str) -> tuple[dict, dict]:
    return (json.loads((FIX / f"{stem}_submissions_snippet.json").read_text()),
            json.loads((FIX / f"{stem}_companyfacts_snippet.json").read_text()))


def test_ifrs_bank_20f_in_reporting_currency():
    sub, facts = _load("wbc")
    df = pd.DataFrame(company_rows(719245, sub, facts))
    assert set(df.group) == {"bank"} and set(df.currency) == {"AUD"} and set(df.form) == {"20-F"}
    fy24 = df[(df.fiscal_year == 2024) & (df.basis == "current")].set_index("field")
    assert fy24.loc["net_interest_income", "value"] == 18753.0
    assert fy24.loc["net_interest_income", "method"] == "xbrl:InterestRevenueExpense"
    assert fy24.loc["total_assets", "value"] == 1077544.0
    # ifrs-full `Revenue` (gross interest + fees, 57,182m) is not bank total operating income: left blank.
    assert "revenue" not in fy24.index
    assert facts["facts"]["ifrs-full"]["Revenue"]["units"]["AUD"]


def test_unclassified_reit_debt_goes_to_noncurrent():
    sub, facts = _load("o")
    df = pd.DataFrame(company_rows(726728, sub, facts))
    assert set(df.group) == {"reit"}
    debt = df[(df.field.str.startswith("borrowings")) & (df.fiscal_year == 2024)]
    assert list(debt.field) == ["borrowings_noncurrent"]
    # SecuredDebt 80.784 + NotesPayable 22,657.592 + CommercialPaper (last reported value) 67.3
    assert debt.value.iloc[0] == pytest.approx(80.784 + 22657.592 + 67.3)
    assert debt.method.iloc[0] == "xbrl:NotesPayable+SecuredDebt+CommercialPaper"
