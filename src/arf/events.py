"""Event extraction (SPEC §4.3) from ASX announcement headlines and annual-report text.

Three sources, recorded in `method`:
- `rule`: regular expressions on headlines (high-precision patterns only).
- `judge`: a language-model judge on headlines that mention lenders/creditors/facilities but match no rule; the
  caller injects `judge_fn(headlines) -> list[str | None]` (event type or None). Without it these are skipped.
- `report_text`: the auditor's "material uncertainty ... going concern" wording found in the annual report pages,
  dated at the report's lodgement date.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Callable, Iterable

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
ANN_DIR = ROOT / "data" / "asx" / "announcements"
DOCS = ROOT / "data" / "asx" / "docs"
EVENTS_DIR = ROOT / "data" / "asx" / "events"

RULES: tuple[tuple[str, re.Pattern], ...] = tuple((t, re.compile(p, re.I)) for t, p in (
    ("administration", r"\b(voluntary administrat|administrators? (?:appointed|of)|appointment of (?:joint )?"
                       r"(?:voluntary )?administrator|receivers?(?: and managers?)? (?:appointed|of)|appointment of "
                       r"(?:joint )?receivers?|liquidators? appointed|appointment of (?:joint )?liquidator|deed of "
                       r"company arrangement|creditors'? scheme|scheme of arrangement with (?:its )?creditors|"
                       r"section 439a|second meeting of creditors|chapter 11)"),
    ("covenant", r"\b(covenant (?:waiver|relief|amendment|reset|holiday)|waiver of (?:financial |banking )?"
                 r"covenants?|(?:banking|financial|debt) covenants? (?:waiver|relief|amend)|standstill (?:agreement|"
                 r"with (?:its )?(?:lenders|banks|financiers|noteholders))|lender support|financiers'? support)"),
    ("going_concern", r"\bgoing concern\b"),
    ("capital_raise", r"\b(placement|entitlement offer|rights issue|renounceable|share purchase plan|\bSPP\b|"
                      r"capital raising|equity raising|accelerated (?:non-)?renounceable|institutional offer|"
                      r"recapitali[sz]ation)"),
    ("suspension", r"\bsuspension (?:from|of) (?:official )?quotation\b"),
    ("delisting", r"\b(removal from (?:the )?official list|delisting)\b"),
    ("refinancing", r"\b(refinanc(?:e|ing)|new (?:syndicated )?(?:debt |bank )?facilit(?:y|ies)|debt facility "
                    r"extension|extension of (?:debt|bank) facilit)"),
    ("dividend_suspension", r"\b(dividend (?:suspended|suspension|deferred)|suspen\w+ (?:of )?(?:the )?dividend|"
                            r"no (?:interim |final )?dividend)"),
))
EXCLUDE = re.compile(r"\b(trading halt|pause in trading|appendix 3b|cleansing notice|reinstatement)\b", re.I)
AMBIGUOUS = re.compile(r"\b(lenders?|financiers?|creditors?|banking syndicate|debt facilit|covenant|noteholders?)\b",
                       re.I)
# Going concern: only assertive wording. The auditor's standard responsibilities paragraph ("conclude ... whether a
# material uncertainty exists", "If we conclude that a material uncertainty exists") appears in every report and is
# rejected by BOILERPLATE.
GOING_CONCERN_ASSERT = re.compile(
    r"material uncertainty related to going concern|(?:there is|there exists|existence of|indicates?|represents?|"
    r"constitutes?|gives? rise to|significant doubt.{0,40}and therefore) (?:an? |the )?material uncertainty", re.I)
BOILERPLATE = re.compile(r"whether a material uncertainty|if we conclude|if such disclosures|conclude on the "
                         r"appropriateness", re.I)
FOREIGN_PREFIX = re.compile(r"^\s*([A-Z0-9]{3}):\s")


def going_concern_flag(text: str) -> bool:
    """True if the text asserts a going-concern material uncertainty for the reporting entity."""
    for m in GOING_CONCERN_ASSERT.finditer(text):
        ctx = text[max(0, m.start() - 300): m.end() + 300]
        if "going concern" in ctx.lower() and not BOILERPLATE.search(text[max(0, m.start() - 120): m.end() + 40]):
            return True
    return False


def classify_headline(headline: str, code: str | None = None) -> list[str]:
    """Event types matched by rules; a headline can carry several (e.g. recapitalisation with a covenant waiver).
    Headlines prefixed with another entity's code ("AJM: ...") are that entity's announcements and are skipped."""
    if not isinstance(headline, str) or EXCLUDE.search(headline):
        return []
    pre = FOREIGN_PREFIX.match(headline)
    if pre and code and pre.group(1) != code:
        return []
    return [t for t, pat in RULES if pat.search(headline)]


def headline_events(ann: pd.DataFrame, code_to_ticker: dict[str, str],
                    judge_fn: Callable[[list[str]], list[str | None]] | None = None) -> pd.DataFrame:
    """Events from an announcements table (`code,date,headline,ids_id`)."""
    rows = []
    unmatched = []
    for r in ann.itertuples(index=False):
        types = classify_headline(r.headline, r.code)
        if types:
            rows += [(code_to_ticker.get(r.code, r.code), r.code, r.date, t, r.headline, r.ids_id, "rule")
                     for t in types]
        elif isinstance(r.headline, str) and AMBIGUOUS.search(r.headline) and not EXCLUDE.search(r.headline):
            unmatched.append(r)
    if judge_fn is not None and unmatched:
        verdicts = judge_fn([r.headline for r in unmatched])
        rows += [(code_to_ticker.get(r.code, r.code), r.code, r.date, v, r.headline, r.ids_id, "judge")
                 for r, v in zip(unmatched, verdicts) if v]
    return pd.DataFrame(rows, columns=["ticker", "code", "date", "event_type", "headline", "ids_id", "method"])


def report_going_concern(index: pd.DataFrame) -> pd.DataFrame:
    """Going-concern material uncertainty found in annual-report page text (`data/asx/docs/index.csv` rows)."""
    rows = []
    for r in index.itertuples(index=False):
        pages_dir = DOCS / str(r.ticker) / "pages" / str(r.ids_id)
        if not pages_dir.exists():
            continue
        for page in sorted(pages_dir.glob("*.txt")):
            if going_concern_flag(page.read_text(errors="ignore")):
                rows.append((r.ticker, r.code, r.date, "going_concern",
                             f"Going concern material uncertainty, FY{r.fiscal_year} report p.{int(page.stem)}",
                             r.ids_id, "report_text"))
                break
    return pd.DataFrame(rows, columns=["ticker", "code", "date", "event_type", "headline", "ids_id", "method"])


def load_announcements(codes: Iterable[str]) -> pd.DataFrame:
    frames = [pd.read_csv(ANN_DIR / f"{c}.csv", dtype=str) for c in codes if (ANN_DIR / f"{c}.csv").exists()]
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(
        columns=["code", "date", "time", "price_sensitive", "headline", "pages", "ids_id", "url"])


def write_events(events: pd.DataFrame) -> None:
    """Replace `data/asx/events/` with one CSV per ticker (stale files from earlier runs are removed)."""
    EVENTS_DIR.mkdir(parents=True, exist_ok=True)
    for old in EVENTS_DIR.glob("*.csv"):
        old.unlink()
    for t, g in events.sort_values(["ticker", "date"]).drop_duplicates(["ticker", "date", "event_type"]).groupby(
            "ticker"):
        g.to_csv(EVENTS_DIR / f"{t}.csv", index=False)
