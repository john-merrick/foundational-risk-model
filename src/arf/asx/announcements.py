"""Historical ASX announcement lists per code and year (SPEC §4.1 ``announcements/{CODE}.csv``).

Source: https://www.asx.com.au/asx/v2/statistics/announcements.do
- ``?by=asxCode&asxCode=WES&timeframe=Y&year=2015`` lists announcements of the *current* holder of a code.
  It does not return announcements released under a company's former code (verified 2026-12-16 for CTX/ALD,
  WPL/WDS, OST/ARI, LEI/CIM): ASX re-keys an issuer when its code changes and the old lists are not served.
- ``?by=issuerId&issuerId=N&timeframe=Y&year=Y`` lists a specific issuer (used for delisted companies; the ids
  appear on code pages under "Other companies that have used the code").

Each list row gives: release date, time, a price-sensitive marker, headline, page count, file size and the
``displayAnnouncement.do?display=pdf&idsId=N`` link. No announcement type/category is given.
"""
from __future__ import annotations

import csv
import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

from . import ANN_DIR, ANN_PAGE, ASX_BASE, DISPLAY_URL, FIRST_YEAR, LAST_YEAR, Fetcher

COLUMNS = ["code", "date", "time", "price_sensitive", "headline", "pages", "ids_id", "url"]


@dataclass
class AnnPage:
    """Parsed announcements.do result page."""

    company: str = ""
    code: str = ""
    delisted: str = ""  # ISO date of delisting notice, if shown
    other_issuer_ids: list[str] = field(default_factory=list)
    rows: list[dict] = field(default_factory=list)
    code_matched: bool = True  # False when ASX says the code matches no company


def _iso_date(s: str) -> str:
    return datetime.strptime(s.strip(), "%d/%m/%Y").strftime("%Y-%m-%d")


def _iso_time(s: str) -> str:
    s = s.strip().lower()
    return datetime.strptime(s, "%I:%M %p").strftime("%H:%M") if s else ""


def parse_page(html: str) -> AnnPage:
    """Parse one announcements.do page into company metadata and announcement rows."""
    soup = BeautifulSoup(html, "lxml")
    page = AnnPage()
    text = re.sub(r"\s+", " ", soup.get_text(" "))
    if "does not match any companies code" in text:
        page.code_matched = False
    m = re.search(r"Company announcements for (.*?) \((\w+)\) Released between", text)
    if m:
        page.company, page.code = m.group(1).strip(), m.group(2)
    m = re.search(r"delisted as of (\d\d/\d\d/\d{4})", text)
    if m:
        page.delisted = _iso_date(m.group(1))
    reused = soup.find("a", attrs={"name": "reused"})
    if reused is not None:
        for a in reused.find_all_next("a", href=True):
            m = re.search(r"issuerId=(\d+)", a["href"])
            if m and m.group(1) not in page.other_issuer_ids:
                page.other_issuer_ids.append(m.group(1))
    for table in soup.find_all("table"):
        cap = table.find("caption")
        if cap is None or "Announcements released as" not in cap.get_text():
            continue
        released_as = cap.get_text().split("Announcements released as", 1)[1].strip()
        tbody = table.find("tbody") or table
        for tr in tbody.find_all("tr"):
            tds = tr.find_all("td")
            if len(tds) < 3:
                continue
            a = tds[2].find("a", href=True)
            m = re.search(r"idsId=(\d+)", a["href"]) if a else None
            if not m:
                continue
            tspan = tds[0].find("span", class_="dates-time")
            time_s = tspan.get_text() if tspan else ""
            date_s = tds[0].get_text(" ").replace(time_s, "").strip()
            pspan = a.find("span", class_="page")
            pm = re.search(r"(\d+)", pspan.get_text()) if pspan else None
            headline = a.find(string=True, recursive=False)
            headline = re.sub(r"\s+", " ", headline or a.get_text(" ")).strip()
            page.rows.append({
                "code": released_as,
                "date": _iso_date(date_s),
                "time": _iso_time(time_s),
                "price_sensitive": int(tds[1].find("img") is not None),
                "headline": headline,
                "pages": int(pm.group(1)) if pm else "",
                "ids_id": m.group(1),
                "url": ASX_BASE + a["href"].replace("&amp;", "&"),
            })
    return page


def page_url(year: int, code: str | None = None, issuer_id: str | None = None) -> str:
    if issuer_id:
        return f"{ANN_PAGE}?by=issuerId&issuerId={issuer_id}&timeframe=Y&year={year}"
    return f"{ANN_PAGE}?by=asxCode&asxCode={code}&timeframe=Y&year={year}"


def fetch_year(fetcher: Fetcher, year: int, code: str | None = None, issuer_id: str | None = None) -> AnnPage:
    """Fetch (cached) and parse one code-year or issuer-year page; the current year is refreshed daily."""
    max_age = 86400 if year >= LAST_YEAR else None
    return parse_page(fetcher.get_text(page_url(year, code, issuer_id), max_age=max_age))


def crawl(fetcher: Fetcher, code: str, issuer_id: str | None = None,
          years: range = range(FIRST_YEAR, LAST_YEAR + 1)) -> tuple[list[dict], list[int]]:
    """All announcement rows released as ``code`` in ``years`` (current holder, or a given issuer).

    Returns (rows sorted by date/time, years whose page could not be fetched after retries).
    """
    rows: dict[str, dict] = {}
    failed = []
    for y in years:
        try:
            page = fetch_year(fetcher, y, code=code, issuer_id=issuer_id)
        except Exception:  # persistent HTTP 5xx: leave uncached so a rerun retries it
            failed.append(y)
            continue
        for r in page.rows:
            if r["code"] == code:
                rows[r["ids_id"]] = r
    return sorted(rows.values(), key=lambda r: (r["date"], r["time"], r["ids_id"])), failed


def write_csv(rows: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)
    tmp.replace(path)


def issuers_for_code(fetcher: Fetcher, code: str, years: range = range(FIRST_YEAR, LAST_YEAR + 1)) -> list[dict]:
    """Every ASX issuer that has used ``code``: the current holder (``issuer_id`` '') and delisted holders.

    Returns dicts ``issuer_id``, ``name``, ``delisted`` and, for the current holder, the first/last announcement
    date and count in ``years``; delisted holders are described from one page (the year ASX links them under).
    Names are the ones ASX shows now (a delisted company may carry a later name, e.g. Arrium as
    'A.C.N. 004 410 833 LIMITED').
    """
    dates: list[str] = []
    others: dict[str, int] = {}
    cur = {"issuer_id": "", "name": "", "delisted": ""}
    for y in years:
        p = fetch_year(fetcher, y, code=code)
        if not p.code_matched:
            return []
        cur["name"], cur["delisted"] = p.company or cur["name"], p.delisted or cur["delisted"]
        dates += [r["date"] for r in p.rows if r["code"] == code]
        for i in p.other_issuer_ids:
            others.setdefault(i, y)
    dates.sort()
    res = [cur | {"first": dates[0] if dates else "", "last": dates[-1] if dates else "", "n": len(dates)}]
    for i, y in others.items():
        p = fetch_year(fetcher, y, issuer_id=i)
        res.append({"issuer_id": i, "name": p.company, "delisted": p.delisted, "first": "", "last": "", "n": ""})
    return res


def read_csv(code: str) -> list[dict]:
    p = ANN_DIR / f"{code}.csv"
    if not p.exists():
        return []
    with p.open() as f:
        return list(csv.DictReader(f))


# --- former codes: ASX company-research API (Markit Digital) ------------------------------------------------
# ASX no longer serves v2 lists for a code a company has changed away from (see module docstring). The API behind
# the asx.com.au company pages lists announcements per *entity* across its codes, with the same idsId (middle part
# of ``documentKey``, e.g. '2995-01712349-6A752962'). Its history starts in late 2008 and has gaps (e.g. none for
# Caltex/CTX between 2019-05-29 and the change to ALD on 2020-05-28). It gives no page count.

MARKIT = "https://asx.api.markitdigital.com/asx-research/1.0"
_SYD = ZoneInfo("Australia/Sydney")
MARKIT_FILE = MARKIT + "/file/{document_key}"


def entity_xid(fetcher: Fetcher, code: str) -> str:
    """Markit entity id of the company currently quoted under ``code`` (predictive search)."""
    d = json.loads(fetcher.get_text(f"{MARKIT}/search/predictive?searchText={code}"))
    ids = [str(i["xidEntity"]) for i in d["data"].get("items", []) if i.get("symbol") == code and i.get("xidEntity")]
    if not ids:
        raise LookupError(f"no entity for {code}")
    return ids[0]


def entity_items(fetcher: Fetcher, xid: str) -> list[dict]:
    """All announcement items of an entity (100 per page; cached per page)."""
    items: list[dict] = []
    for page in range(1000):
        url = f"{MARKIT}/markets/announcements?entityXids[]={xid}&page={page}&itemsPerPage=100"
        got = json.loads(fetcher.get_text(url, max_age=86400 if page == 0 else None))["data"].get("items", [])
        items += got
        if len(got) < 100:
            return items
    return items


def markit_row(item: dict, code: str) -> dict:
    """An entity-API item as an announcements row (release time converted from UTC to Sydney time). ``url`` is the
    API's file route: ASX's displayAnnouncement.do answers 'cannot display PDF' for items filed under a former code."""
    ts = datetime.fromisoformat(item["date"].replace("Z", "+00:00")).astimezone(_SYD)
    ids = item["documentKey"].split("-")[1]
    return {"code": code, "date": ts.strftime("%Y-%m-%d"), "time": ts.strftime("%H:%M"),
            "price_sensitive": int(bool(item.get("isPriceSensitive"))),
            "headline": re.sub(r"\s+", " ", item["headline"]).strip(), "pages": "", "ids_id": ids,
            "url": MARKIT_FILE.format(document_key=item["documentKey"])}


def former_code_rows(fetcher: Fetcher, current_code: str, former_code: str, before: str, after: str = "") -> list[dict]:
    """Announcements released under ``former_code`` (from ``after``, the previous code change, to ``before``, this
    change) by the entity now quoted as ``current_code``. The entity API files some pre-change items under the current
    symbol (e.g. Atlas Arteria's MQA-era items appear as ALX), so items of either symbol in that window are taken as
    ``former_code``."""
    items = entity_items(fetcher, entity_xid(fetcher, current_code))
    rows = {}
    for it in items:
        if it.get("symbol") in (former_code, current_code):
            r = markit_row(it, former_code)
            if after <= r["date"] < before:
                rows[r["ids_id"]] = r
    return sorted(rows.values(), key=lambda r: (r["date"], r["time"], r["ids_id"]))
