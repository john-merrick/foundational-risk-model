"""Point-in-time macro context for Australia and the United States (SPEC §4.5).

Sources (official statistics only; raw downloads kept under data/macro/raw/ with URL, access date and sha256 in
data/macro/raw/manifest.csv):

- Australia — Reserve Bank of Australia statistical tables (ABS series re-published by the RBA):
  H1 real GDP (ABS 5206.0), H5 unemployment rate (ABS 6202.0), G1 CPI (ABS 6401.0), F1.1 cash rate target,
  F2 10-year government bond yield (daily; history 1995–17 May 2013 from xls-hist/f02dhist.xls),
  F11 AUD/USD (monthly; history 1969–2009 from xls-hist/f11hist-1969-2009.xls), I2 RBA Index of Commodity Prices.
- United States — primary agencies (the FRED mirror of the same series did not respond from this machine on
  2026-12-16, so the agencies' own downloads are used; FRED ids are given for reference):
  BEA NIPA flat file (real GDP, series A191RX = FRED GDPC1), BLS public API v1 (LNS14000000 = UNRATE,
  CUSR0000SA0 = CPIAUCSL), Federal Reserve Board Data Download Program H.15 (RIFSPFF_N.M = FEDFUNDS,
  RIFLGFCY10_N.M = GS10) and G.17 (IP.B50001.S = INDPRO).

Outputs (`uv run python -m arf.macro fetch|build`):
- data/macro/catalog.csv: country,series,description,source_url,frequency,transform,release_lag_days
- data/macro/annual.csv: country,series,period_end,value,available_date,obs_end — for every month-end from
  2000-01 to the latest complete month, the 12-month value of each series:
    * transform `yoy_pct`: % change of the latest observation ending ≤ period_end (`obs_end`; the quarter-end
      for quarterly series) over the observation 12 months earlier.
    * transform `avg12`: mean of the 12 monthly values ending at period_end (the period_end month and at least
      10 of the other 11 present).
  `available_date` = obs_end + release_lag_days (conservative bound on the first publication of that period),
  raised for documented delayed releases (RELEASE_OVERRIDES).

Caveat: values are the current vintage (later revisions included); only the *timing* is point-in-time.

`fetch` reads the RBA historical .xls files with `xlrd` (run `uv run --with xlrd python -m arf.macro fetch` if it
is not installed); the xls are converted once to CSV next to the raw file, and `build` reads only CSV/JSON.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import logging
import time
from dataclasses import dataclass
from datetime import date
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[2]
MACRO_DIR = ROOT / "data" / "macro"
RAW = MACRO_DIR / "raw"
MANIFEST = RAW / "manifest.csv"
CATALOG_PATH = MACRO_DIR / "catalog.csv"
ANNUAL_PATH = MACRO_DIR / "annual.csv"

USER_AGENT = "ASX Risk Foundation research isaacboorer@localhost"
START = pd.Timestamp("2000-01-31")
HISTORY_START_YEAR = 1998  # one year before START for 12-month windows, plus a spare year

log = logging.getLogger("arf.macro")

RBA = "https://www.rba.gov.au/statistics/tables/"
FED_DDP = "https://www.federalreserve.gov/datadownload/Output.aspx"
BEA_NIPA_Q = "https://apps.bea.gov/national/Release/TXT/NipaDataQ.txt"
BLS_API = "https://api.bls.gov/publicAPI/v1/timeseries/data/"
BLS_SERIES = ("LNS14000000", "CUSR0000SA0")

# raw file name -> source URL (single GET each; BLS handled separately as it is a POST per 10-year window)
DOWNLOADS: dict[str, str] = {
    "rba_h1.csv": RBA + "csv/h1-data.csv",
    "rba_h5.csv": RBA + "csv/h5-data.csv",
    "rba_g1.csv": RBA + "csv/g1-data.csv",
    "rba_f1.1.csv": RBA + "csv/f1.1-data.csv",
    "rba_f2.csv": RBA + "csv/f2-data.csv",
    "rba_f02dhist.xls": RBA + "xls-hist/f02dhist.xls",
    "rba_f11.csv": RBA + "csv/f11-data.csv",
    "rba_f11hist-1969-2009.xls": RBA + "xls-hist/f11hist-1969-2009.xls",
    "rba_i2.csv": RBA + "csv/i2-data.csv",
    # Federal Reserve DDP packages: H.15 "Monthly Averages" and G.17 "Major IP and Capacity Utilization Aggregates"
    "fed_h15_monthly.csv": FED_DDP + "?rel=H15&series=d7e27b7b09a3a7feae95b9c61781fcd8&lastobs=&from=&to="
    "&filetype=csv&label=include&layout=seriescolumn&type=package",
    "fed_g17_major.csv": FED_DDP + "?rel=G17&series=403cc340ea3a19566b30770b9e4793ab&lastobs=&from=&to="
    "&filetype=csv&label=include&layout=seriescolumn&type=package",
}
BEA_EXTRACT = "bea_NipaDataQ_A191RX.csv"  # rows of NipaDataQ.txt for A191RX only (file is 35 MB)


@dataclass(frozen=True)
class Spec:
    """One catalogued series: where it comes from and how its 12-month value is formed."""

    country: str
    series: str
    description: str
    source_url: str
    frequency: str  # "M" or "Q" (frequency of the underlying observations)
    transform: str  # "yoy_pct" or "avg12"
    release_lag_days: int


SPECS: tuple[Spec, ...] = (
    Spec("AU", "gdp_growth", "Real GDP, chain volume, s.a. (ABS 5206.0 via RBA H1, GGDPCVGDP); year-ended growth "
         "of the latest quarter", RBA + "csv/h1-data.csv", "Q", "yoy_pct", 70),
    Spec("AU", "unemployment", "Unemployment rate, s.a. % (ABS 6202.0 via RBA H5, GLFSURSA); 12-month average",
         RBA + "csv/h5-data.csv", "M", "avg12", 25),
    Spec("AU", "cpi_inflation", "CPI all groups (ABS 6401.0 via RBA G1, GCPIAG); year-ended % change of the latest "
         "quarter", RBA + "csv/g1-data.csv", "Q", "yoy_pct", 35),
    Spec("AU", "policy_rate", "RBA cash rate target, monthly average % (RBA F1.1, FIRMMCRT); 12-month average",
         RBA + "csv/f1.1-data.csv", "M", "avg12", 7),
    Spec("AU", "gov_10y", "Australian Government 10-year bond yield % (RBA F2 daily FCMYGBAG10D, history "
         "f02dhist.xls); monthly mean of daily yields, then 12-month average",
         RBA + "csv/f2-data.csv ; " + RBA + "xls-hist/f02dhist.xls", "M", "avg12", 7),
    Spec("AU", "audusd", "AUD/USD (USD per A$1, RBA F11 FXRUSD, end-of-month; history f11hist-1969-2009.xls); "
         "12-month average", RBA + "csv/f11-data.csv ; " + RBA + "xls-hist/f11hist-1969-2009.xls", "M", "avg12", 7),
    Spec("AU", "commodity_aud", "RBA Index of Commodity Prices, all items, A$ (RBA I2, GRCPAIAD); year-ended % "
         "change of the latest month", RBA + "csv/i2-data.csv", "M", "yoy_pct", 7),
    Spec("AU", "commodity_sdr", "RBA Index of Commodity Prices, all items, SDR (RBA I2, GRCPAISDR); year-ended % "
         "change of the latest month", RBA + "csv/i2-data.csv", "M", "yoy_pct", 7),
    Spec("US", "gdp_growth", "Real GDP, chained dollars, s.a.a.r. (BEA NIPA A191RX = FRED GDPC1); year-ended "
         "growth of the latest quarter", BEA_NIPA_Q, "Q", "yoy_pct", 70),
    Spec("US", "unemployment", "Unemployment rate, s.a. % (BLS LNS14000000 = FRED UNRATE); 12-month average",
         BLS_API + "LNS14000000", "M", "avg12", 25),
    Spec("US", "cpi_inflation", "CPI-U all items, s.a. (BLS CUSR0000SA0 = FRED CPIAUCSL); year-ended % change of "
         "the latest month", BLS_API + "CUSR0000SA0", "M", "yoy_pct", 31),
    Spec("US", "policy_rate", "Effective federal funds rate, monthly average % (Fed H.15 RIFSPFF_N.M = FRED "
         "FEDFUNDS); 12-month average", DOWNLOADS["fed_h15_monthly.csv"], "M", "avg12", 7),
    Spec("US", "gov_10y", "10-year Treasury constant maturity, monthly average % (Fed H.15 RIFLGFCY10_N.M = FRED "
         "GS10); 12-month average", DOWNLOADS["fed_h15_monthly.csv"], "M", "avg12", 7),
    Spec("US", "industrial_production", "Industrial production, total index, s.a. (Fed G.17 IP.B50001.S = FRED "
         "INDPRO); year-ended % change of the latest month", DOWNLOADS["fed_g17_major.csv"], "M", "yoy_pct", 20),
)

# Lags above are conservative bounds on the usual release timing (AU: ABS national accounts ≤ ~69 days after the
# quarter, labour force ≤ ~3 weeks, quarterly CPI ≤ ~31 days; RBA/Fed financial series within the first week).
# US lags also cover the October 2013 shutdown (Sep-2013 jobs 22 days, CPI 30 days, Q3-2013 GDP 67 days) and the
# 2018–19 shutdown (Q4-2018 GDP 59 days). The October–November 2025 shutdown delayed US statistical releases
# further (BLS did not publish October 2025 CPI or unemployment at all); every BEA/BLS/G.17 observation for reference
# periods Sep–Nov 2025 is treated as public no earlier than 2025-12-23 (the Q3-2025 GDP initial estimate, the last
# of the delayed releases). Fed H.15 rates were published daily throughout and are not overridden.
RELEASE_OVERRIDES: tuple[tuple[str, tuple[str, ...], str, str, str], ...] = (
    # (country, series, first obs_end, last obs_end, earliest available date)
    ("US", ("gdp_growth", "unemployment", "cpi_inflation", "industrial_production"),
     "2025-09-30", "2025-11-30", "2025-12-23"),
)


# ---------------------------------------------------------------------------------------------------- fetching
def _session() -> requests.Session:
    s = requests.Session()
    s.headers.update({"User-Agent": USER_AGENT})
    return s


def _request(s: requests.Session, method: str, url: str, tries: int = 5, **kw) -> requests.Response:
    for attempt in range(tries):
        try:
            r = s.request(method, url, timeout=120, **kw)
            if r.status_code == 200:
                return r
            log.warning("%s -> HTTP %s", url, r.status_code)
        except requests.RequestException as e:
            log.warning("%s -> %s", url, e)
        time.sleep(min(60, 2 ** attempt * 2))
    raise RuntimeError(f"failed after {tries} tries: {url}")


def _record(name: str, url: str, content: bytes) -> None:
    """Write a raw file and (re)place its manifest row: file,url,accessed,sha256,bytes."""
    (RAW / name).write_bytes(content)
    rows = []
    if MANIFEST.exists():
        rows = [r for r in csv.DictReader(MANIFEST.open()) if r["file"] != name]
    rows.append({"file": name, "url": url, "accessed": date.today().isoformat(),
                 "sha256": hashlib.sha256(content).hexdigest(), "bytes": len(content)})
    with MANIFEST.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["file", "url", "accessed", "sha256", "bytes"])
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: r["file"]))


def _xls_to_csv(path: Path) -> None:
    """Convert an RBA xls-hist workbook's 'Data' sheet to CSV (Excel serial dates -> ISO dates)."""
    import xlrd  # only needed by `fetch`

    book = xlrd.open_workbook(path)
    sheet = book.sheet_by_name("Data")
    with path.with_suffix(".csv").open("w", newline="") as f:
        w = csv.writer(f)
        for r in range(sheet.nrows):
            row = sheet.row(r)
            out = []
            for i, c in enumerate(row):
                if i == 0 and c.ctype == xlrd.XL_CELL_DATE:
                    out.append(xlrd.xldate_as_datetime(c.value, book.datemode).date().isoformat())
                elif c.ctype == xlrd.XL_CELL_NUMBER:
                    out.append(repr(c.value))
                else:
                    out.append(str(c.value))
            w.writerow(out)


def fetch(refresh: bool = False) -> None:
    """Download every raw source once (skips files already present unless `refresh`)."""
    RAW.mkdir(parents=True, exist_ok=True)
    s = _session()
    for name, url in DOWNLOADS.items():
        if (RAW / name).exists() and not refresh:
            continue
        log.info("GET %s", url)
        _record(name, url, _request(s, "GET", url).content)
        time.sleep(1.0)  # ≤ 1 request/s to the RBA and the Fed
        if name.endswith(".xls"):
            _xls_to_csv(RAW / name)
    for name in DOWNLOADS:
        if name.endswith(".xls") and not (RAW / name).with_suffix(".csv").exists():
            _xls_to_csv(RAW / name)

    if refresh or not (RAW / BEA_EXTRACT).exists():
        log.info("GET %s", BEA_NIPA_Q)
        text = _request(s, "GET", BEA_NIPA_Q).text
        lines = text.splitlines()
        keep = [lines[0]] + [ln for ln in lines[1:] if ln.startswith("A191RX,")]
        _record(BEA_EXTRACT, BEA_NIPA_Q + " (rows with %SeriesCode = A191RX)", ("\n".join(keep) + "\n").encode())

    this_year = date.today().year
    for y0 in range(HISTORY_START_YEAR, this_year + 1, 10):  # API v1: at most 10 years per request
        y1 = min(y0 + 9, this_year)
        name = f"bls_{y0}_{y1}.json"
        if (RAW / name).exists() and not refresh:
            continue
        body = {"seriesid": list(BLS_SERIES), "startyear": str(y0), "endyear": str(y1)}
        r = _request(s, "POST", BLS_API, json=body)
        if r.json().get("status") != "REQUEST_SUCCEEDED":
            raise RuntimeError(f"BLS API: {r.json().get('message')}")
        _record(name, f"{BLS_API} POST {json.dumps(body)}", r.content)
        time.sleep(1.0)


# ---------------------------------------------------------------------------------------------------- parsing
def _month_end(ts) -> pd.Timestamp:
    return (pd.Timestamp(ts) + pd.offsets.MonthEnd(0)).normalize()


def _num(v: str) -> float:
    v = v.strip().replace(",", "")
    try:
        return float(v)
    except ValueError:
        return np.nan


def parse_rba_csv(text: str, series_id: str) -> pd.Series:
    """One column of an RBA statistical-table CSV, indexed by observation date (rows after 'Series ID')."""
    rows = list(csv.reader(io.StringIO(text.lstrip("\ufeff"))))
    head = next(i for i, r in enumerate(rows) if r and r[0] == "Series ID")
    col = rows[head].index(series_id)
    out = {}
    for r in rows[head + 1:]:
        if not r or not r[0].strip():
            continue
        d = pd.to_datetime(r[0], format="%d/%m/%Y" if "/" in r[0] else "%d-%b-%Y")
        out[d] = _num(r[col]) if col < len(r) else np.nan
    return pd.Series(out, dtype=float).dropna().sort_index()


def parse_rba_hist_csv(text: str, series_id: str) -> pd.Series:
    """One column of a converted RBA xls-hist sheet (ISO dates in column 0; header row 'Mnemonic'/'Series ID')."""
    rows = list(csv.reader(io.StringIO(text)))
    head = next(i for i, r in enumerate(rows) if r and r[0] in ("Mnemonic", "Series ID"))
    col = rows[head].index(series_id)
    out = {}
    for r in rows[head + 1:]:
        if r and len(r[0]) == 10 and r[0][4] == "-":
            out[pd.Timestamp(r[0])] = _num(r[col]) if col < len(r) else np.nan
    return pd.Series(out, dtype=float).dropna().sort_index()


def parse_fed_ddp_csv(text: str, column: str) -> pd.Series:
    """One column of a Federal Reserve DDP package CSV ('Time Period' header row, then YYYY-MM rows)."""
    rows = list(csv.reader(io.StringIO(text.lstrip("\ufeff"))))
    head = next(i for i, r in enumerate(rows) if r and r[0] == "Time Period")
    col = rows[head].index(column)
    out = {_month_end(r[0] + "-01"): _num(r[col]) for r in rows[head + 1:] if r and r[0][:4].isdigit()}
    return pd.Series(out, dtype=float).dropna().sort_index()


def parse_bea_nipa(text: str, code: str) -> pd.Series:
    """Quarterly NIPA flat-file values (SeriesCode,Period,Value with 'YYYYQn' periods) indexed by quarter end."""
    out = {}
    for r in csv.reader(io.StringIO(text)):
        if len(r) == 3 and r[0] == code:
            y, q = r[1].split("Q")
            out[_month_end(f"{y}-{int(q) * 3:02d}-01")] = _num(r[2])
    return pd.Series(out, dtype=float).dropna().sort_index()


def parse_bls_json(payloads: list[dict], series_id: str) -> pd.Series:
    """Monthly BLS API values (M01–M12; '-' = not published) indexed by month end."""
    out = {}
    for p in payloads:
        for s in p["Results"]["series"]:
            if s["seriesID"] != series_id:
                continue
            for o in s["data"]:
                if o["period"].startswith("M") and o["period"] != "M13":
                    out[_month_end(f"{o['year']}-{o['period'][1:]}-01")] = _num(o["value"])
    return pd.Series(out, dtype=float).dropna().sort_index()


def monthly_mean(daily: pd.Series) -> pd.Series:
    """Calendar-month mean of daily observations, indexed by month end."""
    return daily.groupby(daily.index.map(_month_end)).mean()


def to_month_end(s: pd.Series) -> pd.Series:
    s = s.copy()
    s.index = s.index.map(_month_end)
    return s[~s.index.duplicated(keep="last")]


def _read(name: str) -> str:
    return (RAW / name).read_text(encoding="utf-8-sig")


def load_observations() -> dict[tuple[str, str], pd.Series]:
    """Raw observations per (country, series), indexed by period end (month end / quarter end)."""
    f2 = pd.concat([parse_rba_hist_csv(_read("rba_f02dhist.csv"), "FCMYGBAG10D"),
                    parse_rba_csv(_read("rba_f2.csv"), "FCMYGBAG10D")])
    f2 = f2[~f2.index.duplicated(keep="last")].sort_index()
    fx_hist = to_month_end(parse_rba_hist_csv(_read("rba_f11hist-1969-2009.csv"), "FXRUSD"))
    fx_now = to_month_end(parse_rba_csv(_read("rba_f11.csv"), "FXRUSD"))
    fx = pd.concat([fx_hist[fx_hist.index < fx_now.index.min()], fx_now])
    i2 = _read("rba_i2.csv")
    bls = [json.loads(p.read_text()) for p in sorted(RAW.glob("bls_*.json"))]
    h15 = _read("fed_h15_monthly.csv")
    return {
        ("AU", "gdp_growth"): to_month_end(parse_rba_csv(_read("rba_h1.csv"), "GGDPCVGDP")),
        ("AU", "unemployment"): to_month_end(parse_rba_csv(_read("rba_h5.csv"), "GLFSURSA")),
        ("AU", "cpi_inflation"): to_month_end(parse_rba_csv(_read("rba_g1.csv"), "GCPIAG")),
        ("AU", "policy_rate"): to_month_end(parse_rba_csv(_read("rba_f1.1.csv"), "FIRMMCRT")),
        ("AU", "gov_10y"): monthly_mean(f2),
        ("AU", "audusd"): fx,
        ("AU", "commodity_aud"): to_month_end(parse_rba_csv(i2, "GRCPAIAD")),
        ("AU", "commodity_sdr"): to_month_end(parse_rba_csv(i2, "GRCPAISDR")),
        ("US", "gdp_growth"): parse_bea_nipa(_read(BEA_EXTRACT), "A191RX"),
        ("US", "unemployment"): parse_bls_json(bls, "LNS14000000"),
        ("US", "cpi_inflation"): parse_bls_json(bls, "CUSR0000SA0"),
        ("US", "policy_rate"): parse_fed_ddp_csv(h15, "RIFSPFF_N.M"),
        ("US", "gov_10y"): parse_fed_ddp_csv(h15, "RIFLGFCY10_N.M"),
        ("US", "industrial_production"): parse_fed_ddp_csv(_read("fed_g17_major.csv"), "IP.B50001.S"),
    }


# ---------------------------------------------------------------------------------------------------- building
def twelve_month_values(obs: pd.Series, spec: Spec, grid: pd.DatetimeIndex) -> pd.DataFrame:
    """12-month value at each grid month-end: columns period_end, value, obs_end, available_date.

    Rows whose value cannot be formed (missing observations) are dropped, never filled.
    """
    if spec.frequency == "Q":
        q = obs.asfreq("QE-DEC") if len(obs) else obs
        values = 100.0 * (q / q.shift(4) - 1.0)
        pos = q.index.searchsorted(grid, side="right") - 1
        obs_end = pd.DatetimeIndex([q.index[i] if i >= 0 else pd.NaT for i in pos])
        value = values.reindex(obs_end).to_numpy()
    else:
        m = obs.asfreq("ME")
        if spec.transform == "avg12":
            values = m.rolling(12, min_periods=11).mean().where(m.notna())  # window-end month must exist
        else:
            values = 100.0 * (m / m.shift(12) - 1.0)
        obs_end = grid
        value = values.reindex(grid).to_numpy()
    out = pd.DataFrame({"period_end": grid, "value": value, "obs_end": obs_end}).dropna()
    out["available_date"] = available_dates(spec, pd.DatetimeIndex(out["obs_end"]))
    return out.reset_index(drop=True)


def available_dates(spec: Spec, obs_end: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """obs_end + release lag, raised to the documented date of any delayed release covering that period."""
    avail = obs_end + pd.Timedelta(days=spec.release_lag_days)
    for country, series, first, last, earliest in RELEASE_OVERRIDES:
        if country == spec.country and spec.series in series:
            hit = (obs_end >= pd.Timestamp(first)) & (obs_end <= pd.Timestamp(last))
            avail = avail.where(~hit | (avail >= pd.Timestamp(earliest)), pd.Timestamp(earliest))
    return pd.DatetimeIndex(avail)


def build(today: date | None = None) -> pd.DataFrame:
    """Write catalog.csv and annual.csv from the raw files."""
    today = pd.Timestamp(today or date.today())
    last = _month_end(today) if _month_end(today) == today else _month_end(today) - pd.offsets.MonthEnd(1)
    grid = pd.date_range(START, last, freq="ME")
    obs = load_observations()
    frames = []
    for spec in SPECS:
        df = twelve_month_values(obs[(spec.country, spec.series)], spec, grid)
        df.insert(0, "series", spec.series)
        df.insert(0, "country", spec.country)
        frames.append(df)
    annual = pd.concat(frames, ignore_index=True)
    annual["value"] = annual["value"].round(4)
    for c in ("period_end", "obs_end", "available_date"):
        annual[c] = pd.to_datetime(annual[c]).dt.date
    annual = annual[["country", "series", "period_end", "value", "available_date", "obs_end"]]
    annual.to_csv(ANNUAL_PATH, index=False)
    pd.DataFrame([s.__dict__ for s in SPECS]).to_csv(CATALOG_PATH, index=False)
    _load_table.cache_clear()
    return annual


# ---------------------------------------------------------------------------------------------------- API
@lru_cache(maxsize=1)
def _load_table() -> pd.DataFrame:
    return read_table(ANNUAL_PATH)


def read_table(path: Path | str) -> pd.DataFrame:
    df = pd.read_csv(path, parse_dates=["period_end", "available_date"])
    return df


def macro_state(country: str, as_of: date, table: pd.DataFrame | None = None) -> dict[str, float]:
    """Latest 12-month value of each series that was public by `as_of`.

    Considers rows with period_end ≤ the latest month-end ≤ as_of and available_date ≤ as_of, and for each
    series returns the one with the latest period_end (so a quarterly series falls back to the last released
    quarter). Series with nothing public by `as_of` are omitted.
    """
    t = _load_table() if table is None else table
    as_of = pd.Timestamp(as_of)
    t = t[(t["country"] == country) & (t["period_end"] <= as_of) & (t["available_date"] <= as_of)]
    latest = t.sort_values("period_end").groupby("series", sort=True).tail(1)
    return {r.series: float(r.value) for r in latest.itertuples()}


def history(country: str, table: pd.DataFrame | None = None) -> pd.DataFrame:
    """Monthly 12-month values (index period_end, one column per series) for drawing historical macro windows."""
    t = _load_table() if table is None else table
    t = t[t["country"] == country]
    return t.pivot(index="period_end", columns="series", values="value").sort_index()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    ap = argparse.ArgumentParser(prog="arf.macro", description=__doc__.split("\n")[0])
    ap.add_argument("command", choices=["fetch", "build"])
    ap.add_argument("--refresh", action="store_true", help="re-download raw files that already exist")
    a = ap.parse_args()
    if a.command == "fetch":
        fetch(refresh=a.refresh)
    else:
        annual = build()
        cov = annual.groupby(["country", "series"]).agg(first=("period_end", "min"), last=("period_end", "max"),
                                                        rows=("value", "size"))
        print(cov.to_string())


if __name__ == "__main__":
    main()
