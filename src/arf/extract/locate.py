"""Locate primary-statement and key-note pages in an annual report (no model calls).

Input: per-page text from `pdftotext -layout` (`data/asx/docs/{TICKER}/pages/{ids_id}/{page:04d}.txt`, page = 1-based
PDF page index). Each page is scored per statement/note kind from (a) a title in the first lines of the page and
(b) characteristic line labels followed by figures. Pages that look like summaries, segment notes, parent-entity
or multi-year tables are penalised. Selection keeps the best page per primary statement (plus an adjacent
continuation page when it scores close) and the best page per key note.
"""
from __future__ import annotations

import re
from pathlib import Path

_WATERMARK = re.compile(r"^\s*For personal use only\s*$", re.I)
_NUM = re.compile(r"\(?-?\d[\d,]*(?:\.\d+)?\)?")

# Title patterns (searched in the first ~15 non-empty lines).
TITLES: dict[str, re.Pattern] = {
    "income": re.compile(r"income statements?\b|statements? of (?:consolidated )?(?:profit or loss|comprehensive income"
                         r"|financial performance|operations|earnings|income|comprehensive (?:loss|income)|loss)"
                         r"|profit and loss statement|statements? of profit", re.I),
    "balance": re.compile(r"balance sheets?\b|statements? of financial position", re.I),
    "cashflow": re.compile(r"cash ?flow statements?|statements? of cash ?flows?", re.I),
}
SECTIONS: dict[str, tuple[str, ...]] = {
    "income": ("continuing operations", "earnings per share", "attributable to"),
    "balance": ("current assets", "non-current assets", "current liabilities", "non-current liabilities",
                "total equity", "liabilities"),
    "cashflow": ("cash flows from operating activities", "cash flows from investing activities",
                 "cash flows from financing activities", "operating activities", "investing activities",
                 "financing activities"),
}
_TITLE_PREFIX = re.compile(r"^(?:[\d.]+\s+|note\s+\d+\s+)?(?:the\s+)?(?:consolidated\s+|group\s+)?", re.I)
# half-year reports: 'Condensed consolidated statement of ...', 'Consolidated interim income statement'
_TITLE_PREFIX_H1 = re.compile(r"^(?:[\d.]+\s+|note\s+\d+\s+)?(?:the\s+)?(?:(?:condensed|interim|half[- ]year(?:ly)?|"
                              r"consolidated|group)\s+)*", re.I)


def _title_hit(text: str, kind: str, n: int = 15, h1: bool = False) -> bool:
    """A statement title at the start of one of the first n lines, or of two adjacent lines joined."""
    lines = [ln.strip() for ln in text.splitlines() if ln.strip() and not _WATERMARK.match(ln)][:n]
    cands = lines + [a + " " + b for a, b in zip(lines, lines[1:])]
    prefix = _TITLE_PREFIX_H1 if h1 else _TITLE_PREFIX
    for c in cands:
        rest = c[prefix.match(c).end():]
        m = TITLES[kind].match(rest)
        if m:
            return True
    return False


# Line labels (start of a line, followed by figures) characteristic of each kind.
LABELS: dict[str, tuple[str, ...]] = {
    "income": ("revenue", "total revenue", "other income", "profit before income tax", "profit before tax",
               "income tax expense", "income tax (expense)", "profit for the year", "profit for the period",
               "net profit", "profit attributable", "finance costs", "depreciation", "employee benefits",
               "earnings per share", "basic earnings", "net interest income", "interest income", "interest expense",
               "operating income", "loss before", "loss for the", "share of", "gross written premium",
               "net earned premium", "gross earned premium", "net claims", "net investment income", "insurance profit",
               "total operating income", "operating expenses", "loan impairment", "net operating income",
               "net loss", "net income", "income before income taxes", "loss before income taxes",
               "provision for income taxes", "benefit from income taxes", "cost of revenue", "total revenue",
               "operating loss", "income from operations", "loss from operations"),
    "balance": ("cash and cash equivalents", "total current assets", "total assets", "total current liabilities",
                "total liabilities", "net assets", "total equity", "retained earnings", "retained profits",
                "accumulated losses", "trade and other receivables", "trade and other payables", "inventories",
                "property, plant and equipment", "goodwill", "intangible", "deferred tax", "provisions",
                "contributed equity", "issued capital", "deposits and other", "loans and advances",
                "investment properties", "borrowings", "interest bearing", "interest-bearing"),
    "cashflow": ("receipts from customers", "payments to suppliers", "interest paid", "income tax paid",
                 "income taxes paid", "net cash", "cash flows from operating", "cash flows from investing",
                 "cash flows from financing", "proceeds from borrowings", "repayment of borrowings",
                 "dividends paid", "payments for property", "purchase of property", "cash and cash equivalents at",
                 "proceeds from issue", "repayment of lease", "payments for", "proceeds from"),
    # Notes
    "borrowings": ("bank loans", "bank debt", "unsecured", "secured", "bonds", "notes", "medium term notes",
                   "commercial paper", "syndicated", "total borrowings", "interest-bearing", "interest bearing",
                   "loans and borrowings", "finance lease", "lease liabilities", "current", "non-current",
                   "total interest"),
    "leases": ("lease liabilities", "right-of-use", "right of use", "interest on lease", "lease liability",
               "depreciation of right", "additions", "lease payments"),
    "expenses": ("employee benefits expense", "employee benefit", "salaries", "wages", "depreciation",
                 "amortisation", "finance costs", "interest expense", "interest on lease", "impairment",
                 "raw materials", "superannuation", "defined contribution", "operating lease", "borrowing costs",
                 "total depreciation"),
    "shares": ("ordinary shares", "fully paid", "number of shares", "shares on issue", "issued capital",
               "contributed equity", "share capital", "movements in", "balance at", "on issue at", "'000",
               "units on issue", "number of units", "issued units", "no. of shares", "shares issued",
               "securities on issue", "stapled securities", "number of securities"),
}
NOTE_TITLES: dict[str, re.Pattern] = {
    "borrowings": re.compile(r"borrowings|interest[- ]bearing|debt|loans and|financing arrangements", re.I),
    "leases": re.compile(r"\bleases?\b", re.I),
    "expenses": re.compile(r"expenses|profit before|revenue and expenses|other items|finance costs|"
                           r"profit (?:for the year )?includes", re.I),
    "shares": re.compile(r"contributed equity|issued capital|share capital|issued units|equity and reserves|"
                         r"capital and reserves|contributed capital", re.I),
}
_PENALTY = re.compile(r"five[- ]year|ten[- ]year|5[- ]year|10[- ]year|financial history|historical summary|"
                      r"half[- ]year|interim|parent entity|segment|summar|directors.? report|key figures|"
                      r"highlights|operating and financial review|\bcontents\b|cross guarantee|closed group|"
                      r"held for sale|discontinued operations? (?:balance|assets)|pro[- ]forma", re.I)
# half-year reports name the half/interim period on every statement page
_PENALTY_H1 = re.compile(_PENALTY.pattern.replace(r"half[- ]year|interim|", ""), re.I)
H1_LABELS: dict[str, tuple[str, ...]] = {
    "income": ("profit for the half", "loss for the half", "net profit for the half", "profit after tax for the half",
               "profit/(loss) for the half", "(loss)/profit for the half"),
}
_CONSOLIDATED = re.compile(r"consolidated|group", re.I)
PRIMARY = ("income", "balance", "cashflow")
NOTES = ("borrowings", "expenses", "leases", "shares")


_NOTE_HEAD = re.compile(r"^\s{0,40}(?:note\s*)?\d{1,2}(?:\.\d{1,2})?[.)]?\s+[A-Za-z(][^\d]{2,70}$", re.I)


def _note_headings(text: str) -> list[str]:
    """Short lines that look like numbered note headings ("14 Interest-bearing liabilities", "Note 5. Leases")."""
    return [ln.strip() for ln in text.splitlines() if _NOTE_HEAD.match(ln)]


def load_pages(pages_dir: Path) -> list[str]:
    """Return page texts in order; index i holds PDF page i+1."""
    files = sorted(pages_dir.glob("*.txt"))
    out: list[str] = []
    for f in files:
        n = int(f.stem)
        while len(out) < n - 1:
            out.append("")
        out.append(f.read_text(errors="replace"))
    return out


def compact(text: str) -> str:
    """Shrink layout text for prompting: drop watermark/blank-run lines, strip the common indent and scale runs of
    3+ spaces to a third (min 2) so column order and rough alignment survive."""
    lines = [ln.rstrip() for ln in text.replace("\f", "").splitlines() if not _WATERMARK.match(ln)]
    body = [ln for ln in lines if ln.strip()]
    indent = min((len(ln) - len(ln.lstrip(" ")) for ln in body), default=0)
    out: list[str] = []
    for ln in lines:
        if not ln.strip():
            if out and out[-1] != "":
                out.append("")
            continue
        ln = ln[indent:].replace("\t", "    ")
        out.append(re.sub(r" {3,}", lambda m: " " * max(2, round(len(m.group(0)) / 3)), ln))
    return "\n".join(out).strip()


def _head(text: str, n: int = 15) -> str:
    """First n non-empty lines joined with single spaces (titles are often split over lines)."""
    lines = [ln.strip() for ln in text.splitlines() if ln.strip() and not _WATERMARK.match(ln)][:n]
    return re.sub(r"\s+", " ", " ".join(lines))


def _label_hits(text: str, labels: tuple[str, ...]) -> int:
    """Number of distinct labels that start a line carrying at least one figure."""
    hits = set()
    for ln in text.splitlines():
        s = ln.strip().lower()
        if not s or not _NUM.search(s[10:] if len(s) > 10 else ""):
            continue
        for lab in labels:
            if s.startswith(lab):
                hits.add(lab)
    return len(hits)


def score_page(text: str, h1: bool = False) -> dict[str, float]:
    """Score one page for every kind; higher is more likely. `h1`: half-year report (interim titles/labels)."""
    head = _head(text)
    low = text.lower()
    nums = len(_NUM.findall(text))
    scores: dict[str, float] = {}
    penal = 4.0 if (_PENALTY_H1 if h1 else _PENALTY).search(head) else 0.0
    for kind in PRIMARY:
        labels = LABELS[kind] + H1_LABELS.get(kind, ()) if h1 else LABELS[kind]
        s = float(_label_hits(text, labels)) + 0.5 * sum(1 for kw in SECTIONS[kind] if kw in low)
        if _title_hit(text, kind, h1=h1):
            s += 6
            if _CONSOLIDATED.search(head):
                s += 1
        if nums < 40:
            s -= 4
        if "notes to the" in head.lower() and not _title_hit(text, kind, h1=h1):
            s -= 2
        scores[kind] = s - penal
    for kind in NOTES:
        s = float(sum(1 for kw in LABELS[kind] if kw in low)) * 0.5 + _label_hits(text, LABELS[kind]) * 0.5
        if NOTE_TITLES[kind].search(head) or any(NOTE_TITLES[kind].search(h) for h in _note_headings(text)):
            s += 3
        if nums < 15:
            s -= 4
        scores[kind] = s - penal
    if re.search(r"\d{1,3}(?:,\d{3}){2,}", text) and re.search(r"ordinary shares|units on issue|shares on issue|"
                                                              r"securities on issue|stapled securities|"
                                                              r"number of (?:ordinary )?(?:shares|units|securities)",
                                                              low):
        scores["shares"] += 3
    # notes should not be primary statements
    if any(_title_hit(text, k, h1=h1) for k in PRIMARY):
        for kind in NOTES:
            scores[kind] -= 3
    if "lease" not in low:
        scores["leases"] -= 5
    if not re.search(r"shares|units|securities", low):
        scores["shares"] -= 5
    return scores


def rank(pages: list[str], h1: bool = False) -> dict[str, list[tuple[float, int]]]:
    """For each kind, (score, page) sorted best first; page numbers are 1-based."""
    table: dict[str, list[tuple[float, int]]] = {k: [] for k in PRIMARY + NOTES}
    for i, text in enumerate(pages, start=1):
        if not text.strip():
            continue
        for k, s in score_page(text, h1).items():
            table[k].append((s, i))
    for k in table:
        table[k].sort(key=lambda t: (-t[0], t[1]))
    return table


def select_pages(pages: list[str], wide: bool = False, h1: bool = False) -> dict[str, list[int]]:
    """Choose pages per kind. `wide` (escalation) keeps more candidates and both neighbours of primary pages.
    `h1`: the document is a half-year (interim) report."""
    table = rank(pages, h1)
    chosen: dict[str, list[int]] = {}
    for kind in PRIMARY:
        cands = table[kind]
        if not cands or cands[0][0] < 4:
            chosen[kind] = []
            continue
        best_s, best = cands[0]
        sel = [best]
        page_score = dict((p, s) for s, p in cands)
        for p in (best - 1, best + 1):
            # continuation: adjacent page scoring for this kind, without another statement's title
            if 1 <= p <= len(pages) and page_score.get(p, 0) >= 3 and \
                    not any(_title_hit(pages[p - 1], k, h1=h1) for k in PRIMARY if k != kind):
                sel.append(p)
        if wide:
            sel += [p for s, p in cands[1:3] if s >= 0.6 * best_s]
            sel += [best - 1, best + 1]
        chosen[kind] = sorted({p for p in sel if 1 <= p <= len(pages)})
    inc, bal, cf = chosen["income"], chosen["balance"], chosen["cashflow"]
    if h1 and inc and cf:
        # half-year statements are printed together; a balance sheet located outside the income-to-cash-flow block
        # (a summary table, while the statement itself has no title in the text, as in bank results packs) brings
        # in the pages of the block
        lo, hi = min(inc[0], cf[0]), max(inc[-1], cf[-1])
        if hi - lo <= 6 and not any(lo <= p <= hi for p in bal):
            chosen["balance"] = sorted(set(bal) | (set(range(lo, hi + 1)) - set(inc) - set(cf)))
    used = {p for v in chosen.values() for p in v}
    for kind in NOTES:
        cands = [(s, p) for s, p in table[kind] if s >= 5]
        take = 3 if wide else 2
        sel = []
        for s, p in cands:
            if len(sel) >= take:
                break
            if p not in used or wide:
                sel.append(p)
        chosen[kind] = sorted(sel)
        used |= set(sel)
    return chosen


def flat(chosen: dict[str, list[int]]) -> list[int]:
    return sorted({p for v in chosen.values() for p in v})
