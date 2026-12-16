"""SEC XBRL company facts → point-in-time annual facts in the SPEC §4.2 columns (SPEC §4.4).

Sources (all public, SEC EDGAR, fetched with the declared User-Agent, ≤ 8 requests/s):
- Bulk: https://www.sec.gov/Archives/edgar/daily-index/xbrl/companyfacts.zip and
  https://www.sec.gov/Archives/edgar/daily-index/bulkdata/submissions.zip (tried first; resumable).
- Per company (fallback, used when www.sec.gov refuses the bulk files): XBRL frames API
  https://data.sec.gov/api/xbrl/frames/{taxonomy}/Assets/{unit}/CY{yyyy}Q{q}I.json to enumerate every CIK that
  tagged total assets, then https://data.sec.gov/submissions/CIK##########.json (SIC, entity type, name) and
  https://data.sec.gov/api/xbrl/companyfacts/CIK##########.json (all non-dimensional XBRL facts).
Raw responses are cached gzipped under data/sec/raw/ so reruns never refetch.

Build rules (output `data/sec/facts.parquet`, SPEC §4.2 columns + cik, sic, group, name, form, location):
- Universe: companies whose SIC maps to a group (`arf.sec_map.sic_group`: SPACs, ABS issuers, funds excluded) with
  annual reports (10-K, 20-F, 40-F and amendments) giving current-basis values for ≥ 3 fiscal years since 2005.
- Periods: flows are non-dimensional facts with a 350–380 day duration; balances are instants at a fiscal year end
  (a date ending an annual duration). Fiscal year = calendar year of the period end (early-January 52/53-week ends
  belong to the prior year). Tags → fields by the ordered candidate lists in `arf.sec_map`, applied per filing.
- Point-in-time: see `point_in_time`; `report_date` = SEC filed date, `doc_ids_id` = accession number.
- Units: monetary values in millions of the filing's reporting currency (its most frequent ISO unit); shares in
  millions.

Usage: `uv run python -m arf.sec download|build|coverage`.
"""
from __future__ import annotations

import argparse
import gzip
import json
import logging
import threading
import time
import zipfile
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path

import pandas as pd
import requests

from arf.schema import FACT_COLUMNS
from arf.sec_map import (
    CHECK_TAGS,
    TAXONOMIES,
    UNCLASSIFIED_DEBT,
    all_tags,
    candidate_tags,
    field_map,
    resolve,
    sic_group,
)

ROOT = Path(__file__).resolve().parents[2]
SEC_DIR = ROOT / "data" / "sec"
RAW = SEC_DIR / "raw"
API_DIR = RAW / "api"
FACTS_PATH = SEC_DIR / "facts.parquet"
COMPANIES_PATH = SEC_DIR / "companies.parquet"
COVERAGE_PATH = SEC_DIR / "coverage.md"

USER_AGENT = "ASX Risk Foundation research isaacboorer@localhost"
MAX_RPS = 8.0
BULK = {
    "companyfacts.zip": "https://www.sec.gov/Archives/edgar/daily-index/xbrl/companyfacts.zip",
    "submissions.zip": "https://www.sec.gov/Archives/edgar/daily-index/bulkdata/submissions.zip",
}
FRAMES_URL = "https://data.sec.gov/api/xbrl/frames/{tax}/Assets/{unit}/CY{year}Q{q}I.json"
SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik:010d}.json"
COMPANYFACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"
# IFRS filers report in their own currency; frames are per unit, so enumerate the currencies seen on EDGAR.
IFRS_UNITS = ("USD", "EUR", "GBP", "CAD", "AUD", "JPY", "CNY", "BRL", "CHF", "SEK", "DKK", "NOK", "INR", "KRW",
              "HKD", "TWD", "MXN", "ILS", "ZAR", "CLP", "COP", "ARS", "PEN", "RUB", "IDR", "TRY", "SGD", "NZD",
              "PHP", "PLN", "HUF", "CZK", "THB", "MYR", "EGP", "KZT", "NGN", "VND", "AED", "SAR", "BMD")
GAAP_YEARS = range(2008, 2027)
IFRS_YEARS = range(2016, 2027)  # SEC accepted IFRS XBRL from 2017 filings

log = logging.getLogger("arf.sec")


# ----------------------------------------------------------------------------------------------- HTTP


class _RateLimiter:
    """Global token spacing so that all threads together stay at or below `rps` requests per second."""

    def __init__(self, rps: float):
        self.interval = 1.0 / rps
        self.lock = threading.Lock()
        self.next_at = 0.0

    def wait(self) -> None:
        with self.lock:
            now = time.monotonic()
            at = max(now, self.next_at)
            self.next_at = at + self.interval
        time.sleep(max(0.0, at - time.monotonic()))


_limiter = _RateLimiter(MAX_RPS)
_local = threading.local()


def _session() -> requests.Session:
    s = getattr(_local, "session", None)
    if s is None:
        s = requests.Session()
        s.headers.update({"User-Agent": USER_AGENT, "Accept-Encoding": "gzip, deflate"})
        _local.session = s
    return s


def _get(url: str, *, stream: bool = False, headers: dict | None = None, tries: int = 6) -> requests.Response:
    """Throttled GET with exponential backoff on 429/5xx/network errors. 403/404 are returned to the caller."""
    for attempt in range(tries):
        _limiter.wait()
        try:
            r = _session().get(url, stream=stream, headers=headers, timeout=120)
        except requests.RequestException as e:
            log.warning("GET %s failed (%s), retry %d", url, e, attempt + 1)
        else:
            if r.status_code not in (429, 500, 502, 503, 504):
                return r
            log.warning("GET %s -> %d, retry %d", url, r.status_code, attempt + 1)
        time.sleep(min(60, 2 ** attempt * 2))
    raise RuntimeError(f"giving up on {url}")


def _cache_json(url: str, path: Path) -> dict | None:
    """Fetch JSON once into a gzipped cache file; a 404 is cached as an empty marker file (`.404`)."""
    if path.exists():
        with gzip.open(path, "rt") as fh:
            return json.load(fh)
    miss = path.with_suffix(".404")
    if miss.exists():
        return None
    r = _get(url)
    if r.status_code == 404:
        miss.parent.mkdir(parents=True, exist_ok=True)
        miss.touch()
        return None
    r.raise_for_status()
    data = r.json()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".part")
    with gzip.open(tmp, "wt", compresslevel=6) as fh:
        json.dump(data, fh, separators=(",", ":"))
    tmp.rename(path)
    return data


# ------------------------------------------------------------------------------------------- download


def download_bulk(name: str) -> bool:
    """Resumable download of one bulk zip to data/sec/raw/. Returns False if the SEC refuses the request."""
    dest = RAW / name
    if dest.exists():
        return True
    part = dest.with_suffix(".zip.part")
    have = part.stat().st_size if part.exists() else 0
    r = _get(BULK[name], stream=True, headers={"Range": f"bytes={have}-"} if have else None)
    if r.status_code == 403:
        log.warning("%s: HTTP 403 from www.sec.gov (User-Agent refused); falling back to data.sec.gov API", name)
        return False
    if r.status_code == 416:  # already complete
        part.rename(dest)
        return True
    r.raise_for_status()
    mode = "ab" if r.status_code == 206 else "wb"
    RAW.mkdir(parents=True, exist_ok=True)
    with open(part, mode) as fh:
        fh.writelines(r.iter_content(1 << 20))
    zipfile.ZipFile(part).testzip()
    part.rename(dest)
    return True


def enumerate_ciks() -> list[int]:
    """Every CIK that tagged us-gaap or ifrs-full `Assets` at a calendar-quarter instant (frames API)."""
    urls = [FRAMES_URL.format(tax="us-gaap", unit="USD", year=y, q=q) for y in GAAP_YEARS for q in (1, 2, 3, 4)]
    urls += [FRAMES_URL.format(tax="ifrs-full", unit=u, year=y, q=q)
             for u in IFRS_UNITS for y in IFRS_YEARS for q in (1, 2, 3, 4)]
    ciks: set[int] = set()

    def one(url: str) -> list[int]:
        name = url.split("/frames/")[1].replace("/", "_")
        data = _cache_json(url, API_DIR / "frames" / f"{name}.gz")
        return [int(d["cik"]) for d in data["data"]] if data else []

    with ThreadPoolExecutor(6) as ex:
        for got in ex.map(one, urls):
            ciks.update(got)
    log.info("frames: %d CIKs from %d frame requests", len(ciks), len(urls))
    return sorted(ciks)


def _sub_path(cik: int) -> Path:
    return API_DIR / "submissions" / f"CIK{cik:010d}.json.gz"


def _facts_path(cik: int) -> Path:
    return API_DIR / "companyfacts" / f"CIK{cik:010d}.json.gz"


def _fetch_all(kind: str, ciks: list[int], url_fmt: str, path_fn) -> None:
    todo = [c for c in ciks if not path_fn(c).exists() and not path_fn(c).with_suffix(".404").exists()]
    log.info("%s: %d cached, %d to fetch", kind, len(ciks) - len(todo), len(todo))
    done = 0
    with ThreadPoolExecutor(6) as ex:
        futs = {ex.submit(_cache_json, url_fmt.format(cik=c), path_fn(c)): c for c in todo}
        for f in as_completed(futs):
            try:
                f.result()
            except Exception as e:  # noqa: BLE001 - log and continue; a rerun retries the CIK
                log.error("%s CIK %d: %s", kind, futs[f], e)
            done += 1
            if done % 500 == 0:
                log.info("%s: %d/%d", kind, done, len(todo))


def download() -> None:
    """Bulk zips if the SEC serves them; otherwise the per-company API for every enumerated CIK."""
    if all(download_bulk(n) for n in BULK):
        return
    ciks = enumerate_ciks()
    _fetch_all("submissions", ciks, SUBMISSIONS_URL, _sub_path)
    keep = []
    for c in ciks:
        sub = _read_gz(_sub_path(c))
        if sub and sic_group(sub.get("sic")) is not None:
            keep.append(c)
    log.info("companyfacts: %d of %d CIKs have an in-scope SIC", len(keep), len(ciks))
    _fetch_all("companyfacts", keep, COMPANYFACTS_URL, _facts_path)


def _read_gz(path: Path) -> dict | None:
    if not path.exists():
        return None
    with gzip.open(path, "rt") as fh:
        return json.load(fh)


def list_ciks() -> list[int]:
    """CIKs with company facts available (bulk zip if downloaded, else the API cache)."""
    if _bulk_ready():
        with zipfile.ZipFile(RAW / "companyfacts.zip") as zf:
            return sorted(int(n[3:13]) for n in zf.namelist() if n.startswith("CIK") and n.endswith(".json"))
    return sorted(int(p.name[3:13]) for p in (API_DIR / "companyfacts").glob("CIK*.json.gz"))


def _bulk_ready() -> bool:
    return (RAW / "companyfacts.zip").exists() and (RAW / "submissions.zip").exists()


def load_company(cik: int) -> tuple[dict | None, dict | None]:
    """(submissions JSON, companyfacts JSON) for one CIK from the bulk zips or the API cache."""
    if _bulk_ready():
        name = f"CIK{cik:010d}.json"
        with zipfile.ZipFile(RAW / "companyfacts.zip") as zf, zipfile.ZipFile(RAW / "submissions.zip") as zs:
            try:
                return json.loads(zs.read(name)), json.loads(zf.read(name))
            except KeyError:
                return None, None
    return _read_gz(_sub_path(cik)), _read_gz(_facts_path(cik))


# ---------------------------------------------------------------------------------------------- build

ANNUAL_FORMS = frozenset({"10-K", "10-K/A", "20-F", "20-F/A", "40-F", "40-F/A"})
MIN_DAYS, MAX_DAYS = 350, 380  # annual duration incl. 52/53-week years; excludes quarters and transition periods
MIN_FY = 2005
MIN_CURRENT_YEARS = 3
EXTRA_COLUMNS = ("cik", "sic", "group", "name", "form", "location")


def fiscal_year(period_end: str) -> int:
    """Fiscal year = calendar year in which the period ends (ASX convention: FY2015 ends 30 Jun 2015).
    52/53-week years ending in the first 7 days of January belong to the previous year."""
    y, m, d = int(period_end[:4]), int(period_end[5:7]), int(period_end[8:10])
    return y - 1 if (m == 1 and d <= 7) else y


def _days(start: str, end: str) -> int:
    return (date.fromisoformat(end) - date.fromisoformat(start)).days


def collect_filings(facts: dict) -> dict[str, dict]:
    """Group annual-report facts by accession.

    Returns {accn: {"form", "filed", "dur": {end: {(tax, tag): {unit: val}}}, "inst": {...same...}}} keeping only
    tags the maps read, forms in ANNUAL_FORMS, periods ending no later than the filed date, and durations of
    MIN_DAYS–MAX_DAYS (the `fp` of a fact is the filing's, so quarterly breakdowns inside a 10-K are dropped by their
    length, not by `fp`).
    """
    filings: dict[str, dict] = {}
    for tax, tags in ((t, all_tags(t)) for t in TAXONOMIES):
        for tag, body in facts.get("facts", {}).get(tax, {}).items():
            if tag not in tags:
                continue
            for unit, items in body.get("units", {}).items():
                for it in items:
                    if it.get("form") not in ANNUAL_FORMS:
                        continue
                    start = it.get("start")
                    if start is not None and not MIN_DAYS <= _days(start, it["end"]) <= MAX_DAYS:
                        continue
                    if it["end"] > it["filed"]:  # a period cannot end after it was reported (tagging error)
                        continue
                    f = filings.setdefault(it["accn"], {"form": it["form"], "filed": it["filed"],
                                                        "dur": {}, "inst": {}})
                    f["filed"] = min(f["filed"], it["filed"])
                    kind = "inst" if start is None else "dur"
                    f[kind].setdefault(it["end"], {}).setdefault((tax, tag), {})[unit] = float(it["val"])
    return filings


def _pick_unit(units: dict[str, float], currency: str, shares: bool) -> float | None:
    return units.get("shares") if shares else units.get(currency)


def _currency(filing: dict) -> str | None:
    """Most frequent ISO currency unit among the filing's monetary facts (reporting currency)."""
    counts: dict[str, int] = {}
    for kind in ("dur", "inst"):
        for per in filing[kind].values():
            for units in per.values():
                for u in units:
                    if len(u) == 3 and u.isupper():
                        counts[u] = counts.get(u, 0) + 1
    return max(counts, key=lambda u: (counts[u], u == "USD")) if counts else None


def _taxonomy(filing: dict) -> str:
    counts = {t: 0 for t in TAXONOMIES}
    for kind in ("dur", "inst"):
        for per in filing[kind].values():
            for tax, _ in per:
                counts[tax] += 1
    return max(counts, key=counts.get)


def _close(x: float, targets: list[float], tol: float) -> bool:
    return any(abs(x - t) <= tol * max(abs(x), abs(t)) for t in targets)


def checks(v: dict[str, tuple[float, str]], extra: dict[str, float]) -> str:
    """SPEC §4.2 consistency checks on one filing-period snapshot; 'ok' or ';'-joined failures.

    bs_balance: total_assets = total_liabilities + total_equity (+ temporary equity, if tagged) within 1%.
    npat_tax: npat = profit_before_tax − income_tax_expense within 2%, allowing each separately tagged
    reconciling item (equity-method income, discontinued operations, minus NCI profit when npat came from
    NetIncomeLoss) to be in or out, since filers differ in which subtotal their before-tax tag denotes.
    """
    fails = []
    if all(k in v for k in ("total_assets", "total_liabilities", "total_equity")):
        le = v["total_liabilities"][0] + v["total_equity"][0]
        if not _close(v["total_assets"][0], [le, le + extra.get("temp_equity", 0.0)], 0.01):
            fails.append("bs_balance")
    if all(k in v for k in ("npat", "profit_before_tax", "income_tax_expense")):
        exp = [v["profit_before_tax"][0] - v["income_tax_expense"][0]]
        items = [v["share_of_associates"][0] if "share_of_associates" in v else 0.0,
                 extra.get("discontinued", 0.0), -extra.get("nci_profit", 0.0)]
        for x in items:
            if x:
                exp += [e + x for e in exp]
        if not _close(v["npat"][0], exp, 0.02):
            fails.append("npat_tax")
    return ";".join(fails) or "ok"


def snapshots(filings: dict[str, dict], group: str) -> list[dict]:
    """One record per (accession, fiscal-year-end period): mapped field values as reported in that filing.

    Instants are kept only at fiscal year ends (dates that end an annual duration in any of the company's annual
    reports). `is_current` marks the period the filing reports on (its latest annual duration end).
    """
    fye = {end for f in filings.values() for end in f["dur"]}
    share_tags = {t for m in TAXONOMIES.values() for c in m["shares_on_issue"] for t in candidate_tags(c)}
    out = []
    for accn, f in filings.items():
        ends = set(f["dur"]) | (set(f["inst"]) & fye)
        if not ends:
            continue
        period_end = max(f["dur"]) if f["dur"] else max(ends)
        tax, cur = _taxonomy(f), _currency(f)
        fmap = field_map(tax, group)
        for end in ends:
            raw = {**f["dur"].get(end, {}), **f["inst"].get(end, {})}
            vals = {}
            for (t, tag), units in raw.items():
                if t == tax:
                    x = _pick_unit(units, cur, tag in share_tags)
                    if x is not None:
                        vals[tag] = x
            fields = {}
            for name, cands in fmap.items():
                got = resolve(cands, vals)
                if got is not None:
                    fields[name] = (got[0] / 1e6, got[1])
            if "borrowings_noncurrent" in fmap and not {"borrowings_current", "borrowings_noncurrent"} & set(fields):
                got = resolve(UNCLASSIFIED_DEBT[tax], vals)
                if got is not None:
                    fields["borrowings_noncurrent"] = (got[0] / 1e6, got[1])
            if not fields:
                continue
            extra = {}
            for name, cands in CHECK_TAGS[tax].items():
                got = resolve(cands, vals)
                if got is not None:
                    extra[name] = got[0] / 1e6
            out.append({"accn": accn, "form": f["form"], "filed": f["filed"], "end": end,
                        "is_current": end == period_end, "currency": cur, "fields": fields,
                        "check": checks(fields, extra)})
    return out


def point_in_time(snaps: list[dict]) -> list[dict]:
    """SPEC §4.4 point-in-time rows from filing snapshots, per (period end, field):

    - `current`: the first-filed value from a filing that reports on that period (the year's 10-K / 20-F);
    - `comparative`: any later filing whose value differs from the last emitted one (restatement), and, when no
      filing reports on the period as its current year (e.g. pre-XBRL years), the first value seen as a
      prior-year column.
    `report_date` is the SEC filed date of the filing the value comes from.
    """
    by_key: dict[tuple[str, str], list[tuple]] = {}
    for s in snaps:
        for name, (val, method) in s["fields"].items():
            by_key.setdefault((s["end"], name), []).append(
                (s["filed"], s["accn"], not s["is_current"], val, method, s))
    rows = []
    for (end, name), obs in by_key.items():
        obs.sort(key=lambda o: (o[0], o[2], o[1]))
        current = next((o for o in obs if not o[2]), None)
        last = None
        for o in obs:
            filed, accn, _, val, method, s = o
            if o is current:
                basis = "current"
            elif last is not None and round(val, 6) == round(last, 6):
                continue
            else:
                basis = "comparative"
            last = val
            rows.append({"period_end": end, "fiscal_year": fiscal_year(end), "report_date": filed,
                         "basis": basis, "field": name, "value": val, "currency": s["currency"],
                         "doc_ids_id": accn, "page": "", "method": method, "check": s["check"],
                         "form": s["form"]})
    return rows


def company_rows(cik: int, sub: dict, facts: dict) -> list[dict]:
    """All output rows for one company, or [] if it is out of scope (SIC, < MIN_CURRENT_YEARS annual reports)."""
    group = sic_group(sub.get("sic"))
    if group is None:
        return []
    rows = [r for r in point_in_time(snapshots(collect_filings(facts), group)) if r["fiscal_year"] >= MIN_FY]
    # A fiscal-year-end change can map two period ends to one fiscal year: keep the later period end.
    keep_end: dict[int, str] = {}
    for r in rows:
        keep_end[r["fiscal_year"]] = max(keep_end.get(r["fiscal_year"], ""), r["period_end"])
    rows = [r for r in rows if r["period_end"] == keep_end[r["fiscal_year"]]]
    if len({r["fiscal_year"] for r in rows if r["basis"] == "current"}) < MIN_CURRENT_YEARS:
        return []
    extra = {"ticker": f"CIK{cik:010d}", "cik": cik, "sic": int(sub["sic"]), "group": group,
             "name": sub.get("name") or facts.get("entityName", ""),
             # EDGAR business-address state/country code (US state, or e.g. "C3" = Australia) for domain filters.
             "location": (sub.get("addresses", {}).get("business", {}) or {}).get("stateOrCountry") or ""}
    return [{**r, **extra} for r in rows]


def _build_chunk(ciks: list[int]) -> pd.DataFrame:
    rows = []
    for cik in ciks:
        sub, facts = load_company(cik)
        if sub and facts:
            rows.extend(company_rows(cik, sub, facts))
    return pd.DataFrame(rows, columns=list(FACT_COLUMNS) + list(EXTRA_COLUMNS))


def build(workers: int = 8) -> pd.DataFrame:
    """Map every downloaded company to `data/sec/facts.parquet` (SPEC §4.2 columns + EXTRA_COLUMNS)."""
    ciks = list_ciks()
    chunks = [ciks[i:i + 200] for i in range(0, len(ciks), 200)]
    parts = []
    with ProcessPoolExecutor(workers) as ex:
        for i, df in enumerate(ex.map(_build_chunk, chunks)):
            parts.append(df)
            if (i + 1) % 10 == 0:
                log.info("build: %d/%d chunks", i + 1, len(chunks))
    df = pd.concat(parts, ignore_index=True)
    for c in ("ticker", "basis", "field", "currency", "page", "method", "check", "group", "name", "form", "location"):
        df[c] = df[c].astype("category")
    df = df.sort_values(["cik", "fiscal_year", "field", "report_date", "basis"], ignore_index=True)
    df.to_parquet(FACTS_PATH, index=False)
    log.info("wrote %s: %d rows, %d companies", FACTS_PATH, len(df), df["cik"].nunique())
    return df


# ------------------------------------------------------------------------------------------- coverage

# Spot-check companies: (CIK, fiscal year) across groups and both taxonomies.
SPOT_CHECKS = ((320193, 2023), (19617, 2019), (104169, 2016), (726728, 2021), (5272, 2015), (811809, 2022))
SPOT_FIELDS = ("revenue", "npat", "total_assets", "total_equity", "cfo", "total_liabilities")


def _raw_value(facts: dict, accn: str, end: str, tag: str) -> float | None:
    """Look a single tag's value up directly in the raw company-facts JSON (annual duration or instant)."""
    for tax in TAXONOMIES:
        for items in facts.get("facts", {}).get(tax, {}).get(tag, {}).get("units", {}).values():
            for it in items:
                if it["accn"] == accn and it["end"] == end and (
                        "start" not in it or MIN_DAYS <= _days(it["start"], end) <= MAX_DAYS):
                    return float(it["val"]) / 1e6
    return None


def spot_check(df: pd.DataFrame) -> pd.DataFrame:
    """Re-derive selected current values from the raw company-facts JSON, independently of the build path."""
    out = []
    for cik, fy in SPOT_CHECKS:
        sel = df[(df.cik == cik) & (df.fiscal_year == fy) & (df.basis == "current") & df.field.isin(SPOT_FIELDS)]
        _, facts = load_company(cik)
        if facts is None:
            continue
        for r in sel.itertuples():
            m = str(r.method).removeprefix("xbrl:")
            if "+" in m:
                raw = sum(_raw_value(facts, r.doc_ids_id, r.period_end, t) or 0.0 for t in m.split("+"))
            elif "-" in m:
                a, b = m.split("-")
                raw = (_raw_value(facts, r.doc_ids_id, r.period_end, a) or 0.0) - (
                    _raw_value(facts, r.doc_ids_id, r.period_end, b) or 0.0)
            else:
                raw = _raw_value(facts, r.doc_ids_id, r.period_end, m)
            out.append({"company": r.name, "cik": cik, "fy": fy, "form": r.form, "accession": r.doc_ids_id,
                        "field": r.field, "value_m": r.value, "raw_json_m": raw, "currency": r.currency,
                        "tag": m, "match": raw is not None and abs(raw - r.value) < 1e-6})
    return pd.DataFrame(out)


def _md(df: pd.DataFrame, floatfmt: str = "{:.0f}") -> str:
    cols = [str(c) for c in df.columns]
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for row in df.itertuples(index=False):
        cells = [floatfmt.format(x) if isinstance(x, float) else str(x) for x in row]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def coverage() -> str:
    """Write data/sec/coverage.md: companies, company-years by group and year, field fill rates, checks, spot-checks."""
    from arf.schema import FIELDS, GROUPS

    df = pd.read_parquet(FACTS_PATH)
    for c in ("field", "basis", "group", "check", "method", "name", "form", "currency"):
        df[c] = df[c].astype(str)
    cur = df[df.basis == "current"]
    cy = cur.drop_duplicates(["cik", "fiscal_year"])[["cik", "fiscal_year", "group"]]
    parts = ["# SEC XBRL facts coverage (`data/sec/facts.parquet`)\n",
             f"Built {date.today().isoformat()} by `uv run python -m arf.sec build`. "
             f"{len(df):,} rows ({len(cur):,} current, {len(df) - len(cur):,} comparative); "
             f"{df.cik.nunique():,} companies; {len(cy):,} company-years with current-basis values "
             f"(fiscal years {cy.fiscal_year.min()}–{cy.fiscal_year.max()}).\n",
             "Company-year = a (CIK, fiscal year) with at least one value first reported in that year's own annual "
             "report. Fiscal year = calendar year in which the period ends.\n"]
    comp = df.groupby("group").cik.nunique().reindex(GROUPS).fillna(0).astype(int)
    parts += ["## Companies by group\n", _md(comp.rename("companies").reset_index()), ""]
    forms = df.drop_duplicates(["cik", "doc_ids_id"]).form.value_counts()
    parts += ["## Filings by form\n", _md(forms.rename("filings").rename_axis("form").reset_index()), ""]
    curr = df.drop_duplicates("cik").currency.value_counts().head(10)
    parts += ["## Reporting currency (companies, top 10)\n",
              _md(curr.rename("companies").rename_axis("currency").reset_index()), ""]
    tab = cy.pivot_table(index="fiscal_year", columns="group", values="cik", aggfunc="count").reindex(
        columns=list(GROUPS)).fillna(0).astype(int)
    tab["total"] = tab.sum(axis=1)
    parts += ["## Company-years by fiscal year and group\n", _md(tab.reset_index()), ""]
    # Fill rates: share of company-years (in groups where the field applies) with a current / any value.
    have_cur = cur.groupby(["field"]).apply(lambda g: set(zip(g.cik, g.fiscal_year)), include_groups=False)
    any_ = df[df.fiscal_year.isin(cy.fiscal_year.unique())]
    have_any = any_.groupby("field").apply(lambda g: set(zip(g.cik, g.fiscal_year)), include_groups=False)
    cy_keys = {g: set(zip(x.cik, x.fiscal_year)) for g, x in cy.groupby("group")}
    fill = []
    for f in FIELDS:
        groups = f.groups or GROUPS
        row = {"field": f.name}
        for g in GROUPS:
            keys = cy_keys.get(g, set())
            row[g] = (f"{100 * len(keys & have_cur.get(f.name, set())) / len(keys):.0f}"
                      if g in groups and keys else "–")
        keys = set().union(*(cy_keys.get(g, set()) for g in groups))
        row["all_current"] = f"{100 * len(keys & have_cur.get(f.name, set())) / max(1, len(keys)):.1f}"
        row["all_any_basis"] = f"{100 * len(keys & have_any.get(f.name, set())) / max(1, len(keys)):.1f}"
        top = cur[cur.field == f.name].method.value_counts(normalize=True).head(2)
        row["top_tags"] = "; ".join(f"{m.removeprefix('xbrl:')} {100 * p:.0f}%" for m, p in top.items())
        fill.append(row)
    parts += ["## Field fill rates (% of company-years, current basis)\n",
              "Per group: % of that group's company-years with a current-basis value; `–` = field not applicable "
              "(arf.schema groups). `all_any_basis` also counts values only available as later comparatives.\n",
              _md(pd.DataFrame(fill)), ""]
    snap = cur.drop_duplicates(["cik", "fiscal_year"])
    chk = {c: f"{100 * snap.check.str.contains(c).mean():.1f}%" for c in ("bs_balance", "npat_tax")}
    parts += ["## Consistency checks (company-years, current filing)\n",
              f"- `bs_balance` failed (assets ≠ liabilities + equity within 1%; mostly temporary/mezzanine equity "
              f"outside both totals): {chk['bs_balance']}\n"
              f"- `npat_tax` failed (npat ≠ pbt − tax within 2%, allowing tagged equity-method income, discontinued "
              f"operations and NCI profit as reconciling items): {chk['npat_tax']}\n"]
    au = df[df.location == "C3"].drop_duplicates("cik")
    parts += ["## Notes and caveats\n",
              "- Source: SEC company facts and submissions JSON from data.sec.gov (per CIK; the www.sec.gov bulk "
              "zips refused the declared User-Agent with HTTP 403). CIKs enumerated from the XBRL frames API "
              "(us-gaap/ifrs-full `Assets`, every calendar quarter).\n"
              "- Universe and SIC → group table: `src/arf/sec_map.py`. Companies need ≥ 3 fiscal years with "
              "current-basis values since 2005.\n"
              "- A blank means the filer did not tag the item in a standard taxonomy element (custom tags are not in "
              "company facts); it is not a zero. Debt-free companies, for example, usually tag no borrowings.\n"
              "- US GAAP presents expenses by function: `materials_expense` exists only for IFRS filers and "
              "`employee_expense` mainly for banks. Operating-lease liabilities and right-of-use assets exist from "
              "ASC 842 (fiscal 2019+); earlier lease fields are capital/finance leases only.\n"
              "- Unclassified balance sheets (most REITs): total debt is recorded as `borrowings_noncurrent` "
              "(see `UNCLASSIFIED_DEBT`).\n"
              "- IFRS banks: `revenue` and `other_income` blank (no standard total-operating-income element).\n"
              f"- {len(au)} companies have an Australian business address (EDGAR code C3, column `location`), "
              "e.g. Westpac (20-F). The address is not a complete ASX-listing flag (BHP Group, CIK 811809, has no "
              "business address on EDGAR), so excluding ASX dual listings from pretraining needs a CIK list.\n"]
    sc = spot_check(df)
    parts += ["## Spot-checks against the raw XBRL JSON\n",
              "Each value re-read from the company-facts JSON by accession, tag and period end, independently of "
              f"the build code path. {int(sc['match'].sum())}/{len(sc)} match.\n",
              _md(sc, "{:,.1f}"), ""]
    text = "\n".join(parts) + "\n"
    COVERAGE_PATH.write_text(text)
    log.info("wrote %s", COVERAGE_PATH)
    return text


# ----------------------------------------------------------------------------------------------- CLI


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="arf.sec", description=__doc__.splitlines()[0])
    ap.add_argument("command", choices=("download", "build", "coverage"))
    ap.add_argument("--workers", type=int, default=8, help="build: worker processes")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    if args.command == "download":
        download()
    elif args.command == "build":
        build(workers=args.workers)
        coverage()
    else:
        coverage()


if __name__ == "__main__":
    main()
