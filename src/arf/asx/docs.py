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
from .announcements import MARKIT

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


def candidates_for(ticker: str, codes: list[str]) -> list[dict]:
    """Classified full-year candidates. Rows without a page count (entity-API rows of former codes) take it from
    the document's page text once downloaded, so short notices drop out at the next selection round."""
    out = []
    for code in codes:
        with (ANN_DIR / f"{code}.csv").open() as f:
            for r in csv.DictReader(f):
                kind = classify(r["headline"])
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


def download_one(fetcher: Fetcher, row: dict) -> dict:
    """Resolve the real PDF URL and download it (skips files already present). Returns updated fields.
    Entity-API rows (former codes) carry a direct file URL; others resolve it from the displayAnnouncement page."""
    out_dir = DOCS_DIR / row["ticker"]
    path = out_dir / f"{row['fiscal_year']}_{row['ids_id']}.pdf"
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
