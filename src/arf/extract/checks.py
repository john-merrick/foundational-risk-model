"""Validation of one extracted report (SPEC §4.2 `check` column).

Row flags (attached to the field/basis they concern):
- `prov`: the printed value string was not found on the cited page text (after normalising brackets, commas,
  currency signs and spaces).
- `bs_balance`: total assets differ from total liabilities + total equity by more than 1%.
- `npat_pbt_tax`: profit for the year differs from profit before tax − income tax (+ discontinued profit) by
  more than 2%.
- `subtotal`: a component exceeds its subtotal (e.g. current assets > total assets, cash > current assets).
- `x1000`: the value differs from the other column / the adjacent year by a factor of ~1000 (scale error).
- `label`: the value is printed on the page but no word of the cited row label appears near it.
- `cmp_diff`: a comparative value differs by more than 1% from the current value in the report for that balance
  date (restatement or extraction error; kept, never overwritten). Report flag `cmp_diff_many` (escalates) when
  more than 40% of compared fields differ by more than 5%.
Report flags: `missing:<field>` for core fields absent from the current year, `period` when the balance date does
not fall in the expected fiscal year, `currency` when the reporting currency is missing.

Half-year reports (`period="H1"`, SPEC_v2 §5): the same balance-sheet, profit, subtotal and scale checks on both
columns; comparatives are compared like with like (flows with the prior half-year report, year-end balances with
the annual report for that date); `period` when the half-year end is not ~6 months before a year end in the
fiscal year (or differs from the half-year end read from the document at selection).
"""
from __future__ import annotations

import re
from datetime import date, timedelta

from arf.extract.llm import Value, figures, norm_number

CORE = {
    "nonfin": ("total_assets", "total_liabilities", "total_equity", "npat", "profit_before_tax", "cash", "cfo"),
    "reit": ("total_assets", "total_liabilities", "total_equity", "npat", "cash", "cfo"),
    "bank": ("total_assets", "total_liabilities", "total_equity", "npat", "profit_before_tax", "deposits",
             "loans_advances"),
    "insurer": ("total_assets", "total_liabilities", "total_equity", "npat", "profit_before_tax"),
    "divfin": ("total_assets", "total_liabilities", "total_equity", "npat", "profit_before_tax"),
}
# (component, subtotal) pairs; component must not exceed subtotal.
SUBTOTALS = (
    ("total_current_assets", "total_assets"), ("total_current_liabilities", "total_liabilities"),
    ("cash", "total_current_assets"), ("receivables_current", "total_current_assets"),
    ("borrowings_current", "total_current_liabilities"), ("payables_current", "total_current_liabilities"),
    ("lease_liabilities_current", "total_current_liabilities"),
    ("cash", "total_assets"), ("ppe", "total_assets"), ("right_of_use_assets", "total_assets"),
    ("intangibles", "total_assets"), ("investment_property", "total_assets"), ("inventories", "total_assets"),
    ("loans_advances", "total_assets"), ("borrowings_noncurrent", "total_liabilities"),
    ("lease_liabilities_noncurrent", "total_liabilities"), ("deposits", "total_liabilities"),
    ("equity_attributable", "total_assets"), ("total_liabilities", "total_assets_x2"),
)
SCALE_FIELDS = ("total_assets", "total_liabilities", "total_equity", "revenue", "cash", "npat", "cfo",
                "shares_on_issue", "ppe", "intangibles")

def page_numbers(text: str) -> set[str]:
    """All figures on a page in canonical form, including figures split by a single space."""
    return {d for d, _ in figures(text)}


_STOP = {"total", "from", "with", "and", "the", "for", "other", "year", "period", "net", "of", "to", "in", "on",
         "less", "plus", "after", "before", "continuing", "operations", "group", "consolidated", "attributable"}


def _words(s: str) -> set[str]:
    return {w for w in re.findall(r"[a-z]{4,}", s.lower()) if w not in _STOP}


def label_ok(raw: str, label: str, page_text: str) -> bool | None:
    """Does the cited row label match the text near a line printing the value? None if not decidable."""
    target = norm_number(raw)
    want = _words(label)
    if not want or not re.search(r"[1-9]", target):
        return None
    lines = page_text.splitlines()
    hits = [i for i, ln in enumerate(lines) if target in {d for d, _ in figures(ln)}]
    if not hits:
        return None
    for i in hits:
        window = " ".join(lines[max(0, i - 3): i + 3])
        have = _words(window) | {w[:-1] for w in _words(window) if w.endswith("s")}
        if want & have or {w[:-1] for w in want if w.endswith("s")} & have:
            return True
    return False


def provenance_ok(raw: str, page_text: str | None, numbers: set[str] | None = None) -> bool:
    if page_text is None:
        return False
    if raw.strip() in {"-", "–", "—", "nil", "Nil", "NIL", "−", "--"}:
        return True
    target = norm_number(raw)
    if not re.search(r"\d", target):
        return False
    nums = numbers if numbers is not None else page_numbers(page_text)
    return target in nums


def _close(a: float, b: float, rel: float, absolute: float = 0.6) -> bool:
    return abs(a - b) <= max(rel * max(abs(a), abs(b)), absolute)


def check_report(values: dict[tuple[str, str], Value], pages: dict[int, str], group: str, fiscal_year: int,
                 period_end: str | None, currency: str | None,
                 prev_current: dict[str, float] | None = None, period: str = "FY",
                 expected_end: str | None = None) -> tuple[dict[tuple[str, str], list[str]], list[str]]:
    """Run all checks. Returns (row flags keyed by (field, basis), report-level flags).

    `prev_current`: field -> current-basis value (millions) from the previous fiscal year's report, if any; for a
    half-year report (`period="H1"`) the caller supplies, per field, the value reported earlier for the date of
    this report's comparative (prior half-year report for flows, annual report for year-end balances).
    `period="H1"`: the half-year end must lie ~6 months before a year end in `fiscal_year` and, when
    `expected_end` (half-year end read from the document text at selection) is given, within 10 days of it."""
    flags: dict[tuple[str, str], list[str]] = {k: [] for k in values}
    report: list[str] = []
    nums_cache: dict[int, set[str]] = {}

    def add(key, flag):
        if key in flags and flag not in flags[key]:
            flags[key].append(flag)

    for key, val in values.items():
        for it in val.items:
            text = pages.get(it.page)
            if text is not None and it.page not in nums_cache:
                nums_cache[it.page] = page_numbers(text)
            if not provenance_ok(it.raw, text, nums_cache.get(it.page)):
                add(key, "prov")
            elif text is not None and label_ok(it.raw, it.label, text) is False:
                add(key, "label")
            if it.millions is None:
                add(key, "unparsed")

    def g(f, b):
        v = values.get((f, b))
        return v.value if v is not None else None

    for b in ("current", "comparative"):
        ta, tl, te = g("total_assets", b), g("total_liabilities", b), g("total_equity", b)
        if None not in (ta, tl, te) and not _close(ta, tl + te, 0.01):
            for f in ("total_assets", "total_liabilities", "total_equity"):
                add((f, b), "bs_balance")
            report.append(f"bs_balance:{b}")
        npat, pbt, tax = g("npat", b), g("profit_before_tax", b), g("income_tax_expense", b)
        disc = g("profit_discontinued", b) or 0.0
        if None not in (npat, pbt, tax) and not _close(npat, pbt - tax + disc, 0.02):
            for f in ("npat", "profit_before_tax", "income_tax_expense"):
                add((f, b), "npat_pbt_tax")
            report.append(f"npat_pbt_tax:{b}")
        for comp, sub in SUBTOTALS:
            c = g(comp, b)
            s = g(sub, b) if sub != "total_assets_x2" else (None if g("total_assets", b) is None
                                                            else 2 * g("total_assets", b))
            if c is not None and s is not None and c > s * 1.001 + 0.6:
                add((comp, b), "subtotal")
                report.append(f"subtotal:{comp}:{b}")

    def scale_jump(a: float | None, b: float | None) -> bool:
        if not a or not b:
            return False
        r = abs(a / b)
        return 300 <= r <= 3000 or 1 / 3000 <= r <= 1 / 300

    for f in SCALE_FIELDS:
        if scale_jump(g(f, "current"), g(f, "comparative")):
            add((f, "current"), "x1000")
            add((f, "comparative"), "x1000")
            report.append(f"x1000:{f}")
        if prev_current and scale_jump(g(f, "current"), prev_current.get(f)):
            add((f, "current"), "x1000")
            report.append(f"x1000_yoy:{f}")

    if prev_current:
        n = big = 0
        for (f, b), val in values.items():
            if b != "comparative" or val.value is None or f not in prev_current or f in ("profit_discontinued",):
                continue
            n += 1
            if not _close(val.value, prev_current[f], 0.01):
                add((f, b), "cmp_diff")
                big += not _close(val.value, prev_current[f], 0.05)
        # restatements move some lines a little; a wrong column or document moves most lines a lot
        if n >= 5 and big / n > 0.4:
            report.append(f"cmp_diff_many:{big}/{n}")

    for f in CORE.get(group, CORE["nonfin"]):
        if (f, "current") not in values or values[(f, "current")].value is None:
            report.append(f"missing:{f}")
    if not period_end or not re.match(r"\d{4}-\d\d-\d\d$", period_end):
        report.append("period")
    elif period == "H1":
        if not _h1_period_ok(period_end, fiscal_year, expected_end):
            report.append("period")
    else:
        y, m = int(period_end[:4]), int(period_end[5:7])
        if not (y == fiscal_year or (y == fiscal_year + 1 and m == 1 and int(period_end[8:10]) <= 7)):
            report.append("period")
    if not currency or not re.fullmatch(r"[A-Z]{3}", currency):
        report.append("currency")
    for fl in ("prov", "label"):
        n = sum(1 for v in flags.values() if fl in v)
        if n:
            report.append(f"{fl}:{n}")
    return flags, report


def _h1_period_ok(period_end: str, fiscal_year: int, expected_end: str | None) -> bool:
    try:
        pe = date.fromisoformat(period_end)
    except ValueError:
        return False
    fe = pe + timedelta(days=182)
    if (fe.year - 1 if (fe.month == 1 and fe.day <= 7) else fe.year) != fiscal_year:
        return False
    if expected_end:
        return abs((pe - date.fromisoformat(expected_end)).days) <= 10
    return True


# `label` is informational (pdftotext often separates labels from figures), so it does not trigger escalation.
ESCALATE = ("bs_balance", "npat_pbt_tax", "subtotal", "x1000", "cmp_diff_many", "missing", "period", "currency",
            "prov")


def needs_escalation(report_flags: list[str], ignore: tuple[str, ...] = ()) -> bool:
    return any(fl.split(":")[0] in ESCALATE and fl.split(":")[0] not in ignore for fl in report_flags)
