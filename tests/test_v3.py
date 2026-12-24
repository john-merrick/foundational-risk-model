"""v3: D&A imputation, gap merge, post-period events, origin labels, rate pass-through, EBITDA fill."""
import numpy as np
import pandas as pd

from arf import backtest_v3 as B3, engine_v2 as E, v3data as V


def _f(rows):
    cols = ["ticker", "fiscal_year", "period_end", "report_date", "basis", "field", "value"]
    return pd.DataFrame([dict(zip(cols, r)) for r in rows])


def test_da_imputed_from_earlier_report_only():
    fy = _f([["A", 2015, "2015-06-30", "2015-08-20", "current", "revenue", 100.0],
             ["A", 2015, "2015-06-30", "2015-08-20", "current", "d_and_a", 10.0],
             ["A", 2016, "2016-06-30", "2016-08-20", "current", "revenue", 200.0],
             ["B", 2016, "2016-06-30", "2016-08-20", "current", "revenue", 50.0]])  # B: no earlier ratio
    out, _ = V.impute_da(fy, fy.iloc[0:0])
    imp = out[out.get("method").eq("imputed_da")] if "method" in out else out.iloc[0:0]
    assert len(imp) == 1 and imp.iloc[0].ticker == "A" and imp.iloc[0].value == 20.0


def test_da_not_imputed_when_any_real_value_known():
    fy = _f([["A", 2015, "2015-06-30", "2015-08-20", "current", "revenue", 100.0],
             ["A", 2015, "2015-06-30", "2015-08-20", "current", "d_and_a", 10.0],
             ["A", 2016, "2016-06-30", "2016-08-20", "current", "revenue", 200.0],
             ["A", 2016, "2016-06-30", "2017-08-20", "comparative", "d_and_a", 30.0]])
    out, _ = V.impute_da(fy, fy.iloc[0:0])
    assert "method" not in out or not out["method"].eq("imputed_da").any()


def test_gap_rows_never_overwrite_originals():
    orig = _f([["A", 2016, "2016-06-30", "2016-08-20", "current", "d_and_a", 5.0]])
    gap = _f([["A", 2016, "2016-06-30", "2016-08-20", "current", "d_and_a", 9.0],
              ["A", 2016, "2016-06-30", "2016-08-20", "current", "finance_costs", 2.0]])
    m = V.merge_gap(orig, gap, ["ticker", "fiscal_year", "field", "basis"])
    assert m.loc[m.field.eq("d_and_a"), "value"].tolist() == [5.0] and m.field.eq("finance_costs").sum() == 1


def test_post_period_event_extends_origin_and_label_window_starts_at_cutoff():
    orig = pd.DataFrame([dict(company="A", group="nonfin", period_end="2018-06-30", **{f"ev_{t}": 0.0 for t in
                                                                                         B3.EVENT_TYPES})])
    ev = pd.DataFrame([dict(company="A", date="2018-09-28", event_type="going_concern"),
                       dict(company="A", date="2018-11-22", event_type="administration")])
    cut = pd.Timestamp("2018-10-31")
    o = B3.extend_events(orig, ev, cut)
    assert o.loc[0, "ev_going_concern"] == 1.0 and o.loc[0, "ev_administration"] == 0.0
    final = pd.DataFrame(dict(company=["A"], period_end=["2018-06-30"], breach=[False]))
    lab = B3.origin_labels(orig, cut, final, ev, None, horizons=(1,))
    assert bool(lab.loc[0, "onset_1y"]) and bool(lab.loc[0, "severe_1y"])  # administration after the cutoff
    lab2 = B3.origin_labels(orig, pd.Timestamp("2018-12-31"), final, ev, None, horizons=(1,))
    assert not bool(lab2.loc[0, "onset_1y"])  # already public at the cutoff: not a future onset


def test_rate_passthrough_multiplier():
    p = pd.DataFrame(dict(company=["A", "A", "B"], step=[0, 1, 1], path=[0, 0, 0], group="nonfin",
                          gearing=[0.2, 0.2, -0.1]))
    pt = dict(r0=pd.Series({"A": 0.05, "B": 0.05}), st=pd.Series({"A": 1.0, "B": 1.0}),
              delta=np.array([[2.0, 2.0]]))
    m = E.rate_multiplier(p, pt)
    assert m[0] == 1.0 and np.isclose(m[1], 0.07 / 0.05) and m[2] == 1.0  # B is net cash


def test_ebitda_fill_in_paths():
    p = pd.DataFrame(dict(ebitda_margin=[np.nan], ebit_margin=[0.1], da_rev=[0.05], rev_assets=[1.0],
                          gearing=[0.3], nd_ebitda=[np.nan], interest_cover=[4.0], cash_assets=[0.05],
                          equity_assets=[0.5]))
    d = E.derive_path_ratios(p, fill_ebitda=True).iloc[0]
    assert np.isclose(d.ebitda_margin, 0.15) and np.isclose(d.nd_ebitda, 2.0) and np.isclose(d.ebitda_interest, 6.0)
    assert np.isnan(E.derive_path_ratios(p).iloc[0].ebitda_interest)
