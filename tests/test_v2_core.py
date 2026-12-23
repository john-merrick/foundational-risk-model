"""v2 half-year frames, covenant engine and date-based labels."""
import numpy as np
import pandas as pd

from arf import engine_v2 as E, halfyear as H, labels_v2 as L


def _facts(rows):
    cols = ["ticker", "fiscal_year", "period_end", "report_date", "basis", "field", "value", "currency", "doc_ids_id",
            "page", "method", "check"]
    return pd.DataFrame([dict(zip(cols, r + ["AUD", "1", "1", "llm", "ok"])) for r in rows])


def test_h1_ttm_flows_and_balances():
    fy = _facts([["A", 2014, "2014-06-30", "2014-08-20", "current", "revenue", 100.0],
                 ["A", 2014, "2014-06-30", "2014-08-20", "current", "total_assets", 500.0]])
    h1 = _facts([["A", 2014, "2013-12-31", "2014-02-20", "current", "revenue", 45.0],
                 ["A", 2015, "2014-12-31", "2015-02-20", "current", "revenue", 60.0],
                 ["A", 2015, "2014-12-31", "2015-02-20", "current", "total_assets", 520.0]]).assign(period="H1")
    fr = H.build_frames_v2(fy, h1, pd.Series({"A": "nonfin"}), pd.Series({"A": "corporate"}))
    r = fr[(fr["period"] == "H1") & (fr["fiscal_year"] == 2015)].iloc[0]
    assert r["rev_assets"] == (60 + 100 - 45) / 520  # TTM revenue over half-year-end assets
    assert str(r["available_date"])[:10] == "2015-02-20"
    # H1 FY2014 has no FY2013 to complete TTM -> revenue blank, frame kept on balance sheet only if any value exists
    assert fr[(fr["period"] == "H1") & (fr["fiscal_year"] == 2014)].empty or \
        np.isnan(fr[(fr["period"] == "H1") & (fr["fiscal_year"] == 2014)]["rev_assets"].iloc[0])


def _frame(**kw):
    base = dict(company="A", group="nonfin", covenant_class="corporate", available_date="2016-08-20",
                ebitda_interest=5.0, interest_cover=4.0, nd_ebitda=2.0, gross_debt_ebitda=2.5, gearing=0.2,
                gross_debt_assets=0.25, nd_nd_equity=0.3, gross_debt_debt_equity=0.35, ebitda_margin=0.2,
                has_net_debt=1.0, ebitda_interest_ex_fv=np.nan, roa=0.05, equity_assets=0.5)
    base.update(kw)
    return base


def test_company_covenant_overrides_default_point_in_time():
    cov = pd.DataFrame({"ticker": ["A"], "report_date": pd.to_datetime(["2016-08-01"]), "metric": ["leverage"],
                        "basis": ["net_debt_ebitda"], "threshold": [6.5], "comparator": ["<="]})
    dflt = pd.DataFrame({"covenant_class": ["corporate"], "metric": ["leverage"], "basis": ["net_debt_ebitda"],
                         "threshold": [3.5]})
    f = pd.DataFrame([_frame(nd_ebitda=5.0), _frame(nd_ebitda=5.0, available_date="2016-07-01")])
    flags = E.rule_flags(f, cov, dflt)
    # company covenant 6.5x applies once disclosed; before disclosure the class default 3.5x applies
    assert flags["cov_leverage"].tolist() == [False, True]


def test_reit_cover_ex_fair_value_and_net_cash():
    f = pd.DataFrame([_frame(covenant_class="reit", group="reit", ebitda_interest=5.0, ebitda_interest_ex_fv=1.2),
                      _frame(ebitda_interest=0.5, has_net_debt=0.0)])
    dflt = pd.DataFrame({"covenant_class": ["reit"], "metric": ["interest_cover"], "basis": ["ebitda_interest"],
                         "threshold": [2.0]})
    flags = E.rule_flags(f, E.load_covenants().iloc[0:0], dflt)
    assert flags.loc[0, "cov_interest_cover"]  # 1.2x ex-revaluations < REIT class default 2.0x (5.0x incl. FV)
    assert not flags.loc[1, "cov_interest_cover"]  # net cash: cover test does not bite


def test_gearing_percent_normalised():
    assert E.normalise_threshold("gearing", 50) == 0.5 and E.normalise_threshold("gearing", 0.45) == 0.45


def test_labels_date_windows_half_years():
    f = pd.DataFrame([
        dict(company="A", group="nonfin", covenant_class="corporate", fiscal_year=2016, period="H1", seq=4032,
             period_end="2015-12-31", available_date="2016-02-20", flag=False),
        dict(company="A", group="nonfin", covenant_class="corporate", fiscal_year=2016, period="FY", seq=4033,
             period_end="2016-06-30", available_date="2016-08-20", flag=False),
        dict(company="A", group="nonfin", covenant_class="corporate", fiscal_year=2017, period="H1", seq=4034,
             period_end="2016-12-31", available_date="2017-02-20", flag=True),
    ])
    out = L.onsets(f, lambda fr, prev: fr["flag"], pd.DataFrame(columns=["company", "date", "event_type"]),
                   horizons=(1,)).set_index("seq")
    assert out.loc[4032, "onset_1y"] and out.loc[4032, "complete_1y"]
    assert not out.loc[4034, "at_risk"]


def test_class_defaults_median_of_most_common_basis():
    from arf.covenant_defaults import derive
    rows = []
    for k in range(6):  # 6 reports, leverage on net-debt basis 3.0..5.5 (median 4.25 -> 4.2/4.3 rounding)
        rows.append(dict(ticker=f"T{k}", report_date=pd.Timestamp(f"201{k}-08-01"), metric="leverage",
                         basis="unspecified" if k % 2 else "net_debt_ebitda", threshold=3.0 + 0.5 * k))
    rows.append(dict(ticker="T0", report_date=pd.Timestamp("2010-08-01"), metric="leverage", basis="net_debt_ebitda",
                     threshold=2.5))  # tighter covenant in the same report wins
    d = derive(pd.DataFrame(rows), pd.Series({f"T{k}": "infrastructure" for k in range(6)}))
    r = d.iloc[0]
    assert (r.covenant_class, r.metric, r.basis, r.n_disclosures) == ("infrastructure", "leverage", "net_debt_ebitda", 6)
    assert r.threshold == round(pd.Series([2.5, 3.5, 4.0, 4.5, 5.0, 5.5]).median(), 1)


def test_reit_generic_has_no_leverage_test():
    empty = pd.DataFrame(columns=["covenant_class", "metric", "basis", "threshold"])
    f = pd.DataFrame([_frame(covenant_class="reit", group="reit", nd_ebitda=9.0, gearing=0.3)])
    t = E.tests_for(f, E.load_covenants().iloc[0:0], empty)
    assert set(t["metric"]) == {"gearing"}


def test_ratio_excluded_company_has_events_only():
    empty = pd.DataFrame(columns=["covenant_class", "metric", "basis", "threshold"])
    f = pd.DataFrame([_frame(company="ALX", covenant_class="infrastructure", nd_ebitda=13.0, ebitda_margin=-0.1,
                             ebitda_interest=-0.02)])
    flags = E.rule_flags(f, E.load_covenants().iloc[0:0], empty)
    assert not flags.any(axis=1).iloc[0]


def test_misaligned_half_year_dropped():
    fy = pd.Series(pd.to_datetime(["2015-06-30", "2016-06-30"]),
                   index=pd.MultiIndex.from_tuples([("A", 2015), ("A", 2016)]))
    h1 = pd.Series(pd.to_datetime(["2015-12-31", "2016-03-31"]),
                   index=pd.MultiIndex.from_tuples([("A", 2016), ("B", 2016)]))
    h1b = pd.Series(pd.to_datetime(["2016-03-31"]), index=pd.MultiIndex.from_tuples([("A", 2016)]))
    assert H.aligned_h1(h1, fy).tolist() == [True, True]  # B has no FY to check against
    assert H.aligned_h1(h1b, fy).tolist() == [False]  # a March quarterly is not a half-year
