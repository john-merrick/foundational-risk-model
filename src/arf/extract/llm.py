"""Prompting, response schema and unit conversion for language-model extraction of annual-report statements.

The model only transcribes: for each field it returns the value string exactly as printed, the presented scale
(units / thousands / millions / billions), the column (current year or prior-year comparative), the PDF page and a
sign flag in the field's own convention. Everything numeric (parsing brackets, scale → millions, summing lines)
happens here in code. The model is injected as `ask(prompt, system, schema, tier) -> dict` so the code runs
outside the eval kernel; `tier` is "smol" (first pass) or "default" (escalation). The callable may add a `_model`
key naming the model that answered.

Formula ids used in `method`:
- `llm:<model>`: a single printed line.
- `derived:sum_lines`: sum of several printed lines that together make up the field definition
  (e.g. goodwill + other intangibles; property + plant and equipment; current + non-current inventories).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from arf.schema import Field, fields_for

SCALES = {"u": 1e-6, "k": 1e-3, "m": 1.0, "bn": 1e3}
AUX = {"profit_discontinued": "Profit/(loss) after tax from discontinued operations, signed (used for checks only)."}
# Price assumptions (USD per million tokens) and chars-per-token, used only for cost estimates because the eval
# completion helper does not report token usage. smol = Sonnet-class, default = Opus-class list prices.
PRICES = {"smol": (3.0, 15.0), "default": (5.0, 25.0)}
CHARS_PER_TOKEN_IN = 3.5
CHARS_PER_TOKEN_OUT = 3.0

SYSTEM = """You transcribe figures from the financial statements of an ASX-listed entity's annual report.
You are given selected pages as text (pdftotext layout); each page starts with a marker `=== PAGE n ===`.

Return JSON with:
- period_end / prior_period_end: balance dates (YYYY-MM-DD) of the current and prior-year columns.
- currency: ISO code of the presentation currency of the consolidated statements (e.g. AUD, USD, NZD).
- values: one item per field and column found, with
  f: field name (list below);
  b: "cur" = the financial year this report is for; "pri" = the immediately preceding year's comparative column
     (it may be labelled restated). Ignore any older columns.
  v: the number EXACTLY as printed on the page, keeping brackets, minus signs, commas and decimals ("-" if
     printed as a dash/nil);
  s: presented scale of that number: "u" units, "k" thousands ($'000, $000), "m" millions ($m, $M, US$M),
     "bn" billions. Read it from the column header/heading. For share counts use the same codes
     (a raw count like 1,886,044,698 is "u");
  neg: true only for a refund in a 'paid' field (income tax refunded), a benefit or write-back in an
     expense field (income tax benefit, impairment write-back), or a deduction line ("Less: ...") of a field
     returned as several lines. Brackets or minus signs alone never make neg true (signs are read from v);
  p: the page number from the marker of the page where the number is printed;
  l: the row label as printed on the page (shortened to at most 40 characters; never a placeholder).

Rules:
- Use the CONSOLIDATED (group) columns only; never parent-entity, company-only, 'Bank' or trust-only columns
  when consolidated/group columns exist.
- Only transcribe numbers printed on the supplied pages. Never calculate, add up, infer, round or recall from
  memory: every v must appear verbatim on page p (it is verified automatically). If a field needs several
  printed lines, return each line as its own item (see below). If a field is not printed, omit it.
- Use the single printed line that matches a field's definition; when a printed total or subtotal matches it
  (e.g. 'Total net operating income', 'Total revenue from contracts with customers', 'Total employee benefits
  expense'), use that total. Only when no such line is printed, return the separate lines that together make
  up the definition (e.g. goodwill and other intangible assets; property and plant & equipment; current and
  non-current inventories; continuing and discontinued profit when total profit is not printed), each as its
  own item with the same f (they are summed in code). Never return both a total and its components.
- Prefer the primary statements; use notes only for fields not shown on the face of the statements
  (e.g. employee benefits expense, lease interest, borrowings split, shares on issue).
- npat is the total profit/(loss) for the year of the consolidated entity, continuing plus discontinued
  operations, before allocation to non-controlling interests (not the continuing-operations subtotal when a
  discontinued result is also presented).
- shares_on_issue is the NUMBER of ordinary shares/units on issue at the balance date (never a weighted
  average, never the dollar amount of issued capital).
- If payments for PP&E and for intangibles are one combined cash-flow line, report it as capex_ppe and omit
  capex_intangibles.
- Banks: use the bank-specific fields; do not force non-bank fields (no current/non-current split).

Fields (name [sign] statement: definition):
"""


def field_lines(fields: tuple[Field, ...]) -> str:
    out = [f"- {f.name} [{f.sign}] {f.statement}: {f.definition}" for f in fields]
    out += [f"- {k} [signed] income: {v}" for k, v in AUX.items()]
    return "\n".join(out)


def _h1(text: str, swaps: tuple[tuple[str, str], ...]) -> str:
    for a, b in swaps:
        assert a in text, a
        text = text.replace(a, b)
    return text


# Half-year (interim) reports (SPEC_v2 §5): the FY prompt with the period wording and column rules replaced.
SYSTEM_H1 = _h1(SYSTEM, (
    ("an ASX-listed entity's annual report.", "an ASX-listed entity's half-year (interim) financial report."),
    ("- period_end / prior_period_end: balance dates (YYYY-MM-DD) of the current and prior-year columns.\n",
     "- period_end: end date (YYYY-MM-DD) of the current half-year: the six months ending on that date.\n"
     "- prior_period_end: end date of the comparative column of the income statement and cash flow statement\n"
     "  (normally the same half-year one year earlier).\n"
     "- prior_balance_date: date of the comparative column of the balance sheet (normally the previous financial\n"
     "  year end; some reports show the previous half-year end instead).\n"),
    ('  b: "cur" = the financial year this report is for; "pri" = the immediately preceding year\'s comparative column\n'
     "     (it may be labelled restated). Ignore any older columns.\n",
     '  b: "cur" = the current half-year column: six months to period_end for income-statement and cash-flow\n'
     '     items, at period_end for balance-sheet items and shares on issue; "pri" = the comparative column:\n'
     "     the comparative half-year to prior_period_end for income-statement and cash-flow items, at\n"
     "     prior_balance_date for balance-sheet items and shares on issue (when the balance sheet shows both the\n"
     "     previous financial year end and the half-year one year earlier, use the previous financial year end).\n"
     "     Comparatives may be labelled restated. Ignore any other columns (full-year, second-half or rolling\n"
     "     twelve-month figures).\n"),
    ("- npat is the total profit/(loss) for the year of", "- npat is the total profit/(loss) for the half-year of"),
    ("Fields (name [sign] statement: definition):\n",
     "Field definitions say 'for the year'; for this report read 'for the half-year'.\n"
     "Fields (name [sign] statement: definition):\n"),
))


def system_prompt(group: str, period: str = "FY") -> str:
    return (SYSTEM_H1 if period == "H1" else SYSTEM) + field_lines(fields_for(group)) + \
        f"\n\nSector group of this entity: {group}.\n"


def response_schema(group: str, period: str = "FY") -> dict:
    names = [f.name for f in fields_for(group)] + list(AUX)
    item = {
        "type": "object",
        "properties": {
            "f": {"type": "string", "enum": names},
            "b": {"type": "string", "enum": ["cur", "pri"]},
            "v": {"type": "string"},
            "s": {"type": "string", "enum": list(SCALES)},
            "neg": {"type": "boolean"},
            "p": {"type": "integer"},
            "l": {"type": "string"},
        },
        "required": ["f", "b", "v", "s", "neg", "p", "l"],
    }
    dates = ["period_end", "prior_period_end"] + (["prior_balance_date"] if period == "H1" else [])
    return {
        "type": "object",
        "properties": {
            **{d: {"type": "string"} for d in dates},
            "currency": {"type": "string"},
            "values": {"type": "array", "items": item},
        },
        "required": dates + ["currency", "values"],
    }


HINTS = {
    "bs_balance": "total assets did not equal total liabilities + total equity",
    "npat_pbt_tax": "profit for the year did not equal profit before tax - income tax (+ discontinued profit)",
    "subtotal": "a component exceeded its subtotal (check columns and scale)",
    "x1000": "a value differed by ~1000x between columns or years (check the scale)",
    "cmp_diff_many": "many prior-year values differed from last year's report (check you used the right columns)",
    "missing": "core fields were not found",
    "period": "the balance date did not match the expected financial year",
    "currency": "the currency was missing",
    "prov": "some numbers were not found verbatim on the cited page",
    "label": "some numbers were cited with a label that does not match the printed row",
}


HINTS_H1 = HINTS | {
    "npat_pbt_tax": "profit for the half-year did not equal profit before tax - income tax (+ discontinued profit)",
    "cmp_diff_many": "many comparative values differed from the earlier reports for the same dates (check you used "
                     "the right columns: prior half-year for flows, prior year end for the balance sheet)",
    "period": "the half-year end did not match the expected half-year",
}


def build_prompt(ticker: str, fiscal_year: int, pages: dict[int, str], failed: list[str] | None = None,
                 period: str = "FY") -> str:
    """User prompt: document identity, optional failed-check hints (escalation), then the compacted pages."""
    if period == "H1":
        head = (f"Entity ASX code: {ticker}. This is the half-year (interim) report for the first half of the "
                f"financial year ending in {fiscal_year} (H1 FY{fiscal_year}).\n")
    else:
        head = (f"Entity ASX code: {ticker}. This is the annual report for the financial year ending in {fiscal_year} "
                f"(FY{fiscal_year}).\n")
    hints = HINTS_H1 if period == "H1" else HINTS
    if failed:
        kinds = []
        for fl in failed:
            k = fl.split(":")[0]
            h = hints.get(k)
            if h and h not in kinds:
                kinds.append(h + (f" ({fl.split(':', 1)[1]})" if ":" in fl and k in ("missing", "subtotal", "x1000")
                                  else ""))
        head += ("A previous automatic transcription of this report failed these checks: " + "; ".join(kinds) +
                 ". Read the pages carefully; transcribe exactly what is printed (do not force the checks to pass).\n")
    return head + "\n" + "\n\n".join(f"=== PAGE {p} ===\n{t}" for p, t in sorted(pages.items()))


_DASH = {"-", "–", "—", "nil", "Nil", "NIL", "−"}


def parse_number(v: str) -> float | None:
    """Parse a printed figure: brackets or leading minus = negative, commas/spaces/currency removed, dash = 0."""
    s = v.strip().replace("\u2212", "-").replace("\u2013", "-").replace("\u2014", "-")
    if s in _DASH or s in {"--"}:
        return 0.0
    neg = s.startswith("(") and s.endswith(")") or s.startswith("-")
    digits = re.sub(r"[^0-9.]", "", s)
    if not digits or digits == "." or digits.count(".") > 1:
        return None
    return -float(digits) if neg else float(digits)


_NUM_TOKEN = re.compile(r"\(?[-\u2212\u2013]?\$?\d[\d,]*(?:\.\d+)?\)?")


def norm_number(s: str) -> str:
    """Canonical digit string of a printed figure: drops brackets, signs, $, commas and spaces; strips
    insignificant leading zeros. '(1,234.0)' -> '1234.0'."""
    d = re.sub(r"[^0-9.]", "", s)
    d = d.lstrip("0") or "0"
    if d.startswith("."):
        d = "0" + d
    return d


def merge_split_digits(text: str) -> str:
    """pdftotext sometimes splits a figure with one space ('(21 3.1)', '473. 7'); join single spaces between
    digits/points (column gaps are wider)."""
    return re.sub(r"(?<=[\d.]) (?=[\d.])", "", text)


def figures(text: str) -> list[tuple[str, bool]]:
    """(canonical digits, printed negative) for every figure in `text`, including space-split figures."""
    out = []
    for t in (text, merge_split_digits(text)):
        for m in _NUM_TOKEN.finditer(t):
            tok = m.group(0)
            neg = (tok.startswith("(") and tok.endswith(")")) or tok[:1] in "-\u2212\u2013"
            out.append((norm_number(tok), neg))
    return out


def printed_sign(raw: str, page_text: str | None) -> bool | None:
    """Whether the figure is printed negative (brackets/minus) on the page: True/False when every occurrence of
    its digits agrees, else None. Recovers brackets that a transcription dropped."""
    if not page_text:
        return None
    target = norm_number(raw)
    if not re.search(r"[1-9]", target):
        return None
    signs = {neg for digits, neg in figures(page_text) if digits == target}
    return signs.pop() if len(signs) == 1 else None


_EXPENSE_LINE = re.compile(r"^\s*[A-Za-z][^\d()]*\b(?:expenses?|costs?|expenditure)\b", re.I)


def expense_convention(page_text: str | None) -> bool | None:
    """True if expense lines on the page are printed in brackets, False if printed plain, None if unclear.
    Uses lines whose label names an expense/cost (excluding tax lines) and their first figure that is bracketed
    or has a comma, a decimal or three or more digits (skipping note references)."""
    if not page_text:
        return None
    br = plain = 0
    for ln in page_text.splitlines():
        if not _EXPENSE_LINE.match(ln) or re.search(r"\btax", ln, re.I):
            continue
        for m in _NUM_TOKEN.finditer(ln):
            tok = m.group(0)
            if tok.startswith("(") and tok.endswith(")"):
                br += 1
                break
            if "," in tok or len(re.sub(r"\D", "", tok)) >= 3:
                plain += 1
                break
    if br >= 2 and br >= 2 * plain:
        return True
    if plain >= 2 and plain >= 2 * br:
        return False
    return None


# How a signed field's sign is set (pos fields are magnitudes). The printed sign is read from the page.
# printed: brackets/minus = negative (losses, outflows, accumulated losses, deficiencies).
# paid:    positive = paid; a bracketed print (outflow) is a payment; a plain print is a refund only if the model
#          flags it and the label says refund/received.
# expense: positive = expense; decided from the row label (expense / benefit words) with the printed sign and the
#          page's expense convention (see _expense_is_negative).
SIGN_RULE = {"income_tax_paid": "paid", "income_tax_expense": "expense", "credit_impairment_expense": "expense"}
_REFUND = re.compile(r"refund|received|recover", re.I)


@dataclass
class Item:
    """One printed line returned by the model."""
    field: str
    basis: str  # current | comparative
    raw: str
    scale: str
    neg: bool
    page: int
    label: str
    millions: float | None = None  # magnitude in millions
    printed_neg: bool = False
    expense_brackets: bool | None = None  # page convention, see expense_convention


@dataclass
class Value:
    """A field value for one basis: one or more printed lines summed, in millions (or millions of shares)."""
    field: str
    basis: str
    value: float | None
    items: list[Item] = field(default_factory=list)

    @property
    def page(self) -> int | None:
        return self.items[0].page if self.items else None


def to_items(resp: dict, pages: dict[int, str] | None = None) -> list[Item]:
    """Model items -> Items with magnitudes in millions; printed sign and expense convention from page text."""
    pages = pages or {}
    conv: dict[int, bool | None] = {}
    out = []
    for it in resp.get("values", []):
        basis = {"cur": "current", "pri": "comparative"}.get(it.get("b"))
        if basis is None or it.get("s") not in SCALES:
            continue
        item = Item(it["f"], basis, str(it.get("v", "")), it["s"], bool(it.get("neg")), int(it.get("p") or 0),
                    str(it.get("l", ""))[:60])
        num = parse_number(item.raw)
        if num is not None:
            item.millions = abs(num) * SCALES[item.scale]
            page_neg = printed_sign(item.raw, pages.get(item.page))
            item.printed_neg = page_neg if page_neg is not None else num < 0
        if SIGN_RULE.get(item.field) == "expense":
            if item.page not in conv:
                conv[item.page] = expense_convention(pages.get(item.page))
            item.expense_brackets = conv[item.page]
        out.append(item)
    return out


_EXP_WORD = re.compile(r"expense|charge|provision for|cost", re.I)
_BEN_WORD = re.compile(r"benefit|credit|write[- ]?back|release|recover|reversal", re.I)


def _expense_is_negative(it: Item) -> bool:
    """Sign of an expense-type signed field (positive = expense) from the row label and printed sign.

    - label names both ("benefit/(expense)"): the bracketed word says what a bracketed print means;
    - label names only an expense: a plain print is an expense; a bracketed print is an expense unless the page
      prints expenses plain (then it is a benefit);
    - label names only a benefit/write-back: a plain print is a benefit; a bracketed print is an expense only on
      a page that prints expenses in brackets;
    - neutral label ("Income tax", "Taxation"): the page convention, else the model's flag."""
    lab = it.label
    exp, ben = _EXP_WORD.search(lab), _BEN_WORD.search(lab)
    if exp and ben:
        bracketed_is_expense = bool(re.search(r"\([a-z ]*(?:expense|charge|cost|provision)", lab, re.I))
        return it.printed_neg != bracketed_is_expense
    if exp:
        return it.printed_neg and it.expense_brackets is False
    if ben:
        return not (it.printed_neg and it.expense_brackets is True)
    if it.expense_brackets is None:
        return it.neg
    return it.printed_neg != it.expense_brackets


def signed_value(it: Item, sign: str) -> float | None:
    """Value of one line in the field's sign convention (see SIGN_RULE)."""
    if it.millions is None:
        return None
    if sign == "pos":
        return it.millions
    rule = SIGN_RULE.get(it.field, "printed")
    if rule == "paid":
        neg = (not it.printed_neg) and it.neg and bool(_REFUND.search(it.label))
    elif rule == "expense":
        neg = _expense_is_negative(it)
    else:
        neg = it.printed_neg
    return -it.millions if neg else it.millions


def combine(items: list[Item], signs: dict[str, str]) -> dict[tuple[str, str], Value]:
    """Group items per (field, basis) and sum into millions with the schema sign convention.

    Signed fields follow SIGN_RULE. A pos field built from several lines treats the lines printed with the
    minority sign as deductions ("Less: ..."); on a tie the model's flag marks deductions. Duplicate identical
    lines (same page and printed string) are counted once."""
    groups: dict[tuple[str, str], list[Item]] = {}
    for it in items:
        lst = groups.setdefault((it.field, it.basis), [])
        if not any(o.raw == it.raw and o.page == it.page for o in lst):
            lst.append(it)
    out = {}
    for key, lst in groups.items():
        sign = signs.get(key[0], "signed")
        vals = [signed_value(it, sign) for it in lst]
        if sign == "pos" and len(lst) > 1:
            n_neg = sum(it.printed_neg for it in lst)
            if n_neg * 2 == len(lst):
                ded = [it.neg and not all(o.neg for o in lst) for it in lst]
            else:
                minority = n_neg * 2 < len(lst)
                ded = [it.printed_neg == minority for it in lst]
            vals = [None if v is None else (-v if d else v) for v, d in zip(vals, ded)]
        total = None if any(v is None for v in vals) else sum(vals)
        out[key] = Value(key[0], key[1], total, lst)
    return out


def estimate_cost(chars_in: int, chars_out: int, tier: str) -> float:
    p_in, p_out = PRICES[tier]
    return chars_in / CHARS_PER_TOKEN_IN * p_in / 1e6 + chars_out / CHARS_PER_TOKEN_OUT * p_out / 1e6
