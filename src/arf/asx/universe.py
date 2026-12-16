"""Universe: current S&P/ASX 200 constituents plus verified historical distress cases (SPEC §3).

Sources (accessed 2026-12-16):
- Constituents: Wikipedia "S&P/ASX 200" (https://en.wikipedia.org/wiki/S%26P/ASX_200), revision last edited
  2026-12-08; used for universe selection only. Snapshot: ``data/universe/wikipedia_asx200_2026-12-16.csv``.
- GICS industry group and official name: ASX "ASX listed companies" CSV
  (https://www.asx.com.au/asx/research/ASXListedCompanies.csv). Snapshot: ``ASXListedCompanies_2026-12-16.csv``.
- Listing date: ASX company header JSON (https://asx.api.markitdigital.com/asx-research/1.0/companies/{code}/header);
  only ``dateListed`` and ``industryGroup`` are kept (no price fields are stored).
- Former codes: ``data/universe/code_changes.csv`` (curated, each row cites an ASX announcement or listing record).
- Distress cases: ``data/universe/distress_cases.csv`` (verified from ASX announcements) with their group in
  ``data/universe/distress_meta.csv``.
"""
from __future__ import annotations

import csv
import io
import json
import re

import pandas as pd

from . import TODAY, UNIVERSE_DIR, Fetcher

WIKI_URL = "https://en.wikipedia.org/wiki/S%26P/ASX_200"
LISTED_URL = "https://www.asx.com.au/asx/research/ASXListedCompanies.csv"
HEADER_URL = "https://asx.api.markitdigital.com/asx-research/1.0/companies/{code}/header"

UNIVERSE_COLUMNS = ["ticker", "name", "gics_industry_group", "group", "former_codes", "listed_date", "source"]

GROUP_BY_GICS_IG = {
    "Banks": "bank",
    "Insurance": "insurer",
    "Equity Real Estate Investment Trusts (REITs)": "reit",
    "Financial Services": "divfin",  # GICS 2023 name of "Diversified Financials"
    "Diversified Financials": "divfin",
}


def group_for(gics_industry_group: str) -> str:
    """SPEC §3 sector group from a GICS industry group name (default ``nonfin``)."""
    return GROUP_BY_GICS_IG.get((gics_industry_group or "").strip(), "nonfin")


def parse_wikipedia(html: str) -> pd.DataFrame:
    """The 200-row constituents table (Code, Company, Sector) from the Wikipedia page."""
    tables = pd.read_html(io.StringIO(html))
    t = next(t for t in tables if {"Code", "Company", "Sector"} <= set(t.columns) and len(t) >= 150)
    t = t[["Code", "Company", "Sector"]].rename(columns=str.lower)
    t["code"] = t["code"].astype(str).str.strip().str.upper()
    return t.reset_index(drop=True)


def parse_listed(text: str) -> pd.DataFrame:
    """ASXListedCompanies.csv (two preamble lines) -> code, name, gics_industry_group."""
    lines = text.splitlines()
    start = next(i for i, l in enumerate(lines) if l.startswith("Company name"))
    df = pd.read_csv(io.StringIO("\n".join(lines[start:])), dtype=str)
    df.columns = ["name", "code", "gics_industry_group"]
    return df


CODE_CHANGE_COLUMNS = ["ticker", "former_code", "changed_on", "evidence_ids_id", "evidence_url", "note"]


def load_code_changes() -> pd.DataFrame:
    """Curated ASX code changes (``code_changes.csv``): ticker, former_code, changed_on (first trading/announcement
    day under the new code), evidence_ids_id / evidence_url (ASX announcement evidencing the change), note."""
    p = UNIVERSE_DIR / "code_changes.csv"
    return pd.read_csv(p, dtype=str).fillna("") if p.exists() else pd.DataFrame(columns=CODE_CHANGE_COLUMNS)


# Headline patterns used to find candidate distress announcements; every case kept in distress_cases.csv was
# checked by reading the cited announcement (headline and document).
DISTRESS_PATTERNS = [
    ("administration", r"voluntary administ|administrators? appointed|appointment of (voluntary )?administrator"),
    ("receivership", r"receivers?( and managers?)? appointed|appointment of receivers?|receivership"),
    ("liquidation", r"liquidators? appointed|appointment of (a )?liquidator|winding up|liquidation"),
    ("doca", r"deed of company arrangement|\bDOCA\b"),
    ("creditor_scheme", r"creditors'? scheme|scheme of arrangement .*creditor|creditor scheme"),
    ("lender_recapitalisation", r"recapitali[sz]ation|debt for equity|debt-for-equity|debt to equity|"
                                r"restructur\w+ .*(lender|noteholder|creditor|debt)|standstill|lender support"),
]


def scan_distress(rows: list[dict]) -> list[tuple[str, dict]]:
    """(event_type, announcement row) for headlines matching DISTRESS_PATTERNS, in date order."""
    out = []
    for r in rows:
        for kind, pat in DISTRESS_PATTERNS:
            if re.search(pat, r["headline"], re.I):
                out.append((kind, r))
                break
    return sorted(out, key=lambda x: (x[1]["date"], x[1]["time"]))


def former_codes_str(changes: pd.DataFrame, ticker: str) -> str:
    """``CODE:YEAR`` entries (year the code changed away from CODE), ``;``-separated, oldest first."""
    rows = changes[changes.ticker == ticker].sort_values("changed_on")
    return ";".join(f"{r.former_code}:{r.changed_on[:4]}" for r in rows.itertuples())


def load_overrides() -> pd.DataFrame:
    """Curated corrections (``overrides.csv``): Wikipedia code fixes, code changes, GICS/group judgement calls."""
    p = UNIVERSE_DIR / "overrides.csv"
    cols = ["wiki_code", "ticker", "gics_industry_group", "group", "note"]
    return pd.read_csv(p, dtype=str).fillna("") if p.exists() else pd.DataFrame(columns=cols)


def build(fetcher: Fetcher) -> pd.DataFrame:
    """Write ``universe.csv`` (and the dated source snapshots) and return it."""
    from .announcements import fetch_year

    UNIVERSE_DIR.mkdir(parents=True, exist_ok=True)
    wiki = parse_wikipedia(fetcher.get_text(WIKI_URL))
    wiki.to_csv(UNIVERSE_DIR / f"wikipedia_asx200_{TODAY}.csv", index=False)
    listed_text = fetcher.get_text(LISTED_URL)
    (UNIVERSE_DIR / f"ASXListedCompanies_{TODAY}.csv").write_text(listed_text)
    listed = parse_listed(listed_text).set_index("code")
    changes = load_code_changes()
    ovr = load_overrides().set_index("wiki_code")

    rows, headers = [], {}
    for wcode in wiki.code:
        o = ovr.loc[wcode] if wcode in ovr.index else None
        code = o.ticker if o is not None and o.ticker else wcode
        try:
            hdr = json.loads(fetcher.get_text(HEADER_URL.format(code=code.lower()))).get("data", {})
        except RuntimeError:  # code unknown to ASX (delisted since the Wikipedia revision)
            hdr = {}
        headers[code] = {"dateListed": hdr.get("dateListed", ""), "industryGroup": hdr.get("industryGroup", ""),
                         "displayName": hdr.get("displayName", "")}
        src = [f"Wikipedia S&P/ASX 200 (accessed {TODAY}, rev. 2026-12-08)"]
        if code in listed.index:
            name, ig = listed.at[code, "name"], listed.at[code, "gics_industry_group"]
            src.append(f"GICS: ASXListedCompanies.csv ({TODAY})")
        else:
            name, ig = headers[code]["displayName"], headers[code]["industryGroup"]
            page = fetch_year(fetcher, int(TODAY[:4]), code=code)
            name = name or page.company
            src.append("not in ASXListedCompanies.csv" + (f"; removed from official list {page.delisted}"
                                                          if page.delisted else ""))
        group = group_for(ig)
        if o is not None:
            ig = o.gics_industry_group or ig
            group = o.group or group_for(ig)
            src.append(o.note)
        rows.append({"ticker": code, "name": name, "gics_industry_group": ig, "group": group,
                     "former_codes": former_codes_str(changes, code),
                     "listed_date": headers[code]["dateListed"], "source": "; ".join(src)})
    (UNIVERSE_DIR / f"asx_headers_{TODAY}.json").write_text(json.dumps(headers, indent=1, sort_keys=True))

    meta_p = UNIVERSE_DIR / "distress_meta.csv"
    if meta_p.exists():
        have = {r["ticker"] for r in rows}
        for r in pd.read_csv(meta_p, dtype=str).fillna("").itertuples():
            if r.ticker not in have:
                rows.append({"ticker": r.ticker, "name": r.name, "gics_industry_group": r.gics_industry_group,
                             "group": group_for(r.gics_industry_group),
                             "former_codes": former_codes_str(changes, r.ticker), "listed_date": r.listed_date,
                             "source": r.source})
    out = pd.DataFrame(rows, columns=UNIVERSE_COLUMNS)
    out.to_csv(UNIVERSE_DIR / "universe.csv", index=False, quoting=csv.QUOTE_MINIMAL)
    return out


def load() -> pd.DataFrame:
    return pd.read_csv(UNIVERSE_DIR / "universe.csv", dtype=str).fillna("")


def cross_check(wiki: pd.DataFrame, listed: pd.DataFrame) -> list[str]:
    """Wikipedia codes absent from the ASX listed-companies file (possible stale constituents)."""
    return sorted(set(wiki.code) - set(listed.code))
