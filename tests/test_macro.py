"""Tests for arf.macro: parsing, 12-month alignment and no look-ahead.

Fixtures are real rows copied from the raw downloads of 2026-12-16 (columns trimmed to the series used):
RBA H1/H5/F2 CSVs, the RBA f02dhist.xls conversion, the Fed H.15 monthly package, the BEA NIPA flat file and the
BLS API v1 response (including the October 2025 '-' entries left unpublished by the 2025 shutdown).
"""
from datetime import date

import numpy as np
import pandas as pd
import pytest

from arf import macro as m

H1 = """\ufeffH1 GROSS DOMESTIC PRODUCT AND INCOME
Title,Real GDP
Series ID,GGDPCVGDP
31/03/2013,534516
30/06/2013,536452
30/09/2013,540879
31/12/2013,545173
31/03/2014,549516
30/06/2014,552263
30/09/2014,554719
31/12/2014,556964
"""

H5 = """\ufeffH5 LABOUR FORCE
Title,Unemployment rate
Series ID,GLFSURSA
31/01/2014,5.9
28/02/2014,5.9
31/03/2014,5.9
30/04/2014,5.8
31/05/2014,5.9
30/06/2014,6.1
31/07/2014,6.2
31/08/2014,6.1
30/09/2014,6.2
31/10/2014,6.4
30/11/2014,6.3
31/12/2014,6.1
31/01/2015,6.4
28/02/2015,6.2
31/12/2026
"""

F2 = """\ufeffF2 CAPITAL MARKET YIELDS – GOVERNMENT BONDS
Title,Australian Government 10 year bond
Series ID,FCMYGBAG10D
20-May-2013,3.229
21-May-2013,3.263
"""

F02DHIST = """F2  CAPITAL MARKET YIELDS - GOVERNMENT BONDS,,,,,
Mnemonic,FCMYGBAG2D,FCMYGBAG3D,FCMYGBAG5D,FCMYGBAG10D,FCMYGBAGID
1995-01-03,10.23,10.22,10.17,10.06,5.47
1995-01-04,10.31,10.32,10.28,10.18,5.51
1995-01-05,10.35,10.37,10.34,10.32,5.54
"""

H15 = """"Series Description","Federal funds effective rate"
"Unit:","Percent:_Per_Year"
"Unique Identifier: ","H15/H15/RIFSPFF_N.M"
"Time Period","RIFSPFF_N.M"
2014-11,0.09
2014-12,0.12
2015-01,0.11
"""

BEA = """%SeriesCode,Period,Value
A191RX,2013Q4,"18,016,147"
A191RX,2014Q4,"18,500,031"
"""


def bls_payload() -> list[dict]:
    def obs(rows):
        return [{"year": y, "period": p, "value": v} for y, p, v in rows]

    return [{"status": "REQUEST_SUCCEEDED", "Results": {"series": [
        {"seriesID": "LNS14000000", "data": obs([("2025", "M11", "4.5"), ("2025", "M10", "-"), ("2025", "M09", "4.4")])},
        {"seriesID": "CUSR0000SA0", "data": obs([
            ("2025", "M11", "325.063"), ("2025", "M10", "-"), ("2025", "M09", "324.245"),
            ("2024", "M11", "316.528"), ("2024", "M10", "315.631"), ("2024", "M09", "314.732")])},
    ]}}]


def spec(country: str, series: str) -> m.Spec:
    return next(s for s in m.SPECS if (s.country, s.series) == (country, series))


def grid(start: str, end: str) -> pd.DatetimeIndex:
    return pd.date_range(start, end, freq="ME")


def test_parse_rba_formats_and_placeholder_rows():
    u = m.parse_rba_csv(H5, "GLFSURSA")
    assert u.index[0] == pd.Timestamp("2014-01-31") and u.iloc[0] == 5.9
    assert u.index[-1] == pd.Timestamp("2015-02-28")  # trailing date-only placeholder row ignored
    y = m.parse_rba_csv(F2, "FCMYGBAG10D")
    assert list(y) == [3.229, 3.263] and y.index[0] == pd.Timestamp("2013-05-20")


def test_parse_hist_fed_bea_bls():
    d = m.parse_rba_hist_csv(F02DHIST, "FCMYGBAG10D")
    assert m.monthly_mean(d).loc["1995-01-31"] == pytest.approx((10.06 + 10.18 + 10.32) / 3)
    ff = m.parse_fed_ddp_csv(H15, "RIFSPFF_N.M")
    assert ff.loc["2014-12-31"] == 0.12
    gdp = m.parse_bea_nipa(BEA, "A191RX")
    assert gdp.loc["2014-12-31"] == 18_500_031
    cpi = m.parse_bls_json(bls_payload(), "CUSR0000SA0")
    assert pd.Timestamp("2025-10-31") not in cpi.index  # '-' = unpublished, never filled
    assert cpi.loc["2025-09-30"] == 324.245


def test_avg12_alignment_and_lag():
    u = m.to_month_end(m.parse_rba_csv(H5, "GLFSURSA"))
    out = m.twelve_month_values(u, spec("AU", "unemployment"), grid("2014-10-31", "2015-03-31")).set_index("period_end")
    assert pd.Timestamp("2014-10-31") not in out.index  # only 10 of 12 months -> no value
    assert out.loc["2014-11-30", "value"] == pytest.approx((72.8 - 6.1) / 11)  # 11 of 12 months allowed
    row = out.loc["2014-12-31"]
    assert row.value == pytest.approx(72.8 / 12)
    assert row.available_date == pd.Timestamp("2015-01-25")  # 25-day labour-force lag
    assert pd.Timestamp("2015-03-31") not in out.index  # window-end month missing -> no value


def test_quarterly_yoy_carries_latest_quarter():
    gdp = m.to_month_end(m.parse_rba_csv(H1, "GGDPCVGDP"))
    out = m.twelve_month_values(gdp, spec("AU", "gdp_growth"), grid("2014-12-31", "2015-02-28")).set_index("period_end")
    for pe in ("2014-12-31", "2015-01-31", "2015-02-28"):
        assert out.loc[pe, "obs_end"] == pd.Timestamp("2014-12-31")
        assert out.loc[pe, "value"] == pytest.approx(100 * (556964 / 545173 - 1))
        assert out.loc[pe, "available_date"] == pd.Timestamp("2015-03-11")


def test_us_shutdown_gap_and_override():
    cpi = m.parse_bls_json(bls_payload(), "CUSR0000SA0")
    out = m.twelve_month_values(cpi, spec("US", "cpi_inflation"), grid("2025-09-30", "2025-11-30")).set_index("period_end")
    assert pd.Timestamp("2025-10-31") not in out.index
    assert out.loc["2025-09-30", "available_date"] == pd.Timestamp("2025-12-23")  # delayed release override
    assert out.loc["2025-11-30", "available_date"] == pd.Timestamp("2025-12-31")  # normal lag already later
    ff = pd.Series([4.22], index=[pd.Timestamp("2025-09-30")])
    assert m.available_dates(spec("US", "policy_rate"), pd.DatetimeIndex(ff.index))[0] == pd.Timestamp("2025-10-07")


@pytest.fixture
def table() -> pd.DataFrame:
    frames = []
    for (country, series), obs, g in [
        (("AU", "gdp_growth"), m.to_month_end(m.parse_rba_csv(H1, "GGDPCVGDP")), grid("2014-03-31", "2015-06-30")),
        (("AU", "unemployment"), m.to_month_end(m.parse_rba_csv(H5, "GLFSURSA")), grid("2014-12-31", "2015-06-30")),
    ]:
        df = m.twelve_month_values(obs, spec(country, series), g)
        df.insert(0, "series", series)
        df.insert(0, "country", country)
        frames.append(df)
    return pd.concat(frames, ignore_index=True)


def test_macro_state_respects_release_dates(table):
    q3 = 100 * (554719 / 540879 - 1)
    q4 = 100 * (556964 / 545173 - 1)
    assert m.macro_state("AU", date(2015, 3, 10), table)["gdp_growth"] == pytest.approx(q3)
    assert m.macro_state("AU", date(2015, 3, 11), table)["gdp_growth"] == pytest.approx(q4)
    assert "unemployment" not in m.macro_state("AU", date(2015, 1, 24), table)
    assert m.macro_state("AU", date(2015, 1, 25), table)["unemployment"] == pytest.approx(72.8 / 12)


def test_no_look_ahead_poisoned_future(table):
    for as_of in pd.date_range("2014-06-01", "2015-07-31", freq="D"):
        poisoned = table.copy()
        poisoned.loc[poisoned["available_date"] > as_of, "value"] = np.nan
        state = m.macro_state("AU", as_of.date(), poisoned)
        assert all(np.isfinite(v) for v in state.values()), as_of
        assert state == m.macro_state("AU", as_of.date(), table), as_of


def test_history_wide(table):
    h = m.history("AU", table)
    assert list(h.columns) == ["gdp_growth", "unemployment"]
    assert h.index.is_monotonic_increasing
