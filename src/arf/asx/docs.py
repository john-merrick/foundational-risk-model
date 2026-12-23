"""Select, download and paginate one primary full-year document per ticker and fiscal year (SPEC §4.1).

Selection (from ``data/asx/announcements/{CODE}.csv`` of the ticker's current and former codes):
1. Classify headlines: ``annual_report`` (incl. 'Annual Financial Report', 'Annual Report to shareholders',
   SEC 10-K/20-F annual reports of foreign issuers), ``appendix_4e``, ``preliminary_final``,
   ``full_year_statements``; half-year, quarterly, meeting, sustainability, presentation etc. are excluded.
2. Fiscal year (calendar year in which the FY ends): from the period end parsed from the downloaded document
   ('for the year ended 30 June 2015') when available, else provisional from the ticker's inferred year-end month
   (the latest year-end before the lodgement date).
3. Per ticker-year keep the best rank: full annual report < SEC annual report < full-year statements <
   Appendix 4E / preliminary final < concise annual report; ties -> latest lodgement (corrections), then more pages.
   Annual reports lodged in parts on one day are kept together (one row per part, flagged ``part=k/n``).

Download: displayAnnouncement.do terms page -> ``pdfURL`` -> ``data/asx/docs/{TICKER}/{fy}_{ids_id}.pdf``;
pages: ``pdftotext -layout`` split at form feeds -> ``pages/{ids_id}/{page:04d}.txt`` (1-based).
"""
from __future__ import annotations

import csv
import json
import logging
import re
import subprocess
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import pandas as pd

from . import ANN_DIR, DISPLAY_URL, DOCS_DIR, TODAY, UNIVERSE_DIR, Fetcher
from . import ocr
from ..extract import locate
from .announcements import MARKIT
from .ocr import load_log

log = logging.getLogger("arf.asx")

INDEX_COLUMNS = ["ticker", "code", "fiscal_year", "period_end", "doc_type", "date", "ids_id", "url", "pdf_url",
                 "path", "pages", "flags", "ocr"]
FIRST_FY = 2008
MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                      "september", "october", "november", "december"], 1)}
MONTH_ABBR = {m[:3]: i for m, i in MONTHS.items()}

# --- headline classification -------------------------------------------------------------------------------

_NOT_FULL_YEAR = re.compile(
    r"half[- ]?year|half yearly|\bhalf\b|interim|quarter|\b4D\b|\b4C\b|\b5B\b|\bQ[1-4]\b|six months|"
    r"\b1H\b|\bH1\b|\bHY\b|december half|10-Q", re.I)
# never a periodic document
_NOT_DOC = re.compile(
    r"\bletter|availab|online|notification|mailing|d[ei]spatch|reminder|presentation|webcast|teleconference|"
    r"briefing|speech|address|media release|investor call|conference call|timetable|request|extension|requirements|"
    r"waiver|delay|deferral|relief|summary of|highlights|key dates|calendar|form 11-k|\b8-K\b|"
    r"proxy statement|update on|results? (announcement|commentary|release)|investor (pack|report)", re.I)
# not a periodic document unless the headline also names the annual report (e.g. 'Annual Report and Notice of AGM')
_SECONDARY = re.compile(
    r"sustainab|responsib|tax\b|modern slavery|climate|\besg\b|annual review|shareholder review|proxy|notice|"
    r"\bagm\b|meeting|remuneration|governance|date of", re.I)
_AR = re.compile(r"annual (financial |statutory )?reports?\b|annual accounts|report to (share|security|unit)"
                 r"holders|integrated report|annual financial reporting documents", re.I)
_SEC_AR = re.compile(r"\b10-K\b|\b20-F\b", re.I)
_4E = re.compile(r"appendix\s*4\s*e|app\.?\s*4\s*e|\b4E\b", re.I)
_PRELIM = re.compile(r"preliminary final|preliminary (annual |full[- ]year )?(financial )?(report|statement|results?)",
                     re.I)
_FY_STATEMENTS = re.compile(
    r"(financial report|financial statements|statutory accounts|annual accounts|full[- ]year accounts|"
    r"financial accounts|year accounts)", re.I)
_FY_HINT = re.compile(r"full[- ]year|year ended|year ending|annual|\bFY\d|30 june|31 december|30 september|31 march|"
                      r"financial year|statutory", re.I)
_CONCISE = re.compile(r"concise", re.I)
_PART = re.compile(r"\bpart\s*(\d+|one|two|three|four|i{1,3}|iv)\b|\((\d) of (\d)\)|\b(\d) of (\d)\b", re.I)
_WORDNUM = {"one": 1, "two": 2, "three": 3, "four": 4, "i": 1, "ii": 2, "iii": 3, "iv": 4}
_CORRECTION = re.compile(r"correct|amend|addend|errat|replacement|revised|re-?issue|updated", re.I)
_RESULTS = re.compile(r"\bresults?\b(?! of\b)", re.I)
_RESULTS_FY = re.compile(r"full[- ]year|annual|year ended|year ending|financial year|\bFY\s?\d{2,4}\b|\b(?:19|20)\d\d\b",
                         re.I)
_RESULTS_OTHER = re.compile(r"drill|assay|explor|production|operat|sales|trial|study|auction|tender|vote|poll|"
                            r"election|offer|survey|test", re.I)

RANK = {"annual_report": 0, "annual_report_sec": 1, "full_year_statements": 2, "appendix_4e": 3,
        "preliminary_final": 3, "annual_report_concise": 4, "full_year_statements_nohint": 5, "results_doc": 6}


def classify(headline: str) -> str | None:
    """Candidate kind for a headline (a RANK key), or None if it is not a full-year periodic document."""
    h = headline.strip()
    if _NOT_FULL_YEAR.search(h) or _NOT_DOC.search(h):
        return None
    is_ar = bool(_AR.search(h))
    if _SECONDARY.search(h) and not is_ar:
        return None
    if is_ar:
        if _CONCISE.search(h):
            return "annual_report_concise"
        return "annual_report_sec" if _SEC_AR.search(h) and not re.search(r"annual report (and|&)", h, re.I) \
            else "annual_report"
    if _4E.search(h):
        return "appendix_4e"
    if _PRELIM.search(h):
        return "preliminary_final"
    if _SEC_AR.search(h):
        return "annual_report_sec"
    if _FY_STATEMENTS.search(h):
        return "full_year_statements" if _FY_HINT.search(h) else "full_year_statements_nohint"
    if re.search(r"(annual|full[- ]year|FY\s?\d\d) (results|disclosures)$", h, re.I) or (
            _RESULTS.search(h) and _RESULTS_FY.search(h) and not _RESULTS_OTHER.search(h)):
        # e.g. 'AIA - FY22 Annual Results', 'QBE 2010 Results', 'Results for the Year Ended 31 March 2018' (full
        # statements pack of NZ/dual-listed issuers); used only if >= 40 pages and nothing better was lodged
        return "results_doc"
    return None


def doc_type(kind: str) -> str:
    """SPEC §4.1 doc_type for a candidate kind."""
    if kind.startswith("annual_report"):
        return "annual_report"
    if kind.startswith("full_year_statements") or kind == "results_doc":
        return "full_year_statements"
    return kind


def part_number(headline: str) -> int | None:
    m = _PART.search(headline)
    if not m:
        return None
    g = next(x for x in m.groups() if x)
    return int(g) if g.isdigit() else _WORDNUM.get(g.lower())


# --- fiscal year ---------------------------------------------------------------------------------------------

def months_after(fye_month: int, d: date) -> int:
    """Whole months from the end of the most recent ``fye_month`` to the lodgement date's month (0..11)."""
    return (d.month - fye_month) % 12


def infer_fye_month(cands: list[tuple[str, date]]) -> int | None:
    """Year-end month most consistent with lodgement dates of (kind, date) candidates.

    Score: Appendix 4E / preliminary reports lodged 1-3 months after the year-end month (Listing Rule 4.3A: within
    2 months; foreign filers bundling a 10-K are later), annual reports 1-4 months after. Ties -> quarter-end
    months (most ASX year ends; 52/53-week years end near them), then the larger mean lag.
    """
    cands = [(k, d) for k, d in cands if k in ("appendix_4e", "preliminary_final") or k.startswith("annual_report")]
    if not cands:
        return None
    best = None
    for m in range(1, 13):
        score, lags = 0, []
        for kind, d in cands:
            lag = months_after(m, d)
            score += 1 <= lag <= (3 if kind in ("appendix_4e", "preliminary_final") else 4)
            lags.append(lag)
        key = (score, m % 3 == 0, sum(lags) / len(lags))
        if best is None or key > best[0]:
            best = (key, m)
    return best[1]


def provisional_fy(fye_month: int, d: date) -> int:
    """Calendar year of the latest ``fye_month`` year end strictly before lodgement month."""
    return d.year if d.month > fye_month else d.year - 1


_DATE = r"(\d{1,2})(?:st|nd|rd|th)?\s+(january|february|march|april|may|june|july|august|september|october|" \
        r"november|december),?\s+(\d{4})"
_PERIOD = re.compile(r"(?:year|period|twelve months|12 months)\s+(?:ended|ending)\s*:?\s*(?:on\s+)?" + _DATE, re.I)
_PERIOD_US = re.compile(r"(?:year|period)\s+ended\s+(january|february|march|april|may|june|july|august|september|"
                        r"october|november|december)\s+(\d{1,2}),?\s+(\d{4})", re.I)


def parse_period_end(pages: list[str], lodged: date | None = None) -> tuple[str, int]:
    """Reporting period end from 'year/period ended <date>' phrases -> (ISO date, mentions of that date).

    Dates on or after the lodgement date are ignored; among dates mentioned at least half as often as the most
    frequent one, the latest is taken (comparatives 'year ended 30 June 2014' are older than the current period).
    """
    c: Counter[str] = Counter()
    for text in pages:
        t = re.sub(r"\s+", " ", text)
        for d, mon, y in _PERIOD.findall(t):
            c[_iso(int(y), MONTHS[mon.lower()], int(d))] += 1
        for mon, d, y in _PERIOD_US.findall(t):
            c[_iso(int(y), MONTHS[mon.lower()], int(d))] += 1
    c = Counter({k: v for k, v in c.items() if k and (lodged is None or k < lodged.isoformat())})
    if not c:
        return "", 0
    top = max(c.values())
    pe = max(k for k, v in c.items() if v >= 0.5 * top)
    return pe, c[pe]


def _iso(y: int, m: int, d: int) -> str:
    try:
        return date(y, m, d).isoformat()
    except ValueError:
        return ""


# --- selection -----------------------------------------------------------------------------------------------

def load_period_ends() -> dict[str, dict]:
    p = DOCS_DIR / "period_ends.csv"
    if not p.exists():
        return {}
    with p.open() as f:
        return {r["ids_id"]: r for r in csv.DictReader(f)}


def ticker_codes(uni_row, issuers: pd.DataFrame) -> list[str]:
    """Announcement-file stems for a ticker: curated issuer rows (``issuers.csv``) or its own code, plus former
    codes whose history is available."""
    files = list(issuers.loc[issuers.ticker == uni_row.ticker, "file"]) or [uni_row.ticker]
    for fc in filter(None, uni_row.former_codes.split(";")):
        files.append(fc.split(":")[0])
    return list(dict.fromkeys(c for c in files if (ANN_DIR / f"{c}.csv").exists()))


def candidates_for(ticker: str, codes: list[str], classifier=classify) -> list[dict]:
    """Classified full-year candidates (``classify_h1``: half-year candidates). Rows without a page count
    (entity-API rows of former codes) take it from the document's page text once downloaded, so short notices drop
    out at the next selection round."""
    out = []
    for code in codes:
        with (ANN_DIR / f"{code}.csv").open() as f:
            for r in csv.DictReader(f):
                kind = classifier(r["headline"])
                if kind:
                    if not r["pages"].strip():
                        done = DOCS_DIR / ticker / "pages" / r["ids_id"] / "_done.json"
                        if done.exists():
                            r["pages"] = str(json.loads(done.read_text())["pages"])
                    out.append(r | {"ticker": ticker, "kind": kind, "d": date.fromisoformat(r["date"]),
                                    "part": part_number(r["headline"])})
    return out


def _pages(c: dict) -> int | None:
    return int(c["pages"]) if str(c["pages"]).strip() else None


def select_ticker(ticker: str, cands: list[dict], period_ends: dict[str, dict]) -> list[dict]:
    """Index rows (one primary document per fiscal year, all parts of a multi-part report) for one ticker."""
    if not cands:
        return []
    # provisional only (the period end parsed from the downloaded text replaces it); June when nothing votes
    fye = infer_fye_month([(c["kind"], c["d"]) for c in cands]) or 6
    by_fy: dict[int, list[dict]] = defaultdict(list)
    for c in cands:
        st = period_ends.get(c["ids_id"], {})
        pe = st.get("period_end", "")
        c["period_end"] = pe
        c["flags"] = []
        if st.get("words_per_1k") not in (None, "") and float(st["words_per_1k"]) < 5:
            c["flags"].append("text_unreadable_needs_ocr")
        prov = provisional_fy(fye, c["d"])
        if pe:
            c["fy"] = int(pe[:4])
            if c["fy"] != prov:
                c["flags"].append(f"fy_from_text_differs_from_lodgement({prov})")
            lag = (c["d"] - date.fromisoformat(pe)).days
            if not 0 <= lag <= 215:
                c["flags"].append(f"lodged_{lag}d_after_period_end")
        else:
            c["fy"] = prov
            c["flags"].append("fy_provisional")
        by_fy[c["fy"]].append(c)

    rows = []
    for fy in sorted(by_fy):
        if fy < FIRST_FY:
            continue
        group = by_fy[fy]
        # the next FY's earliest candidate bounds corrections/duplicates
        nxt = min((c["d"] for c in by_fy.get(fy + 1, [])), default=None)
        group = [c for c in group if nxt is None or c["d"] < nxt] or group
        # rank among substantive documents: drop covers/notes far shorter than the longest statutory candidate
        # (SEC forms and results packs, often much longer, do not set the bar; rows from the entity API have no
        # page count and stay eligible)
        maxp = max((_pages(c) or 0 for c in group if c["kind"] not in ("results_doc", "annual_report_sec")),
                   default=0)
        eligible = [c for c in group if (_pages(c) is None and c["kind"] != "results_doc")
                    or (_pages(c) or 0) >= max(10, 0.3 * maxp) and (c["kind"] != "results_doc" or _pages(c) >= 40)]
        if not eligible:
            continue
        best_rank = min(RANK[c["kind"]] for c in eligible)
        best = [c for c in eligible if RANK[c["kind"]] == best_rank]
        best.sort(key=lambda c: (c["d"], _pages(c) or 0), reverse=True)
        # latest lodgement wins (re-lodged/corrected report), unless it is a short addendum/correction notice
        max_pages = max(_pages(c) or 0 for c in best)
        chosen = next(c for c in best if _pages(c) is None or _pages(c) >= 0.5 * max_pages)
        parts = [c for c in best if c["d"] == chosen["d"] and c["part"] is not None]
        if chosen["part"] is not None and len(parts) > 1:
            parts.sort(key=lambda c: c["part"])
            picked = [(c, [f"part={c['part']}/{len(parts)}"]) for c in parts]
        else:
            picked = [(chosen, [])]
        others = [c for c in best if c not in [p for p, _ in picked]]
        for c, extra in picked:
            flags = c["flags"] + extra
            later = [o for o in others if o["d"] > c["d"]]
            earlier = [o for o in others if o["d"] <= c["d"]]
            if earlier:
                flags.append("also_lodged=" + "|".join(o["ids_id"] for o in earlier[:5]))
            if later:
                flags.append("later_short_doc=" + "|".join(o["ids_id"] for o in later[:5]))
            if _CORRECTION.search(c["headline"]):
                flags.append("correction_headline")
            if c["kind"] not in ("annual_report", "appendix_4e", "preliminary_final", "full_year_statements"):
                flags.append(f"kind={c['kind']}")
            rows.append({"ticker": ticker, "code": c["code"], "fiscal_year": fy, "period_end": c["period_end"],
                         "doc_type": doc_type(c["kind"]), "date": c["date"], "ids_id": c["ids_id"],
                         "url": c["url"], "pdf_url": "", "path": "", "pages": c["pages"],
                         "flags": ";".join(flags), "ocr": "0"})
    return rows


def select_all(tickers: list[str] | None = None) -> pd.DataFrame:
    """Write ``index.csv`` for all universe tickers, keeping download results already recorded."""
    uni = pd.read_csv(UNIVERSE_DIR / "universe.csv", dtype=str).fillna("")
    issuers_p = UNIVERSE_DIR / "issuers.csv"
    issuers = pd.read_csv(issuers_p, dtype=str).fillna("") if issuers_p.exists() else pd.DataFrame(
        columns=["ticker", "code", "issuer_id", "file"])
    period_ends = load_period_ends()
    prev = load_index()
    rows = []
    for u in uni.itertuples():
        if tickers and u.ticker not in tickers:
            continue
        codes = ticker_codes(u, issuers)
        rows += select_ticker(u.ticker, candidates_for(u.ticker, codes), period_ends)
    idx = pd.DataFrame(rows, columns=INDEX_COLUMNS)
    if not prev.empty:  # carry over download results (pdf_url, path, page count)
        keep = prev.set_index("ids_id")[["pdf_url", "path", "pages"]]
        known = idx.ids_id.isin(keep.index) & (idx.ids_id.map(keep.path) != "")
        for col in ("pdf_url", "path", "pages"):
            idx.loc[known, col] = idx.loc[known, "ids_id"].map(keep[col])
    if tickers and not prev.empty:
        idx = pd.concat([prev[~prev.ticker.isin(tickers)], idx], ignore_index=True)
    from .ocr import load_log
    idx["ocr"] = idx.ids_id.isin(load_log()).map({True: "1", False: "0"})
    write_index(idx)
    write_coverage(idx, uni)
    return idx


def load_index() -> pd.DataFrame:
    p = DOCS_DIR / "index.csv"
    return pd.read_csv(p, dtype=str).fillna("") if p.exists() else pd.DataFrame(columns=INDEX_COLUMNS)


def write_index(idx: pd.DataFrame) -> None:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    idx = idx.sort_values(["ticker", "fiscal_year", "date", "ids_id"], key=lambda s: s.astype(str))
    tmp = DOCS_DIR / "index.csv.tmp"
    idx.to_csv(tmp, index=False)
    tmp.replace(DOCS_DIR / "index.csv")


# --- coverage ------------------------------------------------------------------------------------------------

COVERAGE_COLUMNS = ["ticker", "group", "fiscal_year", "period_end", "expected", "status", "detail"]
REPORT_DUE_DAYS = 120  # annual report due within ~4 months of year end (Appendix 4E within 2 months)


def _fy_end(fy: int, fye_month: int) -> date:
    nxt = date(fy + (fye_month == 12), fye_month % 12 + 1, 1)
    return date.fromordinal(nxt.toordinal() - 1)


def _distress_dates() -> dict[str, str]:
    """Earliest administration/receivership/liquidation date per distress-case ticker (reports stop after it)."""
    p = UNIVERSE_DIR / "distress_cases.csv"
    if not p.exists():
        return {}
    d = pd.read_csv(p, dtype=str).fillna("")
    d = d[d.event_type.isin(["administration", "receivership", "liquidation"])]
    return d.groupby("ticker").event_date.min().to_dict()


def coverage_rows(u, idx_t: pd.DataFrame, ann_dates: list[str], stop: str = "") -> list[dict]:
    """Coverage of one ticker. Expected fiscal years run from the later of FY2008 and the first full fiscal year
    after listing to the latest FY reported (or due while the company was still announcing, ``REPORT_DUE_DAYS``
    after year end); for companies no longer announcing, years ending after an administration/receivership/
    liquidation (``stop``) are not expected."""
    months = Counter(int(pe[5:7]) for pe in idx_t.period_end if pe)
    fye = months.most_common(1)[0][0] if months else 6
    ann_dates = sorted(ann_dates)
    first_ann, last_ann = (ann_dates[0], ann_dates[-1]) if ann_dates else ("", "")
    # no ASX listing date (delisted cases): the first announcement stands in, unless history under a former code
    # is missing (then the company was listed before it and every year from FY2008 is expected)
    listed = u.listed_date or ("" if u.former_codes else first_ann)
    have = {int(r.fiscal_year): r for r in idx_t.itertuples()}
    horizon = date.fromisoformat(min(TODAY, last_ann or TODAY))
    last_due = max([y for y in range(FIRST_FY, int(TODAY[:4]) + 1)
                    if (horizon - _fy_end(y, fye)).days >= REPORT_DUE_DAYS], default=FIRST_FY - 1)
    last_exp = max([last_due] + list(have))
    active = not last_ann or (date.fromisoformat(TODAY) - date.fromisoformat(last_ann)).days <= 90
    first_exp = FIRST_FY
    if listed:
        ld = date.fromisoformat(listed)
        first_exp = max(FIRST_FY, next(y for y in range(ld.year, ld.year + 3) if _fy_end(y - 1, fye) >= ld))
    out = []
    for fy in range(FIRST_FY, int(TODAY[:4]) + 1):
        pe = _fy_end(fy, fye)
        expected = first_exp <= fy <= last_exp
        row = {"ticker": u.ticker, "group": u.group, "fiscal_year": fy, "period_end": pe.isoformat()}
        if fy in have:
            r = have[fy]
            ok = bool(r.path)
            row |= {"expected": 1, "status": "found" if ok else "missing",
                    "detail": f"{r.doc_type}:{r.ids_id}" + ("" if ok else ":selected_not_downloaded")}
            out.append(row)
            continue
        if stop and pe.isoformat() > stop and not active:
            expected, detail = False, f"after_insolvency_event_{stop}"
        elif fy < first_exp:
            detail = f"before_first_full_fy_after_listing_{listed}"
        elif fy > last_exp:
            detail = "not_yet_due" if active else f"after_last_announcement_{last_ann}"
        elif not ann_dates:
            detail = "no_announcements_available"
        else:
            lo, hi = pe.isoformat(), date.fromordinal(pe.toordinal() + REPORT_DUE_DAYS).isoformat()
            if first_ann > hi:
                detail = ("former_code_history_unavailable_before_" if u.former_codes
                          else "announcement_history_starts_") + first_ann
            elif any(lo < d <= hi for d in ann_dates):
                detail = "no_full_year_document_headline"
            else:
                detail = f"no_announcements_{lo}_to_{hi}"
        row |= {"expected": int(expected), "status": "missing" if expected else "not_expected", "detail": detail}
        out.append(row)
    return out


def ticker_ann_dates(u, issuers: pd.DataFrame) -> list[str]:
    dates = []
    for c in ticker_codes(u, issuers):
        with (ANN_DIR / f"{c}.csv").open() as f:
            dates += [r["date"] for r in csv.DictReader(f)]
    return dates


def write_coverage(idx: pd.DataFrame, uni: pd.DataFrame) -> pd.DataFrame:
    """``coverage.csv``: ticker x fiscal year FY2008..current, ``found`` / ``missing`` / ``not_expected`` with the
    document or the reason (see ``coverage_rows``)."""
    issuers_p = UNIVERSE_DIR / "issuers.csv"
    issuers = pd.read_csv(issuers_p, dtype=str).fillna("") if issuers_p.exists() else pd.DataFrame(
        columns=["ticker", "code", "issuer_id", "file"])
    stops = _distress_dates()
    first = idx.drop_duplicates(["ticker", "fiscal_year"])
    out = []
    for u in uni.itertuples():
        out += coverage_rows(u, first[first.ticker == u.ticker], ticker_ann_dates(u, issuers), stops.get(u.ticker, ""))
    cov = pd.DataFrame(out, columns=COVERAGE_COLUMNS)
    cov.to_csv(DOCS_DIR / "coverage.csv", index=False)
    write_coverage_summary(cov, uni)
    return cov


NOTES_MARKER = "<!-- notes: kept when the tables above are regenerated -->"


def _md_table(df: pd.DataFrame) -> str:
    cols = [str(c) for c in df.columns]
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    lines += ["| " + " | ".join(str(v) for v in r) + " |" for r in df.itertuples(index=False)]
    return "\n".join(lines)


def write_coverage_summary(cov: pd.DataFrame, uni: pd.DataFrame) -> None:
    """``coverage_summary.md``: expected vs found ticker-years by fiscal year and group, and missing reasons.
    Text below ``NOTES_MARKER`` in an existing file is kept."""
    p = DOCS_DIR / "coverage_summary.md"
    notes = p.read_text().split(NOTES_MARKER, 1)[1] if p.exists() and NOTES_MARKER in p.read_text() else "\n"
    distress = set(uni.ticker[uni.source.str.startswith("distress case")])
    exp = cov[cov.expected == 1].assign(found=lambda d: d.status == "found",
                                        kind=lambda d: d.ticker.isin(distress).map({True: "distress", False: "current"}))

    def agg(by: str) -> pd.DataFrame:
        g = exp.groupby(by).agg(tickers=("ticker", "nunique"), expected=("found", "size"), found=("found", "sum"))
        g.loc["total"] = [exp.ticker.nunique(), len(exp), int(exp.found.sum())]
        g["found_pct"] = (100 * g.found / g.expected).round(1)
        return g.reset_index()

    reason = exp[~exp.found].detail.str.replace(r"_(\d{4}-\d{2}-\d{2}).*$", "", regex=True)
    reason = reason.str.replace(r":\d+:", ":", regex=True).str.replace(r"^\w+:", "", regex=True)
    reasons = reason.value_counts().rename_axis("reason").reset_index(name="ticker_years")
    worst = (exp.groupby("ticker").agg(expected=("found", "size"), found=("found", "sum"))
             .assign(missing=lambda d: d.expected - d.found).sort_values("missing", ascending=False))
    worst = worst[worst.missing > 0].head(25).reset_index()
    ocr_n = 0
    idx_p = DOCS_DIR / "index.csv"
    if idx_p.exists():
        idx = pd.read_csv(idx_p, dtype=str).fillna("")
        ocr_n = int((idx.get("ocr", pd.Series(dtype=str)) == "1").sum())
    text = f"""# ASX document coverage (generated {TODAY} by `arf.asx.docs.write_coverage`)

Universe: {uni.ticker.nunique()} tickers ({len(set(uni.ticker) - distress)} current ASX 200 constituents,
{len(distress & set(uni.ticker))} historical distress cases). Expected fiscal years per ticker: from the later of FY2008
and the first full fiscal year after listing, to the latest fiscal year reported (or due, {REPORT_DUE_DAYS} days after
year end, while the company was still announcing); for distress cases, years ending after the first administration,
receivership or liquidation are not expected. One primary document per ticker-year (`index.csv`); {ocr_n} index
rows were OCR'd (`ocr=1`, see `ocr.csv`). Row-level detail: `coverage.csv`.

## By group

{_md_table(agg("group"))}

## Current constituents vs distress cases

{_md_table(agg("kind"))}

## By fiscal year

{_md_table(agg("fiscal_year"))}

## Reasons for missing expected ticker-years

{_md_table(reasons)}

Reasons: `former_code_history_unavailable_before_<date>` - the ticker changed ASX code and the announcement history
under the former code is not served by ASX before that date; `announcement_history_starts_<date>` - ASX lists no
announcements for the code before that date (no code change identified); `no_announcements_<from>_to_<to>` - no
announcement at all in the lodgement window (history gap); `no_full_year_document_headline` - announcements exist
but none is classified as an annual report / Appendix 4E / full-year statements; `selected_not_downloaded` - the
document was selected but the PDF could not be downloaded.

## Tickers with most missing expected years

{_md_table(worst)}

{NOTES_MARKER}"""
    p.write_text(text + notes)


# --- download and pages --------------------------------------------------------------------------------------

def pdf_url_from_terms(html: str) -> str:
    m = re.search(r'name="pdfURL"\s+value="([^"]+)"', html)
    return m.group(1) if m else ""


def download_one(fetcher: Fetcher, row: dict, prefix: str = "") -> dict:
    """Resolve the real PDF URL and download it (skips files already present). Returns updated fields.
    Entity-API rows (former codes) carry a direct file URL; others resolve it from the displayAnnouncement page.
    ``prefix`` distinguishes document sets in the file name (``h1_`` for half-year reports)."""
    out_dir = DOCS_DIR / row["ticker"]
    path = out_dir / f"{prefix}{row['fiscal_year']}_{row['ids_id']}.pdf"
    direct = row["url"] if row["url"].startswith(MARKIT) else ""
    pdf_url = row.get("pdf_url") or direct or pdf_url_from_terms(
        fetcher.get_text(DISPLAY_URL.format(ids_id=row["ids_id"])))
    if not pdf_url:
        raise RuntimeError(f"no pdfURL for idsId {row['ids_id']}")
    if not path.exists():
        # a re-assigned fiscal year renames the file rather than downloading it again
        old = next(out_dir.glob(f"*_{row['ids_id']}.pdf"), None) if out_dir.exists() else None
        if old:
            old.rename(path)
        else:
            body = fetcher.get_bytes(pdf_url, timeout=600)
            if not body.startswith(b"%PDF"):
                raise RuntimeError(f"not a PDF: {pdf_url}")
            out_dir.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".part")
            tmp.write_bytes(body)
            tmp.replace(path)
    return {"pdf_url": pdf_url, "path": str(path.relative_to(DOCS_DIR.parents[2]))}


def pdf_page_count(path: Path) -> int:
    out = subprocess.run(["pdfinfo", str(path)], capture_output=True, text=True, errors="replace").stdout
    m = re.search(r"^Pages:\s+(\d+)", out, re.M)
    return int(m.group(1)) if m else 0


def extract_pages(pdf: Path, ids_id: str, ticker: str) -> list[str]:
    """``pdftotext -layout`` the whole PDF once, split on form feeds into 1-based page files (cached)."""
    out_dir = DOCS_DIR / ticker / "pages" / ids_id
    done = out_dir / "_done.json"
    n = pdf_page_count(pdf)
    if done.exists() and json.loads(done.read_text()).get("pages") == n:
        return [p.read_text(errors="replace") for p in sorted(out_dir.glob("[0-9]*.txt"))]
    res = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", str(pdf), "-"], capture_output=True)
    text = res.stdout.decode("utf-8", errors="replace")
    pages = text.split("\f")
    if pages and pages[-1].strip() == "":
        pages = pages[:-1]
    if n and len(pages) != n:  # pad/truncate to the PDF page count so numbering matches the PDF
        pages = (pages + [""] * n)[:n]
    out_dir.mkdir(parents=True, exist_ok=True)
    for i, t in enumerate(pages, 1):
        (out_dir / f"{i:04d}.txt").write_text(t)
    done.write_text(json.dumps({"pages": len(pages), "pdftotext_rc": res.returncode,
                                "chars": sum(len(t) for t in pages)}))
    return pages


PE_COLUMNS = ["ids_id", "ticker", "period_end", "mentions", "chars", "words_per_1k"]
_COMMON = re.compile(r"\b(the|and|of|to|in|for|year|ended)\b", re.I)


def text_stats(ids_id: str, ticker: str, lodged: str, pages: list[str]) -> dict:
    """Period end parsed from the text, plus text-quality measures (chars; common English words per 1,000
    characters: ~0 when pdftotext returns undecodable glyphs and the document would need OCR)."""
    pe, n = parse_period_end(pages, date.fromisoformat(lodged))
    text = "".join(pages)
    words = len(_COMMON.findall(text))
    return {"ids_id": ids_id, "ticker": ticker, "period_end": pe, "mentions": n, "chars": len(text),
            "words_per_1k": round(1000 * words / max(1, len(text)), 1)}


def record_period_end(ids_id: str, ticker: str, lodged: str, pages: list[str]) -> None:
    p = DOCS_DIR / "period_ends.csv"
    new = not p.exists()
    with p.open("a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=PE_COLUMNS)
        if new:
            w.writeheader()
        w.writerow(text_stats(ids_id, ticker, lodged, pages))


def process_row(fetcher: Fetcher, row: dict, period_ends: dict[str, dict]) -> dict:
    upd = download_one(fetcher, row)
    pdf = DOCS_DIR.parents[2] / upd["path"]
    pages = extract_pages(pdf, row["ids_id"], row["ticker"])
    upd["pages"] = str(len(pages))
    if row["ids_id"] not in period_ends:
        record_period_end(row["ids_id"], row["ticker"], row["date"], pages)
        period_ends[row["ids_id"]] = {"period_end": "?"}
    return upd


def download_all(fetcher: Fetcher, tickers: list[str] | None = None, rounds: int = 3) -> None:
    """Download + paginate every index row; re-select after period ends are parsed; repeat until stable."""
    for rnd in range(rounds):
        idx = select_all()
        period_ends = load_period_ends()
        todo = idx[(idx.path == "") | ~idx.ids_id.isin(period_ends)]
        if tickers:
            todo = todo[todo.ticker.isin(tickers)]
        log.info("round %d: %d documents to fetch/extract", rnd + 1, len(todo))
        if todo.empty:
            break
        for n, (i, row) in enumerate(todo.iterrows(), 1):
            try:
                upd = process_row(fetcher, row.to_dict(), period_ends)
            except Exception as e:  # keep going; failures stay pending for the next run
                log.warning("failed %s %s %s: %s", row.ticker, row.fiscal_year, row.ids_id, e)
                continue
            for k, v in upd.items():
                idx.at[i, k] = v
            if n % 25 == 0:
                write_index(idx)
                log.info("  %d/%d done (%s FY%s)", n, len(todo), row.ticker, row.fiscal_year)
        write_index(idx)
    select_all()


def extract_all(tickers: list[str] | None = None, workers: int = 6) -> None:
    """(Re)build page text for every downloaded PDF in the index and recompute ``period_ends.csv``."""
    idx = load_index()
    idx = idx[idx.path != ""]
    if tickers:
        idx = idx[idx.ticker.isin(tickers)]
    root = DOCS_DIR.parents[2]

    def one(r) -> dict:
        return text_stats(r.ids_id, r.ticker, r.date, extract_pages(root / r.path, r.ids_id, r.ticker))

    with ThreadPoolExecutor(workers) as ex:
        new = {s["ids_id"]: s for s in ex.map(one, idx.itertuples())}
    rows = [r for k, r in load_period_ends().items() if k not in new] + list(new.values())
    write_period_ends(rows)


def write_period_ends(rows: list[dict]) -> None:
    p = DOCS_DIR / "period_ends.csv"
    tmp = p.with_suffix(".tmp")
    with tmp.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=PE_COLUMNS, extrasaction="ignore", restval="")
        w.writeheader()
        w.writerows(rows)
    tmp.replace(p)


def ocr_all(tickers: list[str] | None = None, workers: int = 4) -> list[str]:
    """OCR downloaded documents whose text is unreadable (``text_unreadable_needs_ocr``), refresh their period end
    and text statistics, re-select, and return the OCR'd ids."""
    from . import ocr
    idx = load_index()
    pe = load_period_ends()
    done = ocr.load_log()
    root = DOCS_DIR.parents[2]
    todo = idx[(idx.path != "") & ~idx.ids_id.isin(done)].drop_duplicates("ids_id")
    todo = todo[[float(pe.get(i, {}).get("words_per_1k") or 99) < ocr.UNREADABLE_WORDS_PER_1K for i in todo.ids_id]]
    if tickers:
        todo = todo[todo.ticker.isin(tickers)]
    new = {}
    for r in todo.itertuples():
        pages_dir = DOCS_DIR / r.ticker / "pages" / r.ids_id
        summary = ocr.ocr_document(root / r.path, pages_dir, workers=workers)
        ocr.record(r.ids_id, r.ticker, summary)
        pages = [p.read_text(errors="replace") for p in sorted(pages_dir.glob("[0-9]*.txt"))]
        new[r.ids_id] = text_stats(r.ids_id, r.ticker, r.date, pages)
        log.info("OCR %s FY%s %s: %s; words/1k now %s", r.ticker, r.fiscal_year, r.ids_id, summary,
                 new[r.ids_id]["words_per_1k"])
    if new:
        write_period_ends([v for k, v in load_period_ends().items() if k not in new] + list(new.values()))
        select_all()
    return list(new)


# === half-year (interim) reports, SPEC_v2 §5 ===================================================================
#
# One document per ticker and fiscal year covering the first half of that fiscal year, selected from the same
# announcement files as the full-year documents:
# 1. Headlines naming a half-year / interim period: ``h1_report`` (Half Year Report, Interim Financial Report,
#    Half Yearly Report and Accounts, Appendix 4D and Half Year Report, ...) < ``appendix_4d`` (an Appendix 4D on
#    its own, kept only if it carries the half-year accounts) < ``h1_results`` (results / profit announcement
#    packs of banks and others, >= 20 pages, kept only if they carry the statements). Presentations, media
#    releases, quarterly reports, templates, data packs and notices are excluded.
# 2. After download, the half-year end is parsed from the text ('half-year ended 31 December 2015') and the
#    primary statements are located (``arf.extract.locate``, H1 mode); a candidate whose readable text has fewer
#    than two primary statements is dropped and the next candidate is selected in the following round.
# 3. ``fiscal_year`` = the fiscal year the half belongs to: the fiscal year of the full-year balance date 5-7
#    months after the half-year end (from ``index.csv`` period ends, else the ticker's year-end month), labelled
#    like the extracted FY facts (calendar year of the year end; 52/53-week years ending in the first week of
#    January count to the prior year). Half-year ends that do not sit ~6 months before a year end are flagged.

H1_INDEX = DOCS_DIR / "index_h1.csv"
H1_STATS = DOCS_DIR / "period_ends_h1.csv"
H1_INDEX_COLUMNS = INDEX_COLUMNS + ["period"]
H1_PE_COLUMNS = PE_COLUMNS + ["statements"]
H1_DUE_DAYS = 100  # Appendix 4D / half-year report due within 2 months (75 days for some entities) of the half end
H1_MIN_STATEMENTS = 2

_H1_HINT = re.compile(r"half[- ]?year|\bhalf\b|interim|six months|\b6 months|\b4\s?D\b|\b1H(?:\s?FY)?\d*\b|\bH1\b|"
                      r"\bHY\s?\d*\b|first half|december half|june half", re.I)
_H1_NOT = re.compile(
    r"quarter|\b4C\b|\b5B\b|\bQ[1-4]\b|10-Q|template|excel|data ?pack|discussion pack|analysis pack|investor|"
    r"newsletter|annual|full[- ]year|\b4E\b|presentation|slides|webcast|teleconference|briefing|speech|address|"
    r"media|news release|letter|availab|notification|mailing|d[ei]spatch|reminder|timetable|\bdate\b|calendar|"
    r"request|extension|waiver|delay|deferral|relief|summary|highlights|guidance|forecast|expect|response|"
    r"inquiry|injunction|segment|instalment|warrant|cleansing|directors?'? ?s?'? interest|substantial|buy-?back|"
    r"chairman|"
    r"\bceo\b|\bcfo\b|conference|transcript|webinar|audio|video|reinvestment|\bdrp\b|component|attribution|"
    r"estimate|appendix 3|responsibility statement|specified items|comparative|supplement|sustainab|tax\b|"
    r"production|drilling|exploration|operational|operating (?:review|update)|review of operations|report card",
    re.I)
_H1_REPORT = re.compile(r"\breport\b|(?:financial|interim|half[- ]year(?:ly)?) reports\b|accounts|statements|"
                        r"\bfinancials\b", re.I)
_H1_4D = re.compile(r"appendix\s*4\s*d|app\.?\s*4\s*d|\b4D\b", re.I)
_H1_RESULTS = re.compile(r"results?\b|profit announcement|earnings|announcement", re.I)
_H1_DIVIDEND = re.compile(r"dividend|distribution", re.I)
H1_RANK = {"h1_report": 0, "appendix_4d": 1, "h1_results": 2}
H1_DOC_TYPE = {"h1_report": "half_year_report", "appendix_4d": "appendix_4d", "h1_results": "half_year_results"}


def classify_h1(headline: str) -> str | None:
    """Candidate kind for a half-year document headline (an ``H1_RANK`` key), or None."""
    h = headline.strip().replace("_", " ")
    if not _H1_HINT.search(h) or _H1_NOT.search(h):
        return None
    report = _H1_REPORT.search(h)
    if _H1_4D.search(h) and not report:
        return "appendix_4d"
    if report:
        return "h1_report"
    if _H1_RESULTS.search(h) and not _H1_DIVIDEND.search(h):
        return "h1_results"
    return None


_H1_COMPANION = re.compile(r"financial report|financial statements|statutory accounts|\baccounts\b", re.I)


def candidates_h1(ticker: str, codes: list[str]) -> list[dict]:
    """Half-year candidates (``classify_h1``), plus companion statements: a headline naming a financial report /
    statements without a period hint ('Directors' Report & Financial Report', 'Consolidated Financial Report')
    lodged on the same day as another half-year candidate is an ``h1_report`` candidate (full-year documents among
    them are rejected once their period end is read)."""
    out = []
    for c in candidates_for(ticker, codes, lambda h: "?"):
        h = c["headline"].replace("_", " ")
        c["kind"] = classify_h1(h)
        out.append(c)
    h1_days = {(c["code"], c["date"]) for c in out if c["kind"]}
    for c in out:
        h = c["headline"]
        if c["kind"] is None and (c["code"], c["date"]) in h1_days and _H1_COMPANION.search(h) \
                and not _H1_NOT.search(h) and not _AR.search(h) and not _4E.search(h) and not _FY_HINT.search(h) \
                and not re.search(r"\by/?e\b|single entity|parent entity", h, re.I):
            c["kind"] = "h1_report"
            c["companion"] = True
    return [c for c in out if c["kind"]]


_H1_PERIOD = re.compile(r"(?:half[- ]?year|\bhalf|six months|\b6 months|period|interim period)\s+"
                        r"(?:ended|ending|to)\s*:?\s*(?:on\s+)?" + _DATE, re.I)
_H1_PERIOD_US = re.compile(r"(?:six months|period|half[- ]?year|quarter)\s+ended\s+(january|february|march|april|may|"
                           r"june|july|august|september|october|november|december)\s+(\d{1,2}),?\s+(\d{4})", re.I)


def parse_h1_end(pages: list[str], lodged: date | None = None) -> tuple[str, int]:
    """Half-year end from 'half-year / six months / period ended <date>' phrases -> (ISO date, mentions).
    Same choice rule as ``parse_period_end`` (latest date mentioned at least half as often as the most frequent
    one, dates on or after lodgement ignored)."""
    c: Counter[str] = Counter()
    for text in pages:
        t = re.sub(r"\s+", " ", text)
        for d, mon, y in _H1_PERIOD.findall(t):
            c[_iso(int(y), MONTHS[mon.lower()], int(d))] += 1
        for mon, d, y in _H1_PERIOD_US.findall(t):
            c[_iso(int(y), MONTHS[mon.lower()], int(d))] += 1
    c = Counter({k: v for k, v in c.items() if k and (lodged is None or k < lodged.isoformat())})
    if not c:
        return "", 0
    top = max(c.values())
    pe = max(k for k, v in c.items() if v >= 0.5 * top)
    return pe, c[pe]


def _fiscal_year_of(d: date) -> int:
    """Fiscal year of a year-end balance date, as in the extracted facts (``arf.extract.run.fiscal_year_of``)."""
    return d.year - 1 if (d.month == 1 and d.day <= 7) else d.year


def h1_fiscal_year(h1_end: date, fy_ends: list[date], fye_month: int) -> tuple[int, list[str]]:
    """Fiscal year a half-year ending ``h1_end`` belongs to, and flags.

    The year end is the indexed full-year balance date 150-215 days after the half end (52/53-week years
    included); else the ticker's year-end month 5-7 months later (``fy_end_not_indexed``). A half end that sits on
    an indexed year end (``h1_end_is_fy_end``: a full-year document) or not ~6 months before the year-end month
    (``h1_end_mismatch_fye(MM)``, e.g. after a change of balance date) is flagged."""
    near = [fe for fe in fy_ends if 150 <= (fe - h1_end).days <= 215]
    if near:
        fe = min(near, key=lambda x: abs((x - h1_end).days - 182))
        return _fiscal_year_of(fe), []
    flags = []
    if any(abs((fe - h1_end).days) <= 10 for fe in fy_ends):
        flags.append("h1_end_is_fy_end")
    for k in (6, 5, 7):  # 5/7: 52/53-week halves ending early in the month after / late in the month before
        y, m = divmod(h1_end.year * 12 + h1_end.month - 1 + k, 12)
        if m + 1 == fye_month:
            return _fiscal_year_of(_fy_end(y, m + 1)), flags + ["fy_end_not_indexed"]
    y, m = divmod(h1_end.year * 12 + h1_end.month - 1 + 6, 12)
    return _fiscal_year_of(_fy_end(y, m + 1)), flags + [f"h1_end_mismatch_fye({fye_month:02d})"]


def text_stats_h1(ids_id: str, ticker: str, lodged: str, pages: list[str]) -> dict:
    """``text_stats`` for a half-year document: half-year end, text quality, and the number of primary statements
    (income, balance sheet, cash flow) located in its text."""
    pe, n = parse_h1_end(pages, date.fromisoformat(lodged))
    text = "".join(pages)
    table = locate.rank(pages, h1=True)  # a statement is located when its best page scores >= 4 (select_pages)
    return {"ids_id": ids_id, "ticker": ticker, "period_end": pe, "mentions": n, "chars": len(text),
            "words_per_1k": round(1000 * len(_COMMON.findall(text)) / max(1, len(text)), 1),
            "statements": sum(1 for k in locate.PRIMARY if table[k] and table[k][0][0] >= 4)}


def load_h1_stats() -> dict[str, dict]:
    if not H1_STATS.exists():
        return {}
    with H1_STATS.open() as f:
        return {r["ids_id"]: r for r in csv.DictReader(f)}


def write_h1_stats(rows: list[dict]) -> None:
    tmp = H1_STATS.with_suffix(".tmp")
    with tmp.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=H1_PE_COLUMNS, extrasaction="ignore", restval="")
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: (r["ticker"], r["ids_id"])))
    tmp.replace(H1_STATS)


def h1_needs_ocr(st: dict, pages: int | None) -> bool:
    """Text statistics of a downloaded half-year document say it needs OCR: undecodable glyphs, or no statements
    found in a document with little text per page (scanned pages with a text layer on a few pages only)."""
    if st.get("words_per_1k") in (None, ""):
        return False
    if float(st["words_per_1k"]) < ocr.UNREADABLE_WORDS_PER_1K:
        return True
    return int(st.get("statements") or 0) < H1_MIN_STATEMENTS and bool(pages) and \
        st.get("chars") not in (None, "") and int(st["chars"]) / pages < 1000


def select_ticker_h1(ticker: str, cands: list[dict], stats: dict[str, dict], fy_ends: list[date],
                     fye_month: int, ocr_done: frozenset[str] = frozenset()) -> tuple[list[dict], dict[int, list[str]]]:
    """Index rows (one half-year document per fiscal year) for one ticker, and the candidates rejected per fiscal
    year (``ids_id:reason``: ``without_statements``, ``h1_end_is_fy_end`` or ``companion_without_half_year_end``)."""
    h1m = (fye_month + 5) % 12 + 1
    by_fy: dict[int, list[dict]] = defaultdict(list)
    for c in cands:
        st = stats.get(c["ids_id"], {})
        pe = st.get("period_end", "")
        c["period_end"], c["flags"], c["bad"] = pe, ["companion_headline"] if c.get("companion") else [], ""
        if c["ids_id"] not in ocr_done and h1_needs_ocr(st, _pages(c)):
            c["flags"].append("text_unreadable_needs_ocr")
        elif st.get("statements") not in (None, "") and int(st["statements"]) < H1_MIN_STATEMENTS:
            c["bad"] = "without_statements"
        if st and not pe and c.get("companion"):
            c["bad"] = "companion_without_half_year_end"  # e.g. full-year statements lodged with an H1 notice
        if pe:
            end = date.fromisoformat(pe)
            c["fy"], fl = h1_fiscal_year(end, fy_ends, fye_month)
            if "h1_end_is_fy_end" in fl:
                c["bad"] = "h1_end_is_fy_end"
            c["flags"] += fl
            lag = (c["d"] - end).days
            if not 0 <= lag <= 150:
                c["flags"].append(f"lodged_{lag}d_after_period_end")
        else:
            end = _fy_end(c["d"].year if c["d"].month > h1m else c["d"].year - 1, h1m)
            c["fy"] = h1_fiscal_year(end, fy_ends, fye_month)[0]
            c["flags"].append("fy_provisional")
        by_fy[c["fy"]].append(c)

    rows, rejected = [], {}
    for fy in sorted(by_fy):
        if fy < FIRST_FY:
            continue
        group = by_fy[fy]
        nxt = min((c["d"] for c in by_fy.get(fy + 1, [])), default=None)
        group = [c for c in group if nxt is None or c["d"] < nxt] or group
        bad = [c for c in group if c["bad"]]
        if bad:
            rejected[fy] = [f"{c['ids_id']}:{c['bad']}" for c in bad]
        good = [c for c in group if not c["bad"]]
        maxp = max((_pages(c) or 0 for c in good if c["kind"] != "h1_results"), default=0)
        eligible = [c for c in good if _pages(c) is None or (
            _pages(c) >= 15 if c["kind"] == "h1_results" else _pages(c) >= max(8, 0.3 * maxp))]
        if not eligible:
            continue
        best_rank = min(H1_RANK[c["kind"]] for c in eligible)
        best = sorted((c for c in eligible if H1_RANK[c["kind"]] == best_rank),
                      key=lambda c: (c["d"], _pages(c) or 0), reverse=True)
        max_pages = max(_pages(c) or 0 for c in best)
        c = next(c for c in best if _pages(c) is None or _pages(c) >= 0.5 * max_pages)
        flags = list(c["flags"])
        earlier = [o for o in best if o is not c and o["d"] <= c["d"]]
        later = [o for o in best if o["d"] > c["d"]]
        if earlier:
            flags.append("also_lodged=" + "|".join(o["ids_id"] for o in earlier[:5]))
        if later:
            flags.append("later_short_doc=" + "|".join(o["ids_id"] for o in later[:5]))
        if bad:
            flags.append("rejected=" + "|".join(rejected[fy][:5]))
        if _CORRECTION.search(c["headline"]):
            flags.append("correction_headline")
        rows.append({"ticker": ticker, "code": c["code"], "fiscal_year": fy, "period_end": c["period_end"],
                     "doc_type": H1_DOC_TYPE[c["kind"]], "date": c["date"], "ids_id": c["ids_id"], "url": c["url"],
                     "pdf_url": "", "path": "", "pages": c["pages"], "flags": ";".join(flags), "ocr": "0",
                     "period": "H1"})
    return rows, rejected


def _fy_info(fy_idx_t: pd.DataFrame) -> tuple[list[date], int]:
    """Indexed full-year balance dates of a ticker and its usual year-end month (June when unknown)."""
    ends = sorted(date.fromisoformat(pe) for pe in fy_idx_t.period_end if pe)
    months = Counter(d.month for d in ends)
    return ends, (months.most_common(1)[0][0] if months else 6)


def load_index_h1() -> pd.DataFrame:
    return pd.read_csv(H1_INDEX, dtype=str).fillna("") if H1_INDEX.exists() else pd.DataFrame(
        columns=H1_INDEX_COLUMNS)


def write_index_h1(idx: pd.DataFrame) -> None:
    idx = idx.sort_values(["ticker", "fiscal_year", "date", "ids_id"], key=lambda s: s.astype(str))
    tmp = H1_INDEX.with_suffix(".tmp")
    idx[H1_INDEX_COLUMNS].to_csv(tmp, index=False)
    tmp.replace(H1_INDEX)


def select_all_h1() -> pd.DataFrame:
    """Write ``index_h1.csv`` (all universe tickers, keeping download results already recorded) and the H1
    coverage files."""
    uni = pd.read_csv(UNIVERSE_DIR / "universe.csv", dtype=str).fillna("")
    issuers_p = UNIVERSE_DIR / "issuers.csv"
    issuers = pd.read_csv(issuers_p, dtype=str).fillna("") if issuers_p.exists() else pd.DataFrame(
        columns=["ticker", "code", "issuer_id", "file"])
    stats, prev, fy_idx = load_h1_stats(), load_index_h1(), load_index()
    ocr_done = frozenset(load_log())
    rows, rejected = [], {}
    for u in uni.itertuples():
        ends, fye = _fy_info(fy_idx[fy_idx.ticker == u.ticker])
        r, rej = select_ticker_h1(u.ticker, candidates_h1(u.ticker, ticker_codes(u, issuers)),
                                  stats, ends, fye, ocr_done)
        rows += r
        rejected |= {(u.ticker, fy): v for fy, v in rej.items()}
    idx = pd.DataFrame(rows, columns=H1_INDEX_COLUMNS)
    if not prev.empty:
        keep = prev[prev.path != ""].drop_duplicates("ids_id").set_index("ids_id")[["pdf_url", "path", "pages"]]
        known = idx.ids_id.isin(keep.index)
        for col in ("pdf_url", "path", "pages"):
            idx.loc[known, col] = idx.loc[known, "ids_id"].map(keep[col])
    idx["ocr"] = idx.ids_id.isin(load_log()).map({True: "1", False: "0"})
    write_index_h1(idx)
    write_coverage_h1(idx, uni, rejected)
    return idx


def _h1_end_of(fy_end: date) -> date:
    y, m = divmod(fy_end.year * 12 + fy_end.month - 1 - 6, 12)
    return _fy_end(y, m + 1)


def coverage_rows_h1(cov_t: pd.DataFrame, idx_t: pd.DataFrame, fy_ends: dict[int, str], ann_dates: list[str],
                     rejected: dict[int, list[str]], former_codes: str = "") -> list[dict]:
    """H1 coverage of one ticker: the halves of the fiscal years expected in ``coverage.csv`` are expected; found
    documents of other fiscal years are listed with ``expected=0``. ``fy_ends``: indexed full-year balance dates."""
    ann_dates = sorted(ann_dates)
    first_ann = ann_dates[0] if ann_dates else ""
    have = {int(r.fiscal_year): r for r in idx_t.itertuples()}
    out = []
    for r in cov_t.itertuples():
        fy = int(r.fiscal_year)
        h1_end = _h1_end_of(date.fromisoformat(fy_ends.get(fy) or r.period_end))
        row = {"ticker": r.ticker, "group": r.group, "fiscal_year": fy, "period_end": h1_end.isoformat()}
        expected = str(r.expected) == "1"
        if fy in have:
            d = have.pop(fy)
            ok = bool(d.path)
            row |= {"period_end": d.period_end or row["period_end"], "expected": int(expected),
                    "status": "found" if ok else "missing",
                    "detail": f"{d.doc_type}:{d.ids_id}" + ("" if ok else ":selected_not_downloaded")}
        elif not expected:
            row |= {"expected": 0, "status": "not_expected", "detail": f"fy_not_expected:{r.detail}"}
        else:
            lo, hi = h1_end.isoformat(), date.fromordinal(h1_end.toordinal() + H1_DUE_DAYS).isoformat()
            if fy in rejected:
                detail = "candidates_rejected:" + "|".join(rejected[fy])
            elif not ann_dates:
                detail = "no_announcements_available"
            elif first_ann > hi:
                detail = ("former_code_history_unavailable_before_" if former_codes
                          else "announcement_history_starts_") + first_ann
            elif any(lo < d <= hi for d in ann_dates):
                detail = "no_half_year_document_headline"
            else:
                detail = f"no_announcements_{lo}_to_{hi}"
            row |= {"expected": 1, "status": "missing", "detail": detail}
        out.append(row)
    group = cov_t.group.iloc[0] if len(cov_t) else ""
    for fy, d in sorted(have.items()):
        out.append({"ticker": d.ticker, "group": group, "fiscal_year": fy, "period_end": d.period_end,
                    "expected": 0, "status": "found" if d.path else "missing",
                    "detail": f"{d.doc_type}:{d.ids_id}:fy_not_in_coverage"})
    return out


def write_coverage_h1(idx: pd.DataFrame, uni: pd.DataFrame, rejected: dict[tuple[str, int], list[str]]) -> pd.DataFrame:
    """``coverage_h1.csv`` (columns as ``coverage.csv``; ``period_end`` = half-year end) and its summary."""
    issuers_p = UNIVERSE_DIR / "issuers.csv"
    issuers = pd.read_csv(issuers_p, dtype=str).fillna("") if issuers_p.exists() else pd.DataFrame(
        columns=["ticker", "code", "issuer_id", "file"])
    cov = pd.read_csv(DOCS_DIR / "coverage.csv", dtype=str).fillna("")
    fy_idx = load_index().drop_duplicates(["ticker", "fiscal_year"])
    out = []
    for u in uni.itertuples():
        f = fy_idx[fy_idx.ticker == u.ticker]
        ends = {int(y): pe for y, pe in zip(f.fiscal_year, f.period_end) if pe}
        out += coverage_rows_h1(cov[cov.ticker == u.ticker], idx[idx.ticker == u.ticker], ends,
                                ticker_ann_dates(u, issuers),
                                {fy: v for (t, fy), v in rejected.items() if t == u.ticker}, u.former_codes)
    res = pd.DataFrame(out, columns=COVERAGE_COLUMNS)
    res.to_csv(DOCS_DIR / "coverage_h1.csv", index=False)
    write_coverage_summary_h1(res, uni, idx)
    return res


def write_coverage_summary_h1(cov: pd.DataFrame, uni: pd.DataFrame, idx: pd.DataFrame) -> None:
    """``coverage_h1_summary.md``: expected vs found half-years by group, kind and fiscal year; missing reasons;
    selected document types and selection flags. Text below ``NOTES_MARKER`` is kept."""
    p = DOCS_DIR / "coverage_h1_summary.md"
    notes = p.read_text().split(NOTES_MARKER, 1)[1] if p.exists() and NOTES_MARKER in p.read_text() else "\n"
    distress = set(uni.ticker[uni.source.str.startswith("distress case")])
    exp = cov[cov.expected == 1].assign(found=lambda d: d.status == "found",
                                        kind=lambda d: d.ticker.isin(distress).map({True: "distress", False: "current"}))

    def agg(by: str) -> pd.DataFrame:
        g = exp.groupby(by).agg(tickers=("ticker", "nunique"), expected=("found", "size"), found=("found", "sum"))
        g.loc["total"] = [exp.ticker.nunique(), len(exp), int(exp.found.sum())]
        g["found_pct"] = (100 * g.found / g.expected).round(1)
        return g.reset_index()

    reason = exp[~exp.found].detail.str.replace(r"_(\d{4}-\d{2}-\d{2}).*$", "", regex=True)
    reason = reason.str.replace(r"^candidates_rejected:.*$", "candidates_rejected", regex=True)
    reason = reason.str.replace(r"^\w+:\d+:", "", regex=True)
    reasons = reason.value_counts().rename_axis("reason").reset_index(name="half_years")
    worst = (exp.groupby("ticker").agg(expected=("found", "size"), found=("found", "sum"))
             .assign(missing=lambda d: d.expected - d.found).sort_values("missing", ascending=False))
    worst = worst[worst.missing > 0].head(25).reset_index()
    dtypes = idx.doc_type.value_counts().rename_axis("doc_type").reset_index(name="documents")
    fl = Counter(re.sub(r"[=(].*$|_\d+d_", "_", f).strip("_") for fs in idx["flags"] for f in fs.split(";") if f)
    flags = pd.DataFrame(sorted(fl.items(), key=lambda t: -t[1]), columns=["flag", "documents"])
    extra = int(((cov.expected == 0) & (cov.status == "found")).sum())
    text = f"""# ASX half-year (H1) document coverage (generated {TODAY} by `arf.asx.docs.write_coverage_h1`)

Expected half-years: the first half of every fiscal year expected in `coverage.csv` (FY2008 onwards, see
`coverage_summary.md`). One interim report per ticker and fiscal year (`index_h1.csv`, `period=H1`): the half-year
financial report (Half Year Report / Interim Financial Report / Half Yearly Report and Accounts / Appendix 4D with
the half-year report), else an Appendix 4D or a results announcement only when its text contains at least
{H1_MIN_STATEMENTS} primary statements. `fiscal_year` is the fiscal year the half belongs to (half-year end parsed from
the document, matched to the full-year balance date 5-7 months later). {len(idx)} documents indexed
({(idx.path != '').sum()} downloaded, {(idx.ocr == '1').sum()} OCR'd); {extra} found half-years belong to fiscal years
not (yet) expected in `coverage.csv`. Row-level detail: `coverage_h1.csv`.

## By group

{_md_table(agg("group"))}

## Current constituents vs distress cases

{_md_table(agg("kind"))}

## By fiscal year

{_md_table(agg("fiscal_year"))}

## Reasons for missing expected half-years

{_md_table(reasons)}

Reasons: `no_half_year_document_headline` - announcements exist in the {H1_DUE_DAYS} days after the half-year end but
none is classified as a half-year report / Appendix 4D / results document (e.g. US filers lodging only 10-Q
quarterly reports, or results packs shorter than 15 pages); `candidates_rejected` - candidates were downloaded but
had fewer than {H1_MIN_STATEMENTS} primary statements in their text (results releases, 4D cover sheets), were
full-year documents, or were same-day companion statements without a half-year end in their text; `former_code_history_unavailable_before_<date>` / `announcement_history_starts_<date>` /
`no_announcements_<from>_to_<to>` - announcement history gaps (as in `coverage_summary.md`);
`selected_not_downloaded` - the PDF could not be downloaded.

## Tickers with most missing expected half-years

{_md_table(worst)}

## Selected document types

{_md_table(dtypes)}

## Selection flags

{_md_table(flags)}

Flags: `fy_end_not_indexed` - fiscal year from the ticker's year-end month (no indexed annual report for that year);
`h1_end_mismatch_fye(MM)` - the half-year end is not ~6 months before the usual year-end month (change of balance
date, transitional period): check before use; `lodged_<n>d_after_period_end` - lodged outside 0-150 days after the
half-year end; `fy_provisional` - no half-year end parsed from the text (fiscal year from the lodgement date);
`rejected` - other candidates of that half-year dropped (see reasons above).

{NOTES_MARKER}"""
    p.write_text(text + notes)


def process_row_h1(fetcher: Fetcher, row: dict, stats: dict[str, dict]) -> dict:
    upd = download_one(fetcher, row, prefix="h1_")
    pages = extract_pages(DOCS_DIR.parents[2] / upd["path"], row["ids_id"], row["ticker"])
    upd["pages"] = str(len(pages))
    if row["ids_id"] not in stats:
        stats[row["ids_id"]] = text_stats_h1(row["ids_id"], row["ticker"], row["date"], pages)
        write_h1_stats(list(stats.values()))
    return upd


def download_all_h1(fetcher: Fetcher, tickers: list[str] | None = None, rounds: int = 4) -> None:
    """Download + paginate every ``index_h1.csv`` row; re-select after half-year ends and statements are read
    (candidates without statements give way to the next one); repeat until stable."""
    for rnd in range(rounds):
        idx = select_all_h1()
        stats = load_h1_stats()
        todo = idx[(idx.path == "") | ~idx.ids_id.isin(stats)]
        if tickers:
            todo = todo[todo.ticker.isin(tickers)]
        log.info("H1 round %d: %d documents to fetch/extract", rnd + 1, len(todo))
        if todo.empty:
            break
        for n, (i, row) in enumerate(todo.iterrows(), 1):
            try:
                upd = process_row_h1(fetcher, row.to_dict(), stats)
            except Exception as e:  # keep going; failures stay pending for the next run
                log.warning("failed %s H1 FY%s %s: %s", row.ticker, row.fiscal_year, row.ids_id, e)
                continue
            for k, v in upd.items():
                idx.at[i, k] = v
            if n % 25 == 0:
                write_index_h1(idx)
                log.info("  %d/%d done (%s H1 FY%s)", n, len(todo), row.ticker, row.fiscal_year)
        write_index_h1(idx)
    select_all_h1()


def extract_all_h1(tickers: list[str] | None = None, workers: int = 6) -> None:
    """(Re)build page text and ``period_ends_h1.csv`` for every downloaded half-year document, then re-select."""
    idx = load_index_h1()
    idx = idx[idx.path != ""]
    if tickers:
        idx = idx[idx.ticker.isin(tickers)]
    root = DOCS_DIR.parents[2]

    def one(r) -> dict:
        return text_stats_h1(r.ids_id, r.ticker, r.date, extract_pages(root / r.path, r.ids_id, r.ticker))

    with ThreadPoolExecutor(workers) as ex:
        new = {s["ids_id"]: s for s in ex.map(one, idx.itertuples())}
    write_h1_stats([r for k, r in load_h1_stats().items() if k not in new] + list(new.values()))
    select_all_h1()


def ocr_all_h1(tickers: list[str] | None = None, workers: int = 4) -> list[str]:
    """OCR the unreadable pages of downloaded half-year documents flagged ``text_unreadable_needs_ocr`` (see
    ``h1_needs_ocr``), refresh their statistics, re-select (repeated while OCR'd documents give way to other
    candidates that need OCR)."""
    idx, stats, done = load_index_h1(), load_h1_stats(), ocr.load_log()
    root = DOCS_DIR.parents[2]
    todo = idx[(idx.path != "") & ~idx.ids_id.isin(done) & idx["flags"].str.contains("text_unreadable_needs_ocr")]
    todo = todo.drop_duplicates("ids_id")
    if tickers:
        todo = todo[todo.ticker.isin(tickers)]
    new = {}
    for r in todo.itertuples():
        pages_dir = DOCS_DIR / r.ticker / "pages" / r.ids_id
        summary = ocr.ocr_document(root / r.path, pages_dir, workers=workers)
        ocr.record(r.ids_id, r.ticker, summary)
        pages = [p.read_text(errors="replace") for p in sorted(pages_dir.glob("[0-9]*.txt"))]
        new[r.ids_id] = text_stats_h1(r.ids_id, r.ticker, r.date, pages)
        log.info("OCR %s H1 FY%s %s: %s; words/1k now %s", r.ticker, r.fiscal_year, r.ids_id, summary,
                 new[r.ids_id]["words_per_1k"])
    if new:
        write_h1_stats([v for k, v in stats.items() if k not in new] + list(new.values()))
        select_all_h1()
    return list(new)
