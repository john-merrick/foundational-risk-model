import numpy as np
import pandas as pd
import pytest

from leverage_card.config import DEFAULT
from leverage_card.metrics import Base
from leverage_card.structural.model import (HORIZONS, STEPS, MarketSpec, breakeven, downside_eps, drawdowns, exceed,
                                            market_ttm)


def _obs(pairs):
    return pd.DataFrame(pairs, columns=["dln_revenue", "dln_costs"])


def test_downside_elasticity_ignores_tiny_falls_and_falls_back_to_pool():
    own = _obs([(-0.10, -0.05), (-0.20, -0.10), (-0.001, 0.02), (0.05, 0.05)])  # costs fall half as fast; noise at -0.1%
    pool = _obs([(-0.10, -0.10)] * 3)
    r = downside_eps(own, pool, pool)
    assert r["eps_n"] == 2 and r["eps_own"] == pytest.approx(0.5)
    assert r["eps"] == pytest.approx((2 * 0.5 + 3 * 1.0) / 5)
    none = downside_eps(_obs([(0.03, 0.02)]), pool, pool)
    assert none["eps_n"] == 0 and none["eps"] == pytest.approx(1.0)
    thin_sector = downside_eps(own, _obs([(-0.10, -0.10)]), _obs([(-0.10, -0.08)] * 3))
    assert thin_sector["eps_pool_name"] == "all companies" and thin_sector["eps_pool"] == pytest.approx(0.8)


def test_breakeven_revenue_fall_with_fixed_costs_and_no_debt():
    b = Base(revenue=100.0, costs=80.0, ebit=20.0, d_and_a=0.0, interest=0.0, net_debt_incl_leases=0.0,
             gross_debt_excl_leases=0.0, floating_share=0.0)
    r = breakeven(b, 0.0, DEFAULT)  # all costs fixed: EBIT = 0 once revenue falls to 80
    assert r["rstar"] == pytest.approx(0.20, abs=1e-3)
    assert r["binding"] in ("EBIT <= 0", "bank leverage")  # EBITDA = EBIT here: both bind at the same point
    assert np.isinf(r["rstar_bank cover"])  # no interest: cover never binds


def test_exceedance_counts_windows_whose_fall_reaches_the_breakeven():
    k = STEPS / 4.0
    win = pd.DataFrame([np.log(1 - 0.2 * k / 2), np.zeros(len(STEPS))], columns=list(STEPS))  # -20% by 24m, flat
    dd = drawdowns(win.to_numpy(), beta=1.0, mu=0.0, resid=np.zeros(0))
    p = exceed(dd, np.ones(2), rstar=0.15)
    assert p["24m"] == pytest.approx(0.5) and p["6m"] == 0.0  # only the falling window, only once it has fallen 15%+
    assert exceed(dd, np.ones(2), rstar=0.25)["24m"] == 0.0
    assert exceed(dd, np.ones(2), rstar=0.0) == {lab: 1.0 for lab in HORIZONS}  # already in distress


def test_market_level_uses_only_published_complete_quarters(tmp_path):
    dates = pd.date_range("2018-01-31", "2020-03-31", freq="ME")
    pd.DataFrame({"date": dates.strftime("%Y-%m-%d"), "value": 100.0}).to_csv(tmp_path / "mkt.csv", index=False)
    catalog = pd.DataFrame({"frequency": ["M"], "release_lag_days": [30]}, index=["mkt"])
    spec = MarketSpec("TST", ("mkt",), "value", "", "")
    full = market_ttm(tmp_path, spec, catalog)
    assert full.index[-1] == pd.Timestamp("2020-03-31")
    cut = market_ttm(tmp_path, spec, catalog, as_of="2020-03-15")  # Feb published, Mar not: Q1 2020 incomplete
    assert cut.index[-1] == pd.Timestamp("2019-12-31")


def test_distance_to_distress_edges_and_scale():
    from leverage_card.structural.model import DTD_CAP, distance_to_distress

    assert distance_to_distress(0.0, 1.0, 0.0, 0.0, 0.1, 0.05) == 0.0  # in distress
    assert distance_to_distress(np.inf, 1.0, 0.0, 0.0, 0.1, 0.05) == DTD_CAP  # never breaches
    # no growth, market scale 0.1, no idiosyncratic noise: a 20% fall is -log(0.8)/0.1 = 2.23 scales away
    assert distance_to_distress(0.2, 1.0, 0.0, 0.0, 0.1, 0.0) == pytest.approx(-np.log(0.8) / 0.1)
    assert distance_to_distress(0.2, 1.0, 0.0, 0.0, 0.2, 0.0) < distance_to_distress(0.2, 1.0, 0.0, 0.0, 0.1, 0.0)


def test_library_uses_published_data_and_weights_each_series_equally(tmp_path):
    from leverage_card.structural.model import load_library

    rng = np.random.default_rng(0)
    cat = []
    for sid, start, months in (("long", "1990-01-31", 360), ("short", "2000-01-31", 200)):
        dates = pd.date_range(start, periods=months, freq="ME")
        vals = 100 * np.exp(np.cumsum(rng.normal(0.003, 0.02, months)))
        pd.DataFrame({"date": dates.strftime("%Y-%m-%d"), "value": vals}).to_csv(tmp_path / f"{sid}.csv", index=False)
        cat.append({"series_id": sid, "frequency": "M", "release_lag_days": 30})
    pd.DataFrame(cat).to_csv(tmp_path / "catalog_t.csv", index=False)
    pd.DataFrame({"series_id": ["long", "short"], "dir": ["d", "d"], "group": ["activity", "activity"]}).to_csv(tmp_path / "lib.csv", index=False)
    catalog = pd.DataFrame(cat).set_index("series_id", drop=False)
    full = load_library(tmp_path / "lib.csv", {"d": tmp_path}, catalog)
    assert full.series["activity"] == ["long", "short"]
    assert full.w["activity"].sum() == pytest.approx(2.0)  # each series sums to 1, whatever its length
    early = load_library(tmp_path / "lib.csv", {"d": tmp_path}, catalog, as_of="2005-01-15")
    assert early.series["activity"] == ["long"]  # 'short' has under 10 years of windows by then
    assert len(early.z["activity"]) < len(full.z["activity"])


def test_beta_rule_trusts_the_slope_only_when_the_market_moved():
    from leverage_card.data import Company
    from leverage_card.structural.model import revenue_sensitivity

    q = pd.date_range("2000-03-31", periods=104, freq="QE")
    rng = np.random.default_rng(1)
    swings = np.r_[rng.normal(0, 0.06, 72), rng.normal(0, 0.005, 32)]  # volatile history, then a calm decade
    lv = np.cumsum(swings)
    ttm = pd.Series(np.exp(lv), index=q)

    def company(dy):  # half-year TTM revenue over the last 32 quarters, with a negative slope to the market
        ends = q[-32::2]
        m = pd.Series(lv, index=q)[ends].to_numpy()
        rev = 100 * np.exp(dy * (m - m[0]))
        ttm_df = pd.DataFrame({"period_end": ends, "revenue": rev})
        periods = pd.DataFrame({"period_end": ends, "structural_break": 0})
        return Company("TST", {}, periods, pd.DataFrame(), ttm_df, pd.DataFrame())

    calm = revenue_sensitivity(company(-2.0), ttm)
    assert calm["beta_own"] < 0 and calm["beta"] > 0.8  # the calm sample barely moves beta from 1
    assert revenue_sensitivity(company(-2.0), ttm, prior_obs=0.0)["beta"] == 0.0  # own slope alone: clipped at 0


def test_cost_structure_elasticity_and_its_use_as_prior():
    from leverage_card.structural.model import K_STRUCT, structural_eps

    costs = pd.DataFrame({"fiscal_year": [2018, 2019], "period_end": pd.to_datetime(["2018-06-30", "2019-06-30"]),
                          "total_expenses": [100.0, 100.0], "materials": [40.0, 10.0], "employee": [30.0, 50.0],
                          "occupancy": [10.0, 10.0], "d_and_a": [10.0, np.nan]})
    s = structural_eps(costs, "2018-12-31")  # only FY2018 published by then
    assert s["struct_fy"] == 2018
    assert s["eps_struct"] == pytest.approx(0.40 * 1.0 + 0.30 * 0.5 + 0.10 * 0.5)  # other = 10%
    s19 = structural_eps(costs, "2019-06-30")
    assert s19["share_d_and_a"] == 0.0 and s19["share_other"] == pytest.approx(0.30)  # blank D&A stays in other
    assert structural_eps(costs, "2017-06-30") == {} and structural_eps(None, "2019-06-30") == {}
    own = _obs([(-0.10, -0.11)] * 2)  # costs fell faster than revenue in two small dips
    pool = _obs([(-0.10, -0.10)] * 3)
    r = downside_eps(own, pool, pool, s)
    assert r["eps"] == pytest.approx((2 * 1.1 + K_STRUCT * s["eps_struct"]) / (2 + K_STRUCT))
    assert r["eps_pool_name"] == "cost structure FY2018"


def _margin_company(materials_share=0.8):
    from leverage_card.data import Company

    ttm = pd.DataFrame([{"period_end": pd.Timestamp("2020-06-30"), "revenue": 100.0, "other_costs": 90.0, "ebit_underlying": 10.0,
                         "d_and_a_used": 0.0, "net_finance_costs": 0.0, "net_debt_incl_leases": 0.0, "gross_debt_excl_leases": 0.0,
                         "input_cost_used": np.nan, "net_debt_excl_leases": 0.0, "lease_interest_pl": 0.0, "lease_cash": 0.0}])
    hist = pd.DataFrame({"fiscal_year": [2018, 2019, 2020], "period_end": pd.to_datetime(["2018-06-30", "2019-06-30", "2020-06-30"]),
                         "revenue": [100.0, 100.0, 100.0], "ebit_underlying": [10.0, 10.0, 10.0], "structural_break": [0, 0, 0]})
    costs = pd.DataFrame({"fiscal_year": [2018, 2019, 2020], "period_end": hist["period_end"], "total_expenses": [90.0] * 3,
                          "materials": [90.0 * materials_share] * 3, "employee": np.nan, "occupancy": np.nan, "d_and_a": np.nan})
    return Company("TST", {}, pd.DataFrame(), hist, ttm, pd.DataFrame()), costs


def test_margin_breakeven_is_the_gross_profit_fall_that_wipes_out_ebit():
    from leverage_card.structural.margin import margin_breakeven

    c, _ = _margin_company()
    be = margin_breakeven(c, DEFAULT, 0.8)  # materials 72, gross profit 28, EBIT 10, no debt or interest
    assert be["gp_ttm"] == pytest.approx(28.0)
    assert be["sstar"] == pytest.approx(10 / 28, abs=0.01)  # EBIT (and EBITDAaL) reach 0 when GP falls by 10


def test_margin_channel_applies_only_to_materials_heavy_cost_bases_and_combines_independently():
    from leverage_card.structural.margin import combine, margin_scores

    c, costs = _margin_company(0.3)
    assert margin_scores(c, costs, None, 0.02, DEFAULT)["margin_applies"] is False
    c, costs = _margin_company(0.8)
    m = margin_scores(c, costs, None, 0.02, DEFAULT)  # flat margin history: pooled scale, no own changes
    assert m["margin_applies"] and 0.0 <= m["margin_24m"] <= 1.0
    out = combine({"ttc_24m": 0.2, "dtd": 3.0}, {"margin_24m": 0.25, "dtd_margin": 1.5})
    assert out["ttc_24m"] == pytest.approx(1 - 0.8 * 0.75) and out["dtd"] == 1.5 and out["rev_ttc_24m"] == 0.2
