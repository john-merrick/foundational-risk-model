"""Tests for engine, labels, metrics and benchmarks (integration owner's modules)."""
import numpy as np
import pandas as pd

from arf import benchmarks, engine, labels, metrics


def _frame(**kw):
    base = dict(company="A", group="nonfin", fiscal_year=2015, period_end="2015-06-30",
                available_date="2015-08-20", ebitda_margin=0.2, nd_ebitda=1.0, interest_cover=8.0, gearing=0.2,
                roa=0.05, equity_assets=0.5)
    base.update(kw)
    return base


def test_breach_rules_by_group():
    f = pd.DataFrame([
        _frame(),
        _frame(nd_ebitda=4.5),
        _frame(ebitda_margin=-0.01, nd_ebitda=np.nan),
        _frame(interest_cover=1.2),
        _frame(group="reit", gearing=0.5, nd_ebitda=9.0),  # REIT ignores ND/EBITDA
        _frame(group="bank", roa=-0.001, nd_ebitda=50.0),
        _frame(ev_covenant=1),
        _frame(group="bank", ev_covenant=1),  # covenant events do not apply to banks
        _frame(ebitda_margin=-0.3, nd_ebitda=np.nan, gearing=-0.4),  # net cash: no lender distress
        _frame(interest_cover=0.5, gearing=-0.1),
        _frame(ebitda_margin=-0.3, gearing=-0.4, ev_going_concern=1),
    ])
    assert engine.breach(f).tolist() == [False, True, True, True, True, True, True, False, False, False, True]


def test_equity_drop_needs_previous_year():
    cur = pd.DataFrame([_frame(group="insurer", equity_assets=0.07)])
    prev = pd.DataFrame([_frame(group="insurer", equity_assets=0.10)])
    assert not engine.breach(cur).iloc[0]
    assert engine.breach(cur, prev).iloc[0]


def test_onsets_exclude_breached_origins_and_use_events():
    rows = [_frame(fiscal_year=y, period_end=f"{y}-06-30", available_date=f"{y}-08-20") for y in (2014, 2015, 2016)]
    rows[2]["nd_ebitda"] = 5.0  # breach in FY2016
    rows += [_frame(company="B", fiscal_year=2014, period_end="2014-06-30", available_date="2014-08-20")]
    ev = pd.DataFrame({"company": ["B"], "date": ["2015-03-01"], "event_type": ["administration"]})
    out = labels.onsets(pd.DataFrame(rows), ev).set_index(["company", "fiscal_year"])
    assert out.loc[("A", 2014), "onset_2y"] and not out.loc[("A", 2014), "onset_1y"]
    assert out.loc[("A", 2015), "onset_1y"]
    assert not out.loc[("A", 2016), "at_risk"]
    b = out.loc[("B", 2014)]
    assert b["onset_1y"] and b["severe_1y"] and b["complete_1y"] and b["label_source_1y"] == "event"


def test_path_probability_and_dtd():
    rows = []
    for path in range(10):
        for step in (0, 1, 2):
            nd = 5.0 if (path < 3 and step == 2) else 1.0
            rows.append(_frame(company="A", path=path, step=step, nd_ebitda=nd))
    p = engine.path_breach_probability(pd.DataFrame(rows), 2).loc["A"]
    assert p["p_breach_1y"] == 0.0 and abs(p["p_breach_2y"] - 0.3) < 1e-12
    assert abs(p["p_rule_nd_ebitda_high"] - 0.3) < 1e-12


def test_metrics_known_values():
    assert metrics.auc(np.array([0.1, 0.4, 0.35, 0.8]), np.array([0, 0, 1, 1])) == 0.75
    assert metrics.brier(np.array([0.0, 1.0]), np.array([0, 1])) == 0.0
    # CRPS of a point mass equals absolute error
    assert abs(metrics.crps_samples(np.array([2.0, 2.0]), 3.0) - 1.0) < 1e-12
    assert metrics.interval_hit(np.linspace(0, 1, 101), 0.5, 0.8) == 1.0


def test_structural_lite_flat_history_no_breach():
    hist = pd.DataFrame([_frame(fiscal_year=y, rev_growth=0.0, da_rev=0.05, ebit_margin=0.15, rev_assets=1.0)
                         for y in range(2008, 2016)])
    p = benchmarks.structural_lite(hist, hist.tail(1), horizon=2)
    assert p.loc["A", "p_breach_2y"] == 0.0


def test_headline_rules():
    from arf.events import classify_headline as c
    assert c("Appointment of Voluntary Administrators") == ["administration"]
    assert c("Receivers and Managers appointed") == ["administration"]
    assert c("Trading Halt - pending announcement re capital raising") == []
    assert c("Completion of Institutional Entitlement Offer") == ["capital_raise"]
    assert "covenant" in c("Covenant waiver received from banking syndicate")
    assert c("Suspension from Official Quotation") == ["suspension"]
    assert c("Members' scheme of arrangement approved") == []


def test_walk_forward_runs_point_in_time():
    from arf import evaluate
    rng = np.random.default_rng(1)
    rows = []
    for c in range(30):
        m = 0.15
        for y in range(2008, 2026):
            m += rng.normal(0, 0.04)
            rows.append(_frame(company=f"C{c}", fiscal_year=y, period_end=f"{y}-06-30", available_date=f"{y}-08-25",
                               ebitda_margin=m, nd_ebitda=2.0 if m > 0 else np.nan, interest_cover=6.0,
                               rev_growth=rng.normal(0.03, 0.1), da_rev=0.04, ebit_margin=m - 0.04, rev_assets=0.8,
                               liab_assets=0.5, cash_assets=0.1, cfo_rev=0.1, share_change=0.0))
    frames = pd.DataFrame(rows)
    seen = []

    def model_fn(cutoff, hist, orig):
        seen.append(pd.to_datetime(hist["available_date"]).max() <= cutoff)
        return pd.DataFrame({"p_breach_2y": 0.1, "p_breach_1y": 0.05, "dtd": 1.0}, index=orig["company"]), None

    res = evaluate.run(frames, pd.DataFrame(columns=["company", "date", "event_type"]), model_fn=model_fn,
                       origins=(2014, 2015), log=lambda *_: None)
    assert all(seen) and set(res.scores["origin_year"]) == {2014, 2015}
    assert res.scores.groupby("origin_year")["fiscal_year"].max().tolist() == [2014, 2015]
    s = evaluate.summary(res.scores)
    assert {"model", "leverage_rank", "structural_lite", "scorecard"} <= set(s["scorer"])


def test_going_concern_rejects_boilerplate():
    from arf.events import classify_headline, going_concern_flag
    boiler = ("Conclude on the appropriateness of the directors' use of the going concern basis of accounting and, "
              "based on the audit evidence obtained, whether a material uncertainty exists related to events. If we "
              "conclude that a material uncertainty exists, we are required to draw attention")
    assert not going_concern_flag(boiler)
    assert going_concern_flag("Material uncertainty related to going concern. We draw attention to Note 1")
    assert going_concern_flag("prepared on a going concern basis, notwithstanding that there is a material "
                              "uncertainty that may cast significant doubt on our ability to continue as a going "
                              "concern")
    assert classify_headline("AJM: Update on Voluntary Administration", "PLS") == []
    assert classify_headline("Appointment of Voluntary Administrators", "TEN") == ["administration"]
