"""v2 calibration layer and path stress probabilities."""
import numpy as np
import pandas as pd

from arf import backtest_v2 as B, engine_v2 as E

EMPTY_DEFAULTS = pd.DataFrame(columns=["covenant_class", "metric", "basis", "threshold"])


def test_intercept_calibration_matches_historical_rate():
    raw = np.array([0.05, 0.2, 0.5, 0.9])
    at_risk = np.array([True, True, True, False])
    cal, info = B.calibrate(raw, at_risk, pd.DataFrame(columns=["cutoff", "p_raw", "onset_2y"]), 0.1)
    assert info["mode"] == "intercept" and abs(cal[at_risk].mean() - 0.1) < 1e-9
    assert np.all(np.diff(cal) > 0)  # ranking unchanged


def test_logistic_calibration_used_with_enough_history():
    rng = np.random.default_rng(0)
    p = rng.uniform(0.01, 0.99, 600)
    hist = pd.DataFrame({"cutoff": np.repeat(["a", "b", "c"], 200), "p_raw": p,
                         "onset_2y": rng.uniform(size=600) < p / 2})  # raw scores overstate risk by 2x
    cal, info = B.calibrate(np.array([0.4]), np.array([True]), hist, 0.2)
    assert info["mode"] == "logistic" and cal[0] < 0.4


def _paths(margin_step2):
    rows = []
    for path in range(4):
        for step in range(3):
            m = margin_step2[path] if step == 2 else 0.2
            rows.append(dict(company="A", group="nonfin", path=path, step=step, ebitda_margin=m, ebit_margin=m,
                             interest_cover=5.0, nd_ebitda=1.0, gearing=0.2, cash_assets=0.05, rev_assets=0.8,
                             equity_assets=0.5, roa=0.05))
    return pd.DataFrame(rows)


def test_path_probability_counts_paths_stressed_within_horizon():
    p = _paths([0.2, -0.1, -0.1, 0.2])  # two paths with negative EBITDA (net debt > 0) in year 2
    out = E.path_breach_probability(p, 2, pd.Series({"A": "corporate"}), "2020-01-01",
                                    E.load_covenants().iloc[0:0], EMPTY_DEFAULTS)
    assert out.loc["A", "p_breach_1y"] == 0 and out.loc["A", "p_breach_2y"] == 0.5


def test_derived_ratios():
    d = E.derive_path_ratios(_paths([0.2] * 4).assign(ebitda_margin=0.3, ebit_margin=0.2, interest_cover=4.0))
    r = d.iloc[0]
    assert np.isclose(r.ebitda_interest, 6.0) and np.isclose(r.gross_debt_assets, 0.25)
    assert np.isclose(r.gross_debt_ebitda, 0.25 / (0.3 * 0.8)) and np.isclose(r.nd_nd_equity, 0.2 / 0.7)
