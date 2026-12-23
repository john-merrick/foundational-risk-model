"""Single source of truth for extracted fields (SPEC §4.2).

Values are millions of the reporting currency unless `unit` says otherwise. Sign: `pos` fields are stored as
positive magnitudes even when presented in brackets (expenses, payments); `signed` fields keep their sign.
`groups` limits a field to sector groups (None = all).
"""
from __future__ import annotations

from dataclasses import dataclass

GROUPS = ("nonfin", "bank", "insurer", "reit", "divfin")
FIN_GROUPS = ("bank", "insurer", "divfin")


@dataclass(frozen=True)
class Field:
    name: str
    statement: str  # income | balance | cashflow | other
    definition: str
    sign: str = "signed"  # signed | pos
    unit: str = "m"  # m (millions of currency) | m_shares
    groups: tuple[str, ...] | None = None


FIELDS: tuple[Field, ...] = (
    # Income statement (consolidated, total operations unless stated)
    Field("revenue", "income", "Top-line revenue as presented: revenue from contracts with customers / sales revenue "
          "(exclude 'other income'). Banks: total operating income. Insurers: total revenue / income.", "pos"),
    Field("other_income", "income", "Other income presented separately from revenue.", "signed"),
    Field("cost_of_sales", "income", "Cost of sales (function-of-expense presentation); blank if expenses by nature.",
          "pos", groups=("nonfin", "reit")),
    Field("materials_expense", "income", "Raw materials and consumables used / purchases incl. change in "
          "inventories (nature presentation); blank if not presented.", "pos", groups=("nonfin", "reit")),
    Field("employee_expense", "income", "Employee benefits expense.", "pos"),
    Field("d_and_a", "income", "Depreciation and amortisation expense, including right-of-use assets.", "pos"),
    Field("impairment_expense", "income", "Impairment of goodwill, intangibles, PP&E and investments recognised in "
          "profit or loss (exclude credit/loan impairment of banks).", "pos"),
    Field("ebit", "income", "Operating profit / profit before net finance costs and tax if presented as a line "
          "item; blank if not presented (it is derived later).", "signed", groups=("nonfin", "reit")),
    Field("finance_income", "income", "Finance / interest income (non-bank).", "pos", groups=("nonfin", "reit")),
    Field("finance_costs", "income", "Finance costs / interest expense, gross, incl. lease interest (non-bank).",
          "pos", groups=("nonfin", "reit")),
    Field("lease_interest", "income", "Interest on lease liabilities, if disclosed.", "pos",
          groups=("nonfin", "reit")),
    Field("fair_value_gain", "income", "Net fair-value gain/(loss) recognised in profit on investment property and "
          "financial instruments (negative = loss). Blank if not presented.", "signed",
          groups=("reit", "nonfin", "divfin")),
    Field("share_of_associates", "income", "Share of net profit of associates and joint ventures.", "signed"),
    Field("profit_before_tax", "income", "Profit before income tax.", "signed"),
    Field("income_tax_expense", "income", "Income tax expense (positive = expense, negative = benefit).", "signed"),
    Field("npat", "income", "Profit for the year (total, continuing plus discontinued).", "signed"),
    Field("npat_attributable", "income", "Profit attributable to owners/members of the parent.", "signed"),
    Field("net_interest_income", "income", "Net interest income.", "signed", groups=("bank",)),
    Field("credit_impairment_expense", "income", "Credit impairment charge on loans and advances.", "signed",
          groups=("bank",)),
    # Balance sheet (at period end)
    Field("cash", "balance", "Cash and cash equivalents.", "pos"),
    Field("receivables_current", "balance", "Trade and other receivables, current.", "pos",
          groups=("nonfin", "reit")),
    Field("inventories", "balance", "Inventories, current plus non-current.", "pos", groups=("nonfin", "reit")),
    Field("total_current_assets", "balance", "Total current assets.", "pos", groups=("nonfin", "reit")),
    Field("ppe", "balance", "Property, plant and equipment (excl. right-of-use assets if shown separately).", "pos"),
    Field("right_of_use_assets", "balance", "Right-of-use assets.", "pos"),
    Field("intangibles", "balance", "Intangible assets including goodwill.", "pos"),
    Field("investment_property", "balance", "Investment properties.", "pos", groups=("reit", "nonfin", "divfin")),
    Field("total_assets", "balance", "Total assets.", "pos"),
    Field("payables_current", "balance", "Trade and other payables, current.", "pos", groups=("nonfin", "reit")),
    Field("borrowings_current", "balance", "Interest-bearing loans and borrowings, current (excl. leases).", "pos",
          groups=("nonfin", "reit", "divfin")),
    Field("borrowings_noncurrent", "balance", "Interest-bearing loans and borrowings, non-current (excl. leases).",
          "pos", groups=("nonfin", "reit", "divfin")),
    Field("lease_liabilities_current", "balance", "Lease liabilities, current.", "pos"),
    Field("lease_liabilities_noncurrent", "balance", "Lease liabilities, non-current.", "pos"),
    Field("total_current_liabilities", "balance", "Total current liabilities.", "pos", groups=("nonfin", "reit")),
    Field("total_liabilities", "balance", "Total liabilities.", "pos"),
    Field("total_equity", "balance", "Total equity.", "signed"),
    Field("equity_attributable", "balance", "Equity attributable to owners/members of the parent.", "signed"),
    Field("retained_earnings", "balance", "Retained earnings / (accumulated losses), signed.", "signed"),
    Field("loans_advances", "balance", "Net loans and advances to customers.", "pos", groups=("bank",)),
    Field("deposits", "balance", "Deposits and other borrowings from customers.", "pos", groups=("bank",)),
    Field("shares_on_issue", "other", "Ordinary shares/units on issue at period end, millions.", "pos",
          unit="m_shares"),
    # Cash flow statement
    Field("cfo", "cashflow", "Net cash from operating activities.", "signed"),
    Field("interest_paid", "cashflow", "Interest and finance costs paid (incl. lease interest if included).", "pos"),
    Field("income_tax_paid", "cashflow", "Income taxes paid (positive = paid).", "signed"),
    Field("capex_ppe", "cashflow", "Payments for property, plant and equipment.", "pos"),
    Field("capex_intangibles", "cashflow", "Payments for intangible assets.", "pos"),
    Field("acquisitions", "cashflow", "Payments for acquisition of businesses/subsidiaries, net of cash acquired.",
          "pos"),
    Field("lease_principal_paid", "cashflow", "Repayment of lease liabilities (principal).", "pos"),
    Field("dividends_paid", "cashflow", "Dividends/distributions paid to owners of the parent.", "pos"),
    Field("equity_issued", "cashflow", "Proceeds from issue of shares/units (gross of costs if only gross shown).",
          "pos"),
    Field("debt_proceeds", "cashflow", "Proceeds from borrowings.", "pos", groups=("nonfin", "reit", "divfin")),
    Field("debt_repaid", "cashflow", "Repayment of borrowings.", "pos", groups=("nonfin", "reit", "divfin")),
)

FIELD_NAMES: tuple[str, ...] = tuple(f.name for f in FIELDS)
BY_NAME: dict[str, Field] = {f.name: f for f in FIELDS}

FACT_COLUMNS = ("ticker", "fiscal_year", "period_end", "report_date", "basis", "field", "value", "currency",
                "doc_ids_id", "page", "method", "check")

EVENT_TYPES = ("administration", "covenant", "going_concern", "capital_raise", "suspension", "delisting",
               "refinancing", "dividend_suspension")
DISTRESS_EVENTS = ("administration", "covenant", "going_concern")


def fields_for(group: str) -> tuple[Field, ...]:
    return tuple(f for f in FIELDS if f.groups is None or group in f.groups)
