"""Batch orchestration: annual-report page text -> `data/asx/facts/{TICKER}.csv` (SPEC §4.2).

Per report (ticker-year from `data/asx/docs/index.csv`):
1. locate statement/note pages (`locate.py`, no model call);
2. first pass with the cheap tier (`smol`) on those pages;
3. checks (`checks.py`); on failure one re-run with the stronger tier (`default`) and a wider page set;
   the attempt with fewer failing checks is kept and its remaining flags are written to `check`.
Raw model responses are cached in `data/asx/facts/raw/{TICKER}/{ids_id}.{tier}.json`, so reruns only call the model
for new reports and facts can be rebuilt offline (`--offline`). Every call is logged in `data/asx/extract_log.csv`.
Reports of one ticker are processed in fiscal-year order so comparatives can be checked against the report for the
prior balance date; tickers run concurrently. `fiscal_year` in the facts comes from the balance dates printed in the
report (calendar year of the balance date; 52/53-week years ending in the first days of January count to the prior
year), falling back to the index year when no balance date was read.

Half-year (interim) reports (SPEC_v2 §5): run with `index_csv=data/asx/docs/index_h1.csv`,
`facts_dir=data/asx/facts_h1`, `log_csv=data/asx/extract_log_h1.csv`. Index rows with `period=H1` use the H1 page
locator and prompt (current half-year and comparative columns, with the comparative balance date read separately);
facts carry `period` and the index fiscal year: current values and flow comparatives are `H1`, balance-sheet
comparatives at the prior year end are `FY` rows of that year (see `fact_rows`).

Usage (inside the eval kernel, which supplies `completion`):
    from arf.extract.run import run
    def ask(prompt, system, schema, tier):
        h = completion(prompt, model=tier, system=system, schema=schema); r = h.wait()
        r["_model"] = h.attempts[-1]["model"]; return r
    run(ask=ask, workers=16, max_cost=1000)
Offline rebuild from cached responses: `uv run python -m arf.extract.run --offline`.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import re
import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Callable

from arf.extract import checks, llm, locate
from arf.schema import BY_NAME, FACT_COLUMNS, FIELD_NAMES

ROOT = Path(__file__).resolve().parents[3]
LOG_COLUMNS = ("ticker", "fiscal_year", "ids_id", "pages_sent", "tier", "chars_in", "chars_out", "est_cost",
               "checks", "seconds", "model", "chosen")
Ask = Callable[[str, str, dict, str], dict]
MAX_PAGE_CHARS = 12000  # per compacted page; guards against pages of dense prose or broken text layers


@dataclass(frozen=True)
class Report:
    """One ticker-year document. Multi-part reports (index flag `part=k/n`) are one Report whose `parts` are read
    as consecutive pages; `ids_id` (the cache key) is the first part's id."""
    ticker: str
    fiscal_year: int
    date: str
    ids_id: str
    pages_dir: Path
    group: str
    provisional: bool = False  # index fiscal year not yet confirmed from the document text (AsxDocs flag)
    parts: tuple[tuple[str, Path], ...] = ()
    unreadable: bool = False  # AsxDocs flag text_unreadable_needs_ocr: garbled text layer, not sent to the model
    period: str = "FY"  # index column `period`: FY (annual report) or H1 (half-year report, SPEC_v2 §5)
    period_end: str = ""  # index period end (H1: half-year end read from the document text at selection)

    def load(self) -> tuple[list[str], list[tuple[str, int]]]:
        """Page texts (virtual 1-based numbering across parts) and virtual page -> (ids_id, real page)."""
        pages, where = [], []
        for ids, pdir in self.parts or ((self.ids_id, self.pages_dir),):
            part = locate.load_pages(pdir)
            pages += part
            where += [(ids, i) for i in range(1, len(part) + 1)]
        return pages, where


def load_groups(universe_csv: Path) -> dict[str, str]:
    """ticker -> sector group from the universe file (column `group` or `sector_group`)."""
    if not universe_csv.exists():
        return {}
    with open(universe_csv, newline="") as f:
        rows = list(csv.DictReader(f))
    col = next((c for c in ("group", "sector_group") if rows and c in rows[0]), None)
    return {r["ticker"]: r[col] for r in rows if col and r.get(col)}


def load_index(index_csv: Path, docs_root: Path, groups: dict[str, str]) -> list[Report]:
    """Reports whose page text exists (all parts for multi-part reports). Group: universe file, else an index
    `group` column, else nonfin."""
    out = []
    multi: dict[tuple[str, str], list[tuple[int, dict, Path]]] = {}
    with open(index_csv, newline="") as f:
        for r in csv.DictReader(f):
            pdir = docs_root / r["ticker"] / "pages" / r["ids_id"]
            ready = pdir.is_dir() and any(pdir.glob("*.txt"))
            m = re.search(r"part=(\d+)/(\d+)", r.get("flags") or "")
            if m:
                multi.setdefault((r["ticker"], r["fiscal_year"]), []).append((int(m.group(1)), r, pdir if ready
                                                                              else None))
                continue
            if ready:
                out.append(_report(r, pdir, groups))
    for parts in multi.values():
        parts.sort(key=lambda t: t[0])
        if all(p for _, _, p in parts):
            first = parts[0][1]
            out.append(_report(first, parts[0][2], groups,
                               tuple((r["ids_id"], p) for _, r, p in parts)))
    return out


def _report(r: dict, pdir: Path, groups: dict[str, str], parts: tuple = ()) -> Report:
    group = groups.get(r["ticker"]) or r.get("group") or "nonfin"
    flags = r.get("flags") or ""
    return Report(r["ticker"], int(r["fiscal_year"]), r["date"], r["ids_id"], pdir, group,
                  "fy_provisional" in flags, parts, "text_unreadable" in flags, r.get("period") or "FY",
                  r.get("period_end") or "")


class Spend:
    """Thread-safe running estimate of model spend (USD) with a hard ceiling."""

    def __init__(self, start: float, limit: float, deadline: float | None = None):
        self.total, self.limit, self.deadline, self.lock = start, limit, deadline, threading.Lock()

    def can_spend(self) -> bool:
        """False once the cost ceiling or the wall-clock deadline (epoch seconds) is reached."""
        with self.lock:
            return self.total < self.limit and (self.deadline is None or time.time() < self.deadline)

    def add(self, x: float) -> None:
        with self.lock:
            self.total += x


def raw_path(facts_dir: Path, rep: Report, tier: str) -> Path:
    return facts_dir / "raw" / rep.ticker / f"{rep.ids_id}.{tier}.json"


def doc_hash(pages: list[str]) -> str:
    """Fingerprint of a document's page text; a cached response is stale when the text changes (e.g. after OCR)."""
    return hashlib.sha1("\f".join(pages).encode("utf-8", "replace")).hexdigest()[:16]


def stale_paths(facts_dir: Path, rep: Report) -> list[Path]:
    return sorted((facts_dir / "raw" / rep.ticker).glob(f"{rep.ids_id}.*.stale*.json"))


def retire(path: Path) -> Path:
    """Keep a stale cached response (its cost stays in the log) under a new name."""
    k = 1
    while (dest := path.with_name(path.name.replace(".json", f".stale{k}.json"))).exists():
        k += 1
    path.rename(dest)
    return dest


def call_model(rep: Report, pages: list[str], ask: Ask, tier: str, wide: bool, facts_dir: Path,
               failed: list[str] | None = None) -> dict:
    """One extraction call on the located pages; cached to disk. `failed`: check flags of the previous attempt."""
    chosen = locate.select_pages(pages, wide=wide, h1=rep.period == "H1")
    sel = locate.flat(chosen)
    prompt = llm.build_prompt(rep.ticker, rep.fiscal_year,
                              {p: locate.compact(pages[p - 1])[:MAX_PAGE_CHARS] for p in sel}, failed, rep.period)
    system = llm.system_prompt(rep.group, rep.period)
    t0 = time.time()
    resp = ask(prompt, system, llm.response_schema(rep.group, rep.period), tier)
    secs = time.time() - t0
    model = resp.pop("_model", tier)
    chars_in, chars_out = len(prompt) + len(system), len(json.dumps(resp, separators=(",", ":")))
    rec = {"tier": tier, "model": model, "doc_hash": doc_hash(pages), "pages": chosen, "failed_hint": failed or [], "pages_sent": sel, "chars_in": chars_in,
           "chars_out": chars_out, "est_cost": llm.estimate_cost(chars_in, chars_out, tier), "seconds": round(secs, 1),
           "response": resp}
    path = raw_path(facts_dir, rep, tier)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(rec))
    tmp.replace(path)
    return rec


def fiscal_year_of(period_end: str | None) -> int | None:
    """Fiscal year of a balance date: its calendar year, except 52/53-week years ending in the first week of
    January, which belong to the previous year."""
    if not period_end or not re.match(r"\d{4}-\d\d-\d\d$", period_end):
        return None
    y, m, d = int(period_end[:4]), int(period_end[5:7]), int(period_end[8:10])
    return y - 1 if (m == 1 and d <= 7) else y


Earlier = dict[str, tuple[str, dict[str, float]]]  # period end -> (currency, current-basis values)
FLOW_FIELDS = frozenset([f for f in FIELD_NAMES if BY_NAME[f].statement in ("income", "cashflow")] + list(llm.AUX))


def h1_reference(resp: dict, prev: Earlier, ref: Earlier | None) -> dict[str, float] | None:
    """Earlier-reported values for a half-year report's comparatives, like with like: flows from the prior
    half-year report (its current column), balances from the annual report for the comparative balance date
    (`ref`, FY facts) or else the half-year report for that date."""
    cur = (resp.get("currency") or "").upper()
    out: dict[str, float] = {}
    flows = prev.get(resp.get("prior_period_end") or "")
    if flows and flows[0] == cur:
        out |= {f: v for f, v in flows[1].items() if f in FLOW_FIELDS}
    pbd = resp.get("prior_balance_date") or ""
    bal = (ref or {}).get(pbd) or prev.get(pbd)
    if bal and bal[0] == cur:
        out |= {f: v for f, v in bal[1].items() if f not in FLOW_FIELDS}
    return out or None


def evaluate(rep: Report, rec: dict, pages: list[str], prev: Earlier, ref: Earlier | None = None):
    """Values and checks for one attempt. `prev`: balance date -> (currency, current values) of earlier reports
    of the ticker, used to compare this report's comparatives with what was reported a year earlier. `ref`
    (half-year reports): the same from the ticker's annual reports (FY facts)."""
    resp = rec["response"]
    cur = (resp.get("currency") or "").upper()
    if rep.period == "H1":
        prev_current = h1_reference(resp, prev, ref)
    else:
        before = prev.get(resp.get("prior_period_end") or "")
        prev_current = before[1] if before and before[0] == cur else None
    signs = {f: BY_NAME[f].sign for f in FIELD_NAMES}
    texts = {i: t for i, t in enumerate(pages, start=1)}
    values = llm.combine(llm.to_items(resp, texts), signs)
    if rep.period == "H1":
        flags, report = checks.check_report(values, texts, rep.group, rep.fiscal_year, resp.get("period_end"),
                                            resp.get("currency"), prev_current, "H1", rep.period_end or None)
    else:
        flags, report = checks.check_report(values, texts, rep.group, rep.fiscal_year, resp.get("period_end"),
                                            resp.get("currency"), prev_current)
    return values, flags, report


def _severity(report_flags: list[str]) -> float:
    """Number of failing checks; provenance failures count per value, label mismatches half per value."""
    n = 0.0
    for f in report_flags:
        kind, _, rest = f.partition(":")
        if kind == "prov":
            n += int(rest or 1)
        elif kind == "label":
            n += 0.5 * int(rest or 1)
        elif kind in checks.ESCALATE:
            n += 1
    return n


def comparative_balance_period(period_end: str | None, balance_date: str | None, fiscal_year: int) -> tuple[str, int]:
    """(period, fiscal_year) of a half-year report's balance-sheet comparative: the prior year end (``FY``, its
    own fiscal year) when the date is up to ~8.5 months before the half-year end, else the half-year one year
    earlier (``H1``). Unknown dates: the prior year end."""
    try:
        gap = (date.fromisoformat(period_end or "") - date.fromisoformat(balance_date or "")).days
    except ValueError:
        return "FY", fiscal_year - 1
    if gap <= 260:
        return "FY", fiscal_year_of(balance_date) or fiscal_year - 1
    return "H1", fiscal_year - 1


def fact_rows(rep: Report, rec: dict, values, flags, where: list[tuple[str, int]]) -> list[dict]:
    """Fact rows (SPEC §4.2). Half-year reports add `period`: current values and flow comparatives are `H1` of the
    index fiscal year / the prior fiscal year; balance-sheet comparatives carry their own date and period
    (normally `FY` at the prior year end)."""
    resp = rec["response"]
    currency = (resp.get("currency") or "").upper()
    h1 = rep.period == "H1"
    # fiscal year from the document's balance dates; the index year is the fallback (it can be provisional)
    fy_cur = rep.fiscal_year if h1 else fiscal_year_of(resp.get("period_end")) or rep.fiscal_year
    fy_pri = fy_cur - 1 if h1 else fiscal_year_of(resp.get("prior_period_end")) or fy_cur - 1
    pbd = resp.get("prior_balance_date") or resp.get("prior_period_end")
    bal_period, bal_fy = comparative_balance_period(resp.get("period_end"), pbd, rep.fiscal_year) if h1 else ("", 0)
    rows = []
    for (f, basis), val in values.items():
        if f not in BY_NAME:
            continue  # auxiliary check-only fields
        method = f"llm:{rec['model']}" if len(val.items) == 1 else "derived:sum_lines"
        doc, page = (where[val.page - 1] if val.page and 0 < val.page <= len(where) else (rep.ids_id, ""))
        row = {
            "ticker": rep.ticker,
            "fiscal_year": fy_cur if basis == "current" else fy_pri,
            "period_end": resp.get("period_end") if basis == "current" else resp.get("prior_period_end"),
            "report_date": rep.date, "basis": basis, "field": f,
            "value": "" if val.value is None else round(val.value, 6),
            "currency": currency, "doc_ids_id": doc, "page": page, "method": method,
            "check": ";".join(flags.get((f, basis), [])) or "ok",
        }
        if h1:
            row["period"] = "H1"
            if basis == "comparative" and f not in FLOW_FIELDS:
                row |= {"fiscal_year": bal_fy, "period_end": pbd, "period": bal_period}
        rows.append(row)
    order = {n: i for i, n in enumerate(FIELD_NAMES)}
    rows.sort(key=lambda r: (r["fiscal_year"], r["basis"] != "current", order[r["field"]]))
    return rows


def _log_row(rep: Report, rec: dict, report_flags: list[str], chosen: bool) -> dict:
    return {"ticker": rep.ticker, "fiscal_year": rep.fiscal_year, "ids_id": rep.ids_id,
            "pages_sent": ";".join(map(str, rec["pages_sent"])), "tier": rec["tier"], "chars_in": rec["chars_in"],
            "chars_out": rec["chars_out"], "est_cost": round(rec["est_cost"], 5),
            "checks": ";".join(report_flags) or "ok", "seconds": rec["seconds"], "model": rec["model"],
            "chosen": int(chosen)}


def process_ticker(reps: list[Report], ask: Ask | None, facts_dir: Path, spend: Spend,
                   escalate: bool = True, ref: Earlier | None = None) -> tuple[list[dict], list[dict]]:
    """Extract all reports of one ticker in fiscal-year order. Returns (fact rows, log rows). `ref`: values of the
    ticker's annual reports by balance date (comparative checks of half-year reports)."""
    facts, logs = [], []
    prev: dict[str, tuple[str, dict[str, float]]] = {}
    for rep in sorted(reps, key=lambda r: r.fiscal_year):
        pages, where = rep.load()
        dh = doc_hash(pages)
        for tier in ("smol", "default"):
            path = raw_path(facts_dir, rep, tier)
            if path.exists() and json.loads(path.read_text()).get("doc_hash", dh) != dh:
                retire(path)
        for sp in stale_paths(facts_dir, rep):
            logs.append(_log_row(rep, json.loads(sp.read_text()), ["stale_text"], False))
        # a provisional index year can legitimately disagree with the balance date: flag it, do not escalate
        ignore = ("period",) if rep.provisional else ()
        attempts = []
        for tier, wide in (("smol", False), ("default", True)):
            path = raw_path(facts_dir, rep, tier)
            if rep.unreadable or not path.exists() and not any(
                    locate.select_pages(pages, wide=True, h1=rep.period == "H1")[k] for k in locate.PRIMARY):
                logs.append({"ticker": rep.ticker, "fiscal_year": rep.fiscal_year, "ids_id": rep.ids_id,
                             "pages_sent": "", "tier": "", "chars_in": 0, "chars_out": 0, "est_cost": 0,
                             "checks": "needs_ocr" if rep.unreadable else "no_statements", "seconds": 0,
                             "model": "", "chosen": 0})
                for t in ("smol", "default"):  # keep the cost of calls made before the doc was flagged
                    if raw_path(facts_dir, rep, t).exists():
                        logs.append(_log_row(rep, json.loads(raw_path(facts_dir, rep, t).read_text()),
                                             ["needs_ocr"], False))
                break  # garbled / missing text layer or no statements found: nothing to send
            if tier == "default" and not path.exists() and (not escalate or not attempts
                                                            or not checks.needs_escalation(attempts[-1][3], ignore)):
                break
            if path.exists():  # cached attempts are always reused (already paid for)
                rec = json.loads(path.read_text())
            elif ask is not None and spend.can_spend():
                rec = call_model(rep, pages, ask, tier, wide, facts_dir, attempts[-1][3] if attempts else None)
                spend.add(rec["est_cost"])
            else:
                break
            attempts.append((rec, *evaluate(rep, rec, pages, prev, ref)))
        if not attempts:
            continue
        # fewest failing checks, then most values, then the later (stronger) attempt
        best = min(range(len(attempts)), key=lambda i: (_severity(attempts[i][3]), -len(attempts[i][1]), -i))
        for i, (rec, values, flags, report) in enumerate(attempts):
            logs.append(_log_row(rep, rec, report, i == best))
        rec, values, flags, _ = attempts[best]
        facts += fact_rows(rep, rec, values, flags, where)
        resp = rec["response"]
        if resp.get("period_end"):
            prev[resp["period_end"]] = ((resp.get("currency") or "").upper(),
                                        {f: v.value for (f, b), v in values.items()
                                         if b == "current" and v.value is not None})
    return facts, logs


def load_reference(path: Path) -> Earlier:
    """Current-basis values of a facts file by period end: (currency, {field: value})."""
    out: Earlier = {}
    if not path.exists():
        return out
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            if r["basis"] == "current" and r["value"] != "" and r["period_end"]:
                out.setdefault(r["period_end"], (r["currency"], {}))[1][r["field"]] = float(r["value"])
    return out


def _write_csv(path: Path, columns, rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(columns))
        w.writeheader()
        w.writerows(rows)
    tmp.replace(path)


def run(ask: Ask | None = None, index_csv: Path | None = None, docs_root: Path | None = None,
        facts_dir: Path | None = None, log_csv: Path | None = None, universe_csv: Path | None = None,
        workers: int = 16, max_cost: float = 1000.0, tickers: list[str] | None = None,
        escalate: bool = True, deadline: float | None = None, ref_facts_dir: Path | None = None) -> dict:
    """Process every indexed report with page text; returns a summary dict.

    Half-year indexes (column `period` = H1, e.g. `data/asx/docs/index_h1.csv`) write fact files with the extra
    `period` column; their comparatives are checked against the annual-report facts in `ref_facts_dir`
    (default `data/asx/facts`)."""
    index_csv = index_csv or ROOT / "data/asx/docs/index.csv"
    docs_root = docs_root or ROOT / "data/asx/docs"
    facts_dir = facts_dir or ROOT / "data/asx/facts"
    log_csv = log_csv or ROOT / "data/asx/extract_log.csv"
    universe_csv = universe_csv or ROOT / "data/universe/universe.csv"
    ref_facts_dir = ref_facts_dir or ROOT / "data/asx/facts"
    reps = load_index(index_csv, docs_root, load_groups(universe_csv))
    if tickers:
        reps = [r for r in reps if r.ticker in set(tickers)]
    by_ticker: dict[str, list[Report]] = {}
    for r in reps:
        by_ticker.setdefault(r.ticker, []).append(r)

    log_rows: dict[str, list[dict]] = {}
    if log_csv.exists():
        with open(log_csv, newline="") as f:
            for r in csv.DictReader(f):
                log_rows.setdefault(r["ticker"], []).append(r)
    # every model call is cached exactly once (stale and orphaned responses included): the authoritative spend
    spent0 = sum(json.loads(p.read_text()).get("est_cost", 0.0) for p in (facts_dir / "raw").glob("*/*.json"))
    spend = Spend(spent0, max_cost, deadline)
    lock = threading.Lock()

    def one(tic: str):
        h1 = any(r.period == "H1" for r in by_ticker[tic])
        ref = load_reference(ref_facts_dir / f"{tic}.csv") if h1 else None
        facts, logs = process_ticker(by_ticker[tic], ask, facts_dir, spend, escalate, ref)
        with lock:
            if facts:
                _write_csv(facts_dir / f"{tic}.csv", FACT_COLUMNS + (("period",) if h1 else ()), facts)
            log_rows[tic] = logs + [r for r in log_rows.get(tic, [])
                                    if r["ids_id"] not in {x["ids_id"] for x in logs}]
            _write_csv(log_csv, LOG_COLUMNS, [r for t in sorted(log_rows) for r in log_rows[t]])
        return tic, len(facts)

    done, errors = 0, {}
    with ThreadPoolExecutor(max(1, workers)) as ex:
        futs = {ex.submit(one, t): t for t in sorted(by_ticker)}
        for fut in as_completed(futs):
            try:
                fut.result()
                done += 1
            except Exception as e:  # keep other tickers going; the failed ticker is retried on the next run
                errors[futs[fut]] = repr(e)[:300]
    return {"tickers": done, "reports": len(reps), "est_cost_total": round(spend.total, 2),
            "budget_hit": spend.total >= max_cost, "errors": errors}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--offline", action="store_true", help="rebuild facts/log from cached responses only")
    ap.add_argument("--index", type=Path)
    ap.add_argument("--docs", type=Path)
    ap.add_argument("--facts", type=Path)
    ap.add_argument("--log", type=Path)
    ap.add_argument("--tickers", nargs="*")
    a = ap.parse_args()
    if not a.offline:
        ap.error("model calls need an injected `ask`; call run(ask=...) from Python or use --offline")
    print(run(None, a.index, a.docs, a.facts, a.log, tickers=a.tickers))


if __name__ == "__main__":
    main()
