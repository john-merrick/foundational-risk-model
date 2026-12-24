"""EBITDA gap-fill extraction (SPEC_v3 §2.1): `d_and_a`, `finance_costs`, `impairment_expense`, `ebit`.

Scope: non-financial (`nonfin`) annual reports (`data/asx/docs/index.csv`, facts `data/asx/facts`) and half-year
reports (`index_h1.csv`, `data/asx/facts_h1`) whose current-basis facts lack `d_and_a`, or lack both `ebit` and
`finance_costs`. Reports without any facts (unreadable / no statements) are out of scope.

Per report:
1. pages located without a model: the income and cash-flow statements (`locate.select_pages`), the reconciliation
   of profit to operating cash flow, and the expenses, finance-cost, PP&E, intangibles and impairment notes
   (`gap_pages`);
2. the cheap tier (`smol`) transcribes the four fields for the current and comparative columns, and lists the
   fields the statements do not present (`not_presented`); the same provenance rules as the main extraction
   (each value verbatim on the cited page, scale read from the page);
3. checks (`gap_checks`): `prov`, `label`, `unparsed`, `x1000` (current vs comparative), `scale` (value above
   total assets of the report), `cash_line` (a cash-flow line such as 'interest paid' cited for an expense
   field), `ebit_label` (an EBIT value whose row label is profit before tax, segment / underlying EBIT or a
   bare profit line), `period` (balance date differs from the report's facts); informational (no re-run):
   `impairment_label` (receivables / credit-loss impairment or a reversal cited as impairment expense),
   `net_finance` (a net finance-cost line cited as gross finance costs); one re-run with the
   stronger tier on a wider page set when a check fails or a field the report lacked is neither found nor
   reported as not presented; the attempt with fewer failures is kept.

Output: `data/asx/facts_gap/{TICKER}.csv` (FY) and `data/asx/facts_gap_h1/{TICKER}.csv` (H1, with `period`), SPEC
§4.2 columns, fiscal years and period ends aligned to the report's original facts. A field reported as not
presented gets explicit rows (current and comparative) with a blank value and `check=not_presented`; a field
neither found nor reported absent gets no row. The original facts files are never modified. Raw responses are
cached in `<facts_gap>/raw/{TICKER}/{ids_id}.{tier}.json` (offline rebuild: `--offline`); every call is logged in
`data/asx/extract_log_gap.csv` (`period` column FY/H1) with its estimated cost.

Usage (eval kernel, which supplies `completion`):
    from arf.extract.gap import run_gap
    run_gap(ask=ask, workers=4, max_cost=150, deadline=time.time() + 3300)
Offline rebuild: `uv run python -m arf.extract.gap --offline`.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from arf.extract import llm, locate
from arf.extract.checks import label_ok, page_numbers, provenance_ok
from arf.extract.run import (LOG_COLUMNS, MAX_PAGE_CHARS, ROOT, Ask, Report, Spend, _log_row, _write_csv, doc_hash,
                             fact_rows, load_groups, load_index, raw_path)
from arf.schema import BY_NAME, FACT_COLUMNS

GAP_FIELDS = ("d_and_a", "finance_costs", "impairment_expense", "ebit")
GAP_LOG_COLUMNS = LOG_COLUMNS + ("period",)
TARGETS = {
    "FY": ("data/asx/docs/index.csv", "data/asx/facts", "data/asx/facts_gap"),
    "H1": ("data/asx/docs/index_h1.csv", "data/asx/facts_h1", "data/asx/facts_gap_h1"),
}

# --- page location -------------------------------------------------------------------------------------------

GAP_KINDS: dict[str, tuple[re.Pattern, tuple[str, ...]]] = {
    "recon": (re.compile(r"reconciliation of (?:net )?(?:profit|loss|\(loss\)|result|operating|cash)|"
                         r"reconciliation of cash ?flows?|cash flows? from operating activities|"
                         r"notes? to the (?:consolidated )?(?:statement of )?cash ?flows?", re.I),
              ("depreciation", "amortisation", "amortization", "impairment", "profit for the", "net profit",
               "loss for the", "profit after", "non-cash", "share-based", "share based", "changes in", "(increase)",
               "increase in", "decrease in", "net cash", "unrealised")),
    "ppe": (re.compile(r"property,? plant|plant and equipment|fixed assets", re.I),
            ("depreciation", "additions", "disposals", "carrying amount", "accumulated depreciation",
             "closing", "opening", "impairment", "balance at", "transfers")),
    "intangibles": (re.compile(r"intangible|goodwill", re.I),
                    ("amortisation", "amortization", "goodwill", "software", "brand", "impairment", "additions",
                     "carrying amount", "balance at", "customer")),
    "finance": (re.compile(r"finance (?:costs|income|expenses)|net finance|borrowing costs|interest (?:expense|income)",
                           re.I),
                ("interest expense", "interest on", "finance costs", "finance cost", "borrowing costs",
                 "unwinding", "interest income", "net finance", "interest paid", "total finance")),
    "expenses": (locate.NOTE_TITLES["expenses"], locate.LABELS["expenses"]),
    "segment": (re.compile(r"segment|operating segments|ebitda", re.I),
                ("less: depreciation", "less depreciation", "depreciation and amortisation", "depreciation",
                 "amortisation", "ebitda", "segment result", "segment ebit", "earnings before interest",
                 "total segment", "unallocated")),
    "impairment": (re.compile(r"impairment", re.I),
                   ("impairment of", "impairment charge", "impairment loss", "impairment expense", "write-down",
                    "write down", "impairment")),
}
MAX_GAP_PAGES = 12
_COMMENTARY = re.compile(r"directors.? report|review of operations|operating and financial review", re.I)


def gap_scores(text: str, h1: bool = False) -> dict[str, float]:
    """Score one page for each gap kind: line labels carrying figures, plus a title / note heading."""
    head = locate._head(text)
    nums = len(locate._NUM.findall(text))
    penal = 4.0 if (locate._PENALTY_H1 if h1 else locate._PENALTY).search(head) else 0.0
    headings = locate._note_headings(text)
    out = {}
    for kind, (title, labels) in GAP_KINDS.items():
        s = float(locate._label_hits(text, labels))
        if title.search(head) or any(title.search(h) for h in headings):
            s += 3
        if nums < 15:
            s -= 4
        # segment notes carry the group D&A in many reports: exempt from the summary/segment penalty, but not
        # the directors' report commentary
        out[kind] = s - (4.0 * bool(_COMMENTARY.search(head)) if kind == "segment" else penal)
    return out


def gap_pages(pages: list[str], h1: bool = False, wide: bool = False) -> list[int]:
    """1-based pages to send: income and cash-flow statements (+ expenses note) from the main locator, then the best
    page(s) per gap kind scoring >= 4 (two per kind when `wide`, plus the statements' neighbours)."""
    chosen = locate.select_pages(pages, wide=wide, h1=h1)
    sel: list[int] = []
    for k in ("income", "cashflow", "expenses"):
        sel += [p for p in chosen[k] if p not in sel]
    scored = [(gap_scores(t, h1), i) for i, t in enumerate(pages, 1) if t.strip()]
    take = 2 if wide else 1
    for kind in GAP_KINDS:
        best = sorted(((s[kind], i) for s, i in scored if s[kind] >= 4), key=lambda t: (-t[0], t[1]))
        sel += [i for _, i in best[:take] if i not in sel]
    return sorted(sel[:MAX_GAP_PAGES + (6 if wide else 0)])


# --- prompt --------------------------------------------------------------------------------------------------

_ITEM_RULES = llm.SYSTEM[llm.SYSTEM.index("  v: the number EXACTLY"):llm.SYSTEM.index("Rules:")]
_RULES = llm.SYSTEM[llm.SYSTEM.index("Rules:"):llm.SYSTEM.index("- Prefer the primary statements")]
assert "If a field is not printed, omit it." in _RULES
_RULES = _RULES.replace("If a field is not printed, omit it.",
                        "If a field is not printed on the supplied pages, omit it (see not_presented).")

GAP_DEFS = {
    "d_and_a": "Depreciation and amortisation expense for the period, including depreciation of right-of-use assets. "
               "Look in the income statement, the expenses note, the reconciliation of profit to net cash from "
               "operating activities (add-back 'Depreciation and amortisation') and the PP&E / intangibles / "
               "right-of-use notes ('Depreciation charge', 'Amortisation') and the segment note's reconciliation of "
               "EBITDA to profit (group total, e.g. 'Less: depreciation and amortisation'). Prefer one printed total; else return "
               "the depreciation, amortisation and right-of-use depreciation lines separately (summed in code). "
               "Never include impairment.",
    "finance_costs": "Finance costs / interest expense, GROSS (before finance income), including interest on lease "
                     "liabilities, from the income statement or a finance-cost / expenses note; never the cash-flow "
                     "statement's interest paid line. If only a net finance cost line is printed, omit the field "
                     "(do not list it as not presented).",
    "impairment_expense": "Impairment of goodwill, intangibles, PP&E, exploration assets and investments recognised "
                          "in profit or loss (not impairment of receivables / expected credit losses).",
    "ebit": "Operating profit / earnings before interest and tax / profit before net finance costs and income tax, "
            "only when printed as a line item of the income statement (never computed; not a segment or "
            "'underlying' figure).",
}


def gap_system(period: str) -> str:
    doc = "half-year (interim) financial report" if period == "H1" else "annual report"
    col = ("the current half-year (six months to period_end)", "the comparative half-year") if period == "H1" else \
        ("the financial year this report is for", "the immediately preceding year's comparative column")
    return (
        f"You transcribe four figures from the financial statements and notes of an ASX-listed entity's {doc}.\n"
        "Use the consolidated group only: never parent-entity, closed-group (deed of cross guarantee) or segment-only "
        "figures, except a segment note's group total.\n"
        "You are given selected pages as text (pdftotext layout); each page starts with a marker `=== PAGE n ===`.\n\n"
        "Return JSON with:\n"
        "- period_end / prior_period_end: end dates (YYYY-MM-DD) of the current and comparative periods.\n"
        "- currency: ISO code of the presentation currency of the consolidated statements.\n"
        "- values: one item per field and column found, with\n"
        "  f: field name (list below);\n"
        f'  b: "cur" = {col[0]}; "pri" = {col[1]}. Ignore any other columns.\n'
        + _ITEM_RULES +
        "- not_presented: the fields (of the four) for which the supplied statements and notes clearly show no such "
        "line, e.g. ebit when the income statement goes from expenses straight to finance costs and profit before "
        "tax, or impairment_expense when no impairment is recognised anywhere. Never list a field you return a "
        "value for, and do not list a field only because the relevant note is not among the pages.\n\n"
        + _RULES +
        "\nFields (name [sign]: definition):\n"
        + "\n".join(f"- {f} [{BY_NAME[f].sign}]: {GAP_DEFS[f]}" for f in GAP_FIELDS) + "\n")


def gap_schema() -> dict:
    item = {"type": "object", "properties": {
        "f": {"type": "string", "enum": list(GAP_FIELDS)}, "b": {"type": "string", "enum": ["cur", "pri"]},
        "v": {"type": "string"}, "s": {"type": "string", "enum": list(llm.SCALES)}, "neg": {"type": "boolean"},
        "p": {"type": "integer"}, "l": {"type": "string"}},
        "required": ["f", "b", "v", "s", "neg", "p", "l"]}
    return {"type": "object", "properties": {
        "period_end": {"type": "string"}, "prior_period_end": {"type": "string"}, "currency": {"type": "string"},
        "values": {"type": "array", "items": item},
        "not_presented": {"type": "array", "items": {"type": "string", "enum": list(GAP_FIELDS)}}},
        "required": ["period_end", "prior_period_end", "currency", "values", "not_presented"]}


def gap_prompt(rep: Report, pages: dict[int, str], failed: list[str] | None = None) -> str:
    if rep.period == "H1":
        head = (f"Entity ASX code: {rep.ticker}. This is the half-year (interim) report for the first half of the "
                f"financial year ending in {rep.fiscal_year} (H1 FY{rep.fiscal_year}).\n")
    else:
        head = (f"Entity ASX code: {rep.ticker}. This is the annual report for the financial year ending in "
                f"{rep.fiscal_year} (FY{rep.fiscal_year}).\n")
    if failed:
        head += ("A previous automatic transcription failed these checks: " + "; ".join(failed) +
                 ". Read the pages carefully; transcribe exactly what is printed.\n")
    return head + "\n" + "\n\n".join(f"=== PAGE {p} ===\n{t}" for p, t in sorted(pages.items()))


# --- scope, checks, rows -------------------------------------------------------------------------------------

def load_report_facts(facts_dir: Path, ticker: str, h1: bool) -> dict[str, list[dict]]:
    """Original fact rows of a ticker by document id (H1 files: rows of the H1 report incl. FY-labelled
    comparatives)."""
    p = facts_dir / f"{ticker}.csv"
    out: dict[str, list[dict]] = {}
    if p.exists():
        with open(p, newline="") as f:
            for r in csv.DictReader(f):
                out.setdefault(r["doc_ids_id"], []).append(r)
    return out


def report_rows(rep: Report, by_doc: dict[str, list[dict]]) -> list[dict]:
    ids = [i for i, _ in rep.parts] or [rep.ids_id]
    return [r for i in ids for r in by_doc.get(i, [])]


def needed(targets: list[str]) -> list[str]:
    """The gaps that put a report in scope: `d_and_a`, and `finance_costs` when `ebit` is also missing (a printed
    EBIT line is optional; finance costs are needed to derive it)."""
    return [f for f in ("d_and_a",) if f in targets] + \
        (["finance_costs"] if "finance_costs" in targets and "ebit" in targets else [])


def missing_targets(rows: list[dict]) -> list[str] | None:
    """Gap fields a report lacks (current basis), or None when the report is out of scope (no facts, or
    `d_and_a` present and one of `ebit` / `finance_costs` present)."""
    have = {r["field"] for r in rows if r["basis"] == "current" and r["value"] != ""}
    if not have:
        return None
    if "d_and_a" in have and ("ebit" in have or "finance_costs" in have):
        return None
    return [f for f in GAP_FIELDS if f not in have]


def gap_checks(values, texts: dict[int, str], resp: dict, rows: list[dict]) -> tuple[dict, list[str]]:
    """Row flags keyed by (field, basis) and report flags (see module docstring)."""
    flags: dict = {k: [] for k in values}
    nums: dict[int, set[str]] = {}
    for key, val in values.items():
        for it in val.items:
            text = texts.get(it.page)
            if text is not None and it.page not in nums:
                nums[it.page] = page_numbers(text)
            if not provenance_ok(it.raw, text, nums.get(it.page)):
                flags[key].append("prov")
            elif text is not None and label_ok(it.raw, it.label, text) is False:
                flags[key].append("label")
            if it.millions is None:
                flags[key].append("unparsed")
            if it.field != "d_and_a" and _CASH_LABEL.search(it.label):
                flags[key].append("cash_line")  # e.g. 'interest paid' (a cash flow) cited as finance costs
            if it.field == "impairment_expense" and _IMP_NOT.search(it.label):
                flags[key].append("impairment_label")  # receivables / credit losses, or a reversal (sign)
            if it.field == "finance_costs" and _NET_FIN.search(it.label):
                flags[key].append("net_finance")  # a net figure where gross finance costs are defined
            if it.field == "ebit" and not ebit_label_ok(it.label):
                flags[key].append("ebit_label")  # profit before tax, segment or underlying EBIT cited as EBIT
    cur = {r["field"]: float(r["value"]) for r in rows if r["basis"] == "current" and r["value"] != ""}
    ta = cur.get("total_assets")
    for f in GAP_FIELDS:
        a, b = values.get((f, "current")), values.get((f, "comparative"))
        if a and b and a.value and b.value and (300 <= abs(a.value / b.value) <= 3000
                                                or 300 <= abs(b.value / a.value) <= 3000):
            for k in ((f, "current"), (f, "comparative")):
                flags[k].append("x1000")
        if ta and a and a.value is not None and abs(a.value) > ta * 1.001 + 0.6:
            flags[(f, "current")].append("scale")
    orig_pe = next((r["period_end"] for r in rows if r["basis"] == "current" and r["period_end"]), "")
    report = []
    if orig_pe and resp.get("period_end") and abs((_d(resp["period_end"]) - _d(orig_pe)).days) > 10:
        report.append("period")
    for fl in ("prov", "label", "unparsed", "x1000", "scale", "cash_line", "ebit_label", "impairment_label",
               "net_finance"):
        n = sum(fl in v for v in flags.values())
        if n:
            report.append(f"{fl}:{n}")
    return {k: sorted(set(v)) for k, v in flags.items()}, report


def _d(s: str):
    from datetime import date
    try:
        return date.fromisoformat(s)
    except ValueError:
        return date(1900, 1, 1)


ESCALATE = ("prov", "x1000", "scale", "period", "unresolved", "cash_line", "ebit_label")
_CASH_LABEL = re.compile(r"\bpaid\b|\bpayments?\b|\breceived\b|\breceipts?\b", re.I)
_EBIT_NOT = re.compile(r"segment|underlying|ebitda", re.I)
_IMP_NOT = re.compile(r"receivable|credit loss|doubtful|reversal|revers|write[- ]?back|recover", re.I)
_NET_FIN = re.compile(r"\bnet\b", re.I)
_PBT = re.compile(r"before (?:income )?tax", re.I)


def ebit_label_ok(label: str) -> bool:
    """An EBIT row label names operating profit / profit before interest or finance costs: not profit before tax
    alone, not segment / underlying EBIT or EBITDA, not a bare profit line."""
    lab = re.sub(r"(?:from )?continuing operations?", "", label, flags=re.I)
    if _EBIT_NOT.search(lab) or not re.search(r"\bebit\b|operat|interest|financ|funding", lab, re.I):
        return False
    if re.search(r"operat\w* (?:profit|loss|\(loss\)|profit/\(loss\))\s+before (?:income )?tax", lab, re.I):
        return False
    return not (_PBT.search(lab) and not re.search(r"interest|financ|funding|operat", lab, re.I))


def evaluate_gap(rep: Report, rec: dict, pages: list[str], rows: list[dict], targets: list[str]):
    resp = rec["response"]
    texts = {i: t for i, t in enumerate(pages, 1)}
    signs = {f: BY_NAME[f].sign for f in GAP_FIELDS}
    items = [it for it in llm.to_items(resp, texts) if it.field in GAP_FIELDS]
    values = llm.combine(items, signs)
    flags, report = gap_checks(values, texts, resp, rows)
    absent = set(resp.get("not_presented") or []) - {f for f, b in values if b == "current"}
    unresolved = [f for f in needed(targets) if (f, "current") not in values and f not in absent]
    if unresolved:
        report.append("unresolved:" + "|".join(unresolved))
    return values, flags, report, sorted(absent)


def _severity(report: list[str]) -> float:
    n = 0.0
    for fl in report:
        kind, _, rest = fl.partition(":")
        if kind == "unresolved":
            n += len(rest.split("|"))
        elif kind in ("prov", "x1000", "scale", "cash_line", "ebit_label"):
            n += int(rest or 1)
        elif kind == "period":
            n += 1
    return n


def gap_rows(rep: Report, rec: dict, values, flags, absent: list[str], where, rows: list[dict]) -> list[dict]:
    """Fact rows for the found values plus `not_presented` rows; fiscal year / period end / period aligned to the
    report's original current and comparative flow facts."""
    out = fact_rows(rep, rec, values, flags, where)
    cur = next((r for r in rows if r["basis"] == "current"), None)
    flow_fields = {f for f in BY_NAME if BY_NAME[f].statement in ("income", "cashflow")}
    cmp_ = next((r for r in rows if r["basis"] == "comparative" and r["field"] in flow_fields), None)
    model = f"llm:{rec['model']}"
    for f in absent:
        for basis in ("current", "comparative"):
            row = {"ticker": rep.ticker, "fiscal_year": "", "period_end": "", "report_date": rep.date,
                   "basis": basis, "field": f, "value": "", "currency": (rec["response"].get("currency") or "").upper(),
                   "doc_ids_id": rep.ids_id, "page": "", "method": model, "check": "not_presented"}
            if rep.period == "H1":
                row["period"] = "H1"
            out.append(row)
    for r in out:
        ref = cur if r["basis"] == "current" else cmp_
        if ref is not None:
            r["fiscal_year"], r["period_end"] = ref["fiscal_year"], ref["period_end"]
            if rep.period == "H1":
                r["period"] = ref.get("period") or "H1"
        elif r["basis"] == "comparative" and cur is not None and r["fiscal_year"] in ("", None):
            r["fiscal_year"] = int(cur["fiscal_year"]) - 1
    order = {f: i for i, f in enumerate(GAP_FIELDS)}
    out.sort(key=lambda r: (str(r["fiscal_year"]), r["basis"] != "current", order[r["field"]]))
    return out


# --- orchestration -------------------------------------------------------------------------------------------

def call_gap(rep: Report, pages: list[str], ask: Ask, tier: str, wide: bool, out_dir: Path,
             failed: list[str] | None) -> dict:
    sel = gap_pages(pages, h1=rep.period == "H1", wide=wide)
    prompt = gap_prompt(rep, {p: locate.compact(pages[p - 1])[:MAX_PAGE_CHARS] for p in sel}, failed)
    system = gap_system(rep.period)
    t0 = time.time()
    resp = ask(prompt, system, gap_schema(), tier)
    model = resp.pop("_model", tier)
    chars_in, chars_out = len(prompt) + len(system), len(json.dumps(resp, separators=(",", ":")))
    rec = {"tier": tier, "model": model, "doc_hash": doc_hash(pages), "pages_sent": sel, "failed_hint": failed or [],
           "chars_in": chars_in, "chars_out": chars_out, "est_cost": llm.estimate_cost(chars_in, chars_out, tier),
           "seconds": round(time.time() - t0, 1), "response": resp}
    path = raw_path(out_dir, rep, tier)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(rec))
    tmp.replace(path)
    return rec


def process_report(rep: Report, rows: list[dict], targets: list[str], ask: Ask | None, out_dir: Path,
                   spend: Spend) -> tuple[list[dict], list[dict]]:
    pages, where = rep.load()
    attempts = []
    for tier, wide in (("smol", False), ("default", True)):
        path = raw_path(out_dir, rep, tier)
        if tier == "default" and not path.exists() and (
                not attempts or not any(fl.split(":")[0] in ESCALATE for fl in attempts[-1][3])):
            break
        if path.exists():
            rec = json.loads(path.read_text())
        elif ask is not None and spend.can_spend():
            rec = call_gap(rep, pages, ask, tier, wide, out_dir, attempts[-1][3] if attempts else None)
            spend.add(rec["est_cost"])
        else:
            break
        attempts.append((rec, *evaluate_gap(rep, rec, pages, rows, targets)))
    if not attempts:
        return [], []
    best = min(range(len(attempts)), key=lambda i: (_severity(attempts[i][3]), -len(attempts[i][1]), -i))
    logs = [_log_row(rep, a[0], a[3], i == best) | {"period": rep.period} for i, a in enumerate(attempts)]
    rec, values, flags, _, absent = attempts[best]
    return gap_rows(rep, rec, values, flags, absent, where, rows), logs


def scope(period: str, root: Path = ROOT, tickers: list[str] | None = None) -> list[tuple[Report, list[dict], list[str]]]:
    """(report, its original fact rows, gap fields it lacks) for the reports in scope."""
    index_csv, facts, _ = TARGETS[period]
    groups = load_groups(root / "data/universe/universe.csv")
    reps = [r for r in load_index(root / index_csv, root / "data/asx/docs", groups) if r.group == "nonfin"
            and (not tickers or r.ticker in tickers)]
    cache: dict[str, dict] = {}
    out = []
    for rep in reps:
        if rep.ticker not in cache:
            cache[rep.ticker] = load_report_facts(root / facts, rep.ticker, period == "H1")
        rows = report_rows(rep, cache[rep.ticker])
        if period == "H1":
            rows = [r for r in rows if r.get("period") == "H1" or r["basis"] == "comparative"]
        targets = missing_targets(rows)
        if targets is not None:
            out.append((rep, rows, targets))
    return out


def run_gap(ask: Ask | None = None, periods: tuple[str, ...] = ("FY", "H1"), root: Path = ROOT,
            log_csv: Path | None = None, workers: int = 4, max_cost: float = 150.0,
            deadline: float | None = None, tickers: list[str] | None = None) -> dict:
    """Gap-fill every in-scope report (cached responses reused); write facts and the log. Returns a summary."""
    log_csv = log_csv or root / "data/asx/extract_log_gap.csv"
    jobs = [(p, *s) for p in periods for s in scope(p, root, tickers)]
    out_dirs = {p: root / TARGETS[p][2] for p in periods}
    spent0 = sum(json.loads(f.read_text()).get("est_cost", 0.0)
                 for d in {root / TARGETS[p][2] for p in TARGETS} for f in (d / "raw").glob("*/*.json"))
    spend = Spend(spent0, max_cost, deadline)
    facts: dict[tuple[str, str], list[dict]] = {}
    logs: dict[tuple[str, str], list[dict]] = {}
    lock = threading.Lock()
    errors = {}

    def one(job):
        period, rep, rows, targets = job
        f, lg = process_report(rep, rows, targets, ask, out_dirs[period], spend)
        with lock:
            facts.setdefault((period, rep.ticker), []).extend(f)
            logs[(period, rep.ids_id)] = lg

    with ThreadPoolExecutor(max(1, workers)) as ex:
        futs = {ex.submit(one, j): j for j in jobs}
        for fut in as_completed(futs):
            try:
                fut.result()
            except Exception as e:  # keep going; retried on the next run
                errors[f"{futs[fut][0]}:{futs[fut][1].ticker}:{futs[fut][1].ids_id}"] = repr(e)[:300]
    for period in periods:
        cols = FACT_COLUMNS + (("period",) if period == "H1" else ())
        for (p, tic), rows in sorted(facts.items()):
            if p == period and rows:
                rows.sort(key=lambda r: (str(r["fiscal_year"]), r["report_date"]))
                _write_csv(out_dirs[period] / f"{tic}.csv", cols, rows)
    old = []
    if log_csv.exists():  # rows of reports not processed in this run (other periods / tickers) are kept
        with open(log_csv, newline="") as f:
            old = [r for r in csv.DictReader(f) if (r.get("period"), r["ids_id"]) not in logs]
    new = [r for k in sorted(logs) for r in logs[k]]
    _write_csv(log_csv, GAP_LOG_COLUMNS, old + new)
    return {"reports": len(jobs), "extracted": sum(1 for v in logs.values() if v),
            "est_cost_total": round(spend.total, 2), "budget_hit": spend.total >= max_cost, "errors": errors}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--offline", action="store_true", help="rebuild gap facts/log from cached responses only")
    ap.add_argument("--tickers", nargs="*")
    a = ap.parse_args()
    if not a.offline:
        ap.error("model calls need an injected `ask`; call run_gap(ask=...) from Python or use --offline")
    print(run_gap(None, tickers=a.tickers))


if __name__ == "__main__":
    main()
