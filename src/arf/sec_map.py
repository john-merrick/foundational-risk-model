"""SEC → SPEC mappings: SIC code → sector group, and XBRL tag → `arf.schema.FIELDS` precedence lists.

SIC → group (EDGAR "Standard Industrial Classification" list, https://www.sec.gov/search-filings/standard-industrial-classification-sic-code-list):

| SIC                                   | group      | note                                                      |
|---------------------------------------|------------|-----------------------------------------------------------|
| 6189, 6722, 6726, 6770                | excluded   | asset-backed issuers, open/closed-end funds & UITs, SPACs |
| 6221                                  | excluded   | commodity contract dealers: on EDGAR mostly commodity pools/ETFs |
| missing / blank SIC                   | excluded   | trusts and funds without an assigned industry             |
| 6021, 6022, 6029, 6035, 6036          | bank       | commercial banks and savings institutions (deposit takers) |
| 6300–6411 (63xx, 64xx)                | insurer    | life, health (incl. 6324 managed care), P&C, surety, title insurers; insurance brokers (GICS puts brokers in Insurance) |
| 6798                                  | reit       | real estate investment trusts                             |
| 6500–6599, 6792, 6794, 6795           | nonfin     | real estate operators/developers, royalty owners: GICS treats these as non-financial operating businesses |
| other 6000–6799                       | divfin     | credit agencies, brokers, asset managers, payments (6099), holding/investment offices |
| everything else                       | nonfin     |                                                           |

EDGAR `entityType` is not used: foreign private issuers are "other" and insurers with registered annuity products
are "investment", both in scope.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import cache

EXCLUDED_SIC = frozenset({6189, 6221, 6722, 6726, 6770})
BANK_SIC = frozenset({6021, 6022, 6029, 6035, 6036})
REIT_SIC = frozenset({6798})
NONFIN_IN_FINANCE_RANGE = frozenset({6792, 6794, 6795})


def sic_group(sic: str | int | None) -> str | None:
    """SPEC sector group for an EDGAR SIC code, or None if the company is out of scope (see module table)."""
    if sic in (None, ""):
        return None
    try:
        s = int(sic)
    except (TypeError, ValueError):
        return None
    if s in EXCLUDED_SIC:
        return None
    if s in BANK_SIC:
        return "bank"
    if 6300 <= s <= 6411:
        return "insurer"
    if s in REIT_SIC:
        return "reit"
    if 6500 <= s <= 6599 or s in NONFIN_IN_FINANCE_RANGE:
        return "nonfin"
    if 6000 <= s <= 6799:
        return "divfin"
    return "nonfin"


# ------------------------------------------------------------------------------------------ tag maps
#
# A field's candidates are tried in order for each filing (accession) and period; the first candidate that yields
# a value wins. A candidate is a tag name (str), a `Sum` (components added, e.g. current portion of long-term debt
# plus short-term borrowings; a component a filer does not tag is treated as not on the statement) or a `Diff`
# (a − b, both required). The tags used are recorded in `method` as `xbrl:<tag>` or `xbrl:<a>+<b>` / `xbrl:<a>-<b>`.
# Payment and expense tags are positive in XBRL, matching the `pos` sign convention; values are kept as filed.



@dataclass(frozen=True)
class Sum:
    """Sum of tags; at least `min_present` of them (and the first, if `require_first`) must be reported."""

    tags: tuple[str, ...]
    min_present: int = 1
    require_first: bool = False


@dataclass(frozen=True)
class Diff:
    """a − b; both must be reported."""

    a: str
    b: str


Candidate = str | Sum | Diff

GAAP: dict[str, tuple[Candidate, ...]] = {
    # Income statement
    "revenue": ("Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax",
                "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueNet", "SalesRevenueGoodsNet",
                "SalesRevenueServicesNet", "RegulatedAndUnregulatedOperatingRevenue", "RealEstateRevenueNet",
                "OperatingLeasesIncomeStatementLeaseRevenue", "OilAndGasRevenue", "ElectricUtilityRevenue",
                "HealthCareOrganizationRevenue", "RegulatedOperatingRevenue", "ContractsRevenue",
                "OilAndGasSalesRevenue", "RevenueMineralSales"),
    "other_income": ("OtherNonoperatingIncomeExpense", "OtherOperatingIncomeExpenseNet", "OtherIncome",
                     "NonoperatingIncomeExpense"),
    "cost_of_sales": ("CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold", "CostOfServices",
                      "CostOfGoodsAndServicesSoldExcludingDepreciationDepletionAndAmortization"),
    "materials_expense": (),  # US GAAP presents expenses by function; no raw-materials-used line item
    "employee_expense": ("LaborAndRelatedExpense", "SalariesAndWages", "SalariesWagesAndOfficersCompensation",
                         "EmployeeBenefitsAndShareBasedCompensation"),
    # Cash-flow-statement totals first: some filers (e.g. Apple FY2011–12) use DepreciationAndAmortization for the
    # PP&E-only note figure alongside a cash-flow total tagged DepreciationAmortizationAndAccretionNet.
    "d_and_a": ("DepreciationDepletionAndAmortization", "DepreciationAmortizationAndAccretionNet",
                "DepreciationAndAmortization", Sum(("Depreciation", "AmortizationOfIntangibleAssets"))),
    "impairment_expense": ("AssetImpairmentCharges", "GoodwillAndIntangibleAssetImpairment",
                           Sum(("GoodwillImpairmentLoss", "ImpairmentOfLongLivedAssetsHeldForUse",
                                "ImpairmentOfIntangibleAssetsExcludingGoodwill",
                                "ImpairmentOfIntangibleAssetsIndefinitelivedExcludingGoodwill",
                                "ImpairmentOfIntangibleAssetsFinitelived", "ImpairmentOfRealEstate"))),
    "ebit": ("OperatingIncomeLoss",),
    "finance_income": ("InvestmentIncomeInterest", "InvestmentIncomeInterestAndDividend", "InterestAndOtherIncome"),
    "finance_costs": ("InterestExpense", "InterestExpenseNonoperating", "InterestAndDebtExpense",
                      "InterestExpenseDebt"),
    "lease_interest": ("FinanceLeaseInterestExpense",),  # US operating-lease cost is not split into interest
    "share_of_associates": ("IncomeLossFromEquityMethodInvestments",),
    "profit_before_tax": ("IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
                          "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments",
                          # tax-note split; a filer without foreign operations tags only the domestic part
                          Sum(("IncomeLossFromContinuingOperationsBeforeIncomeTaxesDomestic",
                               "IncomeLossFromContinuingOperationsBeforeIncomeTaxesForeign"))),
    "income_tax_expense": ("IncomeTaxExpenseBenefit",),
    # NetIncomeLoss is attributable to the parent; it equals total profit when there is no non-controlling interest.
    "npat": ("ProfitLoss", "NetIncomeLoss"),
    "npat_attributable": ("NetIncomeLoss",),
    "net_interest_income": ("InterestIncomeExpenseNet",),
    "credit_impairment_expense": ("ProvisionForLoanLeaseAndOtherLosses", "ProvisionForLoanAndLeaseLosses",
                                  "ProvisionForLoanLossesExpensed",
                                  "FinancingReceivableExcludingAccruedInterestCreditLossExpenseReversal"),
    # Balance sheet
    "cash": ("CashAndCashEquivalentsAtCarryingValue", "Cash", "CashAndDueFromBanks",
             "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"),
    "receivables_current": ("AccountsReceivableNetCurrent", "ReceivablesNetCurrent",
                            "AccountsNotesAndLoansReceivableNetCurrent", "AccountsAndOtherReceivablesNetCurrent"),
    "inventories": (Sum(("InventoryNet", "InventoryNoncurrent")), "RetailRelatedInventoryMerchandise"),
    "total_current_assets": ("AssetsCurrent",),
    "ppe": ("PropertyPlantAndEquipmentNet", "PublicUtilitiesPropertyPlantAndEquipmentNet",
            "PropertyPlantAndEquipmentAndFinanceLeaseRightOfUseAssetAfterAccumulatedDepreciationAndAmortization"),
    "right_of_use_assets": (Sum(("OperatingLeaseRightOfUseAsset", "FinanceLeaseRightOfUseAsset")),),
    "intangibles": ("IntangibleAssetsNetIncludingGoodwill",
                    Sum(("Goodwill", "IntangibleAssetsNetExcludingGoodwill"), min_present=2),
                    Sum(("Goodwill", "FiniteLivedIntangibleAssetsNet", "IndefiniteLivedIntangibleAssetsExcludingGoodwill",
                         "IntangibleAssetsNetExcludingGoodwill"))),
    "investment_property": ("RealEstateInvestmentPropertyNet",),
    "total_assets": ("Assets",),
    "payables_current": ("AccountsPayableCurrent", "AccountsPayableAndAccruedLiabilitiesCurrent",
                         "AccountsPayableTradeCurrent"),
    "borrowings_current": ("DebtCurrent", Sum(("LongTermDebtCurrent", "ShortTermBorrowings")),
                           "LongTermDebtAndCapitalLeaseObligationsCurrent", "NotesPayableCurrent",
                           "LinesOfCreditCurrent", "ConvertibleNotesPayableCurrent"),
    "borrowings_noncurrent": ("LongTermDebtNoncurrent", "LongTermDebtAndCapitalLeaseObligations",
                              "LongTermNotesPayable", "SeniorLongTermNotes", "LongTermLineOfCredit",
                              "ConvertibleLongTermNotesPayable", "OtherLongTermDebtNoncurrent",
                              Diff("LongTermDebt", "LongTermDebtCurrent")),
    "lease_liabilities_current": (Sum(("OperatingLeaseLiabilityCurrent", "FinanceLeaseLiabilityCurrent")),
                                  "CapitalLeaseObligationsCurrent"),
    "lease_liabilities_noncurrent": (Sum(("OperatingLeaseLiabilityNoncurrent", "FinanceLeaseLiabilityNoncurrent")),
                                     "CapitalLeaseObligationsNoncurrent"),
    "total_current_liabilities": ("LiabilitiesCurrent",),
    # Many US balance sheets have no total-liabilities line; derive it from the balance-sheet total (temporary /
    # mezzanine equity then counts as a liability).
    "total_liabilities": ("Liabilities",
                          Diff("LiabilitiesAndStockholdersEquity",
                               "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"),
                          Diff("LiabilitiesAndStockholdersEquity", "StockholdersEquity")),
    "total_equity": ("StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest", "StockholdersEquity"),
    "equity_attributable": ("StockholdersEquity",),
    "retained_earnings": ("RetainedEarningsAccumulatedDeficit",),
    "loans_advances": ("LoansAndLeasesReceivableNetReportedAmount",
                       "FinancingReceivableExcludingAccruedInterestAfterAllowanceForCreditLoss",
                       "LoansReceivableNet"),
    "deposits": ("Deposits",),
    "shares_on_issue": ("CommonStockSharesOutstanding", "CommonStockSharesIssued"),
    # Cash flow statement
    "cfo": ("NetCashProvidedByUsedInOperatingActivities", "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"),
    "interest_paid": ("InterestPaidNet", "InterestPaid"),
    "income_tax_paid": ("IncomeTaxesPaidNet", "IncomeTaxesPaid"),
    "capex_ppe": ("PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets",
                  "PaymentsForCapitalImprovements", "PaymentsToAcquireOtherPropertyPlantAndEquipment"),
    "capex_intangibles": ("PaymentsToAcquireIntangibleAssets", "PaymentsForSoftware", "PaymentsToDevelopSoftware",
                          "PaymentsToAcquireSoftware"),
    "acquisitions": ("PaymentsToAcquireBusinessesNetOfCashAcquired", "PaymentsToAcquireBusinessesAndInterestInAffiliates"),
    "lease_principal_paid": ("FinanceLeasePrincipalPayments", "RepaymentsOfLongTermCapitalLeaseObligations"),
    "dividends_paid": ("PaymentsOfDividendsCommonStock", "PaymentsOfDividends", "PaymentsOfOrdinaryDividends"),
    "equity_issued": ("ProceedsFromIssuanceOfCommonStock", "ProceedsFromIssuanceOrSaleOfEquity",
                      "ProceedsFromIssuanceOfCommonLimitedPartnersUnits"),
    # Debt flows: a total tag; else the long-term aggregate plus revolver and short-term lines; else the sum of the
    # instrument-level cash-flow lines the filer used.
    "debt_proceeds": ("ProceedsFromIssuanceOfDebt", "ProceedsFromDebtNetOfIssuanceCosts",
                      Sum(("ProceedsFromIssuanceOfLongTermDebt", "ProceedsFromLinesOfCredit", "ProceedsFromShortTermDebt"),
                          require_first=True),
                      Sum(("ProceedsFromIssuanceOfSeniorLongTermDebt", "ProceedsFromIssuanceOfUnsecuredDebt",
                           "ProceedsFromIssuanceOfSecuredDebt", "ProceedsFromIssuanceOfSubordinatedLongTermDebt",
                           "ProceedsFromConvertibleDebt", "ProceedsFromNotesPayable", "ProceedsFromBankDebt",
                           "ProceedsFromLinesOfCredit", "ProceedsFromShortTermDebt"))),
    "debt_repaid": ("RepaymentsOfDebt",
                    Sum(("RepaymentsOfLongTermDebt", "RepaymentsOfLinesOfCredit", "RepaymentsOfShortTermDebt"),
                        require_first=True),
                    Sum(("RepaymentsOfSeniorDebt", "RepaymentsOfUnsecuredDebt", "RepaymentsOfSecuredDebt",
                         "RepaymentsOfSubordinatedDebt", "RepaymentsOfConvertibleDebt", "RepaymentsOfNotesPayable",
                         "RepaymentsOfBankDebt", "RepaymentsOfLinesOfCredit", "RepaymentsOfShortTermDebt"))),
}

# Banks: "revenue" is total operating income (net interest income + non-interest income), as on ASX bank accounts.
GAAP_BANK: dict[str, tuple[Candidate, ...]] = {
    "revenue": ("RevenuesNetOfInterestExpense",
                Sum(("InterestIncomeExpenseNet", "NoninterestIncome"), min_present=2), "Revenues"),
    "other_income": ("NoninterestIncome",),
}

IFRS: dict[str, tuple[Candidate, ...]] = {
    "revenue": ("Revenue", "RevenueFromContractsWithCustomers"),
    "other_income": ("OtherIncome",),
    "cost_of_sales": ("CostOfSales",),
    "materials_expense": ("RawMaterialsAndConsumablesUsed",),
    "employee_expense": ("EmployeeBenefitsExpense",),
    "d_and_a": ("DepreciationAndAmortisationExpense", Sum(("DepreciationExpense", "AmortisationExpense")),
                "AdjustmentsForDepreciationAndAmortisationExpense",
                Sum(("AdjustmentsForDepreciationExpense", "AdjustmentsForAmortisationExpense"))),
    "impairment_expense": (Sum(("ImpairmentLossRecognisedInProfitOrLossGoodwill",
                                "ImpairmentLossRecognisedInProfitOrLossPropertyPlantAndEquipment",
                                "ImpairmentLossRecognisedInProfitOrLossIntangibleAssetsOtherThanGoodwill")),),
    "ebit": ("ProfitLossFromOperatingActivities",),
    "finance_income": ("FinanceIncome",),
    "finance_costs": ("FinanceCosts",),
    "lease_interest": ("InterestExpenseOnLeaseLiabilities",),
    "share_of_associates": ("ShareOfProfitLossOfAssociatesAndJointVenturesAccountedForUsingEquityMethod",),
    "profit_before_tax": ("ProfitLossBeforeTax",),
    "income_tax_expense": ("IncomeTaxExpenseContinuingOperations",),
    "npat": ("ProfitLoss",),
    "npat_attributable": ("ProfitLossAttributableToOwnersOfParent",),
    "net_interest_income": ("InterestRevenueExpense",),
    "credit_impairment_expense": ("ImpairmentLossImpairmentGainAndReversalOfImpairmentLossDeterminedInAccordanceWithIFRS9",
                                  "AdjustmentsForImpairmentLossReversalOfImpairmentLossRecognisedInProfitOrLossLoansAndAdvances"),
    "cash": ("CashAndCashEquivalents",),
    "receivables_current": ("TradeAndOtherCurrentReceivables", "CurrentTradeReceivables"),
    "inventories": ("Inventories",),
    "total_current_assets": ("CurrentAssets",),
    "ppe": ("PropertyPlantAndEquipment",),
    "right_of_use_assets": ("RightofuseAssets",),
    "intangibles": ("IntangibleAssetsAndGoodwill", Sum(("Goodwill", "IntangibleAssetsOtherThanGoodwill"))),
    "investment_property": ("InvestmentProperty",),
    "total_assets": ("Assets",),
    "payables_current": ("TradeAndOtherCurrentPayables", "TradeAndOtherCurrentPayablesToTradeSuppliers"),
    "borrowings_current": ("CurrentBorrowingsAndCurrentPortionOfNoncurrentBorrowings",
                           Sum(("ShorttermBorrowings", "CurrentPortionOfLongtermBorrowings"))),
    # Filers use LongtermBorrowings for the non-current line: e.g. Suncor 2025 20-F/40-F 9,014 + current 973 =
    # Borrowings 9,987; Ericsson 2025 29,165 + 3,538 = 32,703.
    "borrowings_noncurrent": ("NoncurrentPortionOfNoncurrentBorrowings", "LongtermBorrowings",
                              Diff("Borrowings", "CurrentBorrowingsAndCurrentPortionOfNoncurrentBorrowings")),
    "lease_liabilities_current": ("CurrentLeaseLiabilities",),
    "lease_liabilities_noncurrent": ("NoncurrentLeaseLiabilities",),
    "total_current_liabilities": ("CurrentLiabilities",),
    "total_liabilities": ("Liabilities", Diff("EquityAndLiabilities", "Equity")),
    "total_equity": ("Equity",),
    "equity_attributable": ("EquityAttributableToOwnersOfParent",),
    "retained_earnings": ("RetainedEarnings",),
    "loans_advances": ("LoansAndAdvancesToCustomers",),
    "deposits": ("DepositsFromCustomers",),
    "shares_on_issue": ("NumberOfSharesOutstanding", "NumberOfSharesIssued"),
    "cfo": ("CashFlowsFromUsedInOperatingActivities",),
    "interest_paid": (Sum(("InterestPaidClassifiedAsOperatingActivities", "InterestPaidClassifiedAsFinancingActivities")),),
    "income_tax_paid": ("IncomeTaxesPaidRefundClassifiedAsOperatingActivities",),
    "capex_ppe": ("PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities",),
    "capex_intangibles": ("PurchaseOfIntangibleAssetsClassifiedAsInvestingActivities",),
    "acquisitions": ("CashFlowsUsedInObtainingControlOfSubsidiariesOrOtherBusinessesClassifiedAsInvestingActivities",),
    "lease_principal_paid": ("PaymentsOfLeaseLiabilitiesClassifiedAsFinancingActivities",),
    "dividends_paid": ("DividendsPaidClassifiedAsFinancingActivities", "DividendsPaid"),
    "equity_issued": ("ProceedsFromIssuingShares",),
    "debt_proceeds": ("ProceedsFromBorrowingsClassifiedAsFinancingActivities",
                      Sum(("ProceedsFromNoncurrentBorrowings", "ProceedsFromCurrentBorrowings"))),
    "debt_repaid": ("RepaymentsOfBorrowingsClassifiedAsFinancingActivities",
                    Sum(("RepaymentsOfNoncurrentBorrowings", "RepaymentsOfCurrentBorrowings"))),
}

# IFRS banks: ifrs-full has no total-operating-income element (banks use custom tags, which company facts omit) and
# `Revenue` there is gross interest plus fee income, so bank revenue / other income are left blank.
IFRS_BANK: dict[str, tuple[Candidate, ...]] = {"revenue": (), "other_income": ()}

# Unclassified balance sheets (most US REITs, many finance companies) show total debt without a current /
# non-current split. When a filing yields neither borrowings field, its total debt is recorded as
# `borrowings_noncurrent` (so current + non-current still sums to total borrowings); the tag in `method` shows it.
# MortgageLoansOnRealEstate is deliberately absent: it is an asset (loans held), not debt.
UNCLASSIFIED_DEBT: dict[str, tuple[Candidate, ...]] = {
    # Totals first; otherwise a best-effort sum of balance-sheet debt lines anchored on the unsecured / notes line
    # (e.g. Realty Income 2024: SecuredDebt 81 + NotesPayable 22,658 + CommercialPaper). Lines a filer tags with
    # custom elements (often term loans) are not in company facts and are missed.
    "us-gaap": ("DebtLongtermAndShorttermCombinedAmount", "LongTermDebt", "DebtAndCapitalLeaseObligations",
                Sum(("UnsecuredDebt", "SecuredDebt", "LineOfCredit", "CommercialPaper"), require_first=True),
                Sum(("NotesPayable", "SecuredDebt", "LineOfCredit", "CommercialPaper", "LoansPayable",
                     "ConvertibleNotesPayable"), require_first=True),
                Sum(("SecuredDebt", "LineOfCredit", "CommercialPaper", "LoansPayable"))),
    "ifrs-full": ("Borrowings",),
}

TAXONOMIES = {"us-gaap": GAAP, "ifrs-full": IFRS}
BANK_OVERRIDES = {"us-gaap": GAAP_BANK, "ifrs-full": IFRS_BANK}
SHARE_FIELDS = frozenset({"shares_on_issue"})
# Extra items read only for the consistency checks (not output fields): discontinued operations net of tax, profit
# attributable to non-controlling interests, and temporary (mezzanine) equity, which US balance sheets show between
# liabilities and equity.
CHECK_TAGS: dict[str, dict[str, tuple[Candidate, ...]]] = {
    "us-gaap": {
        "discontinued": ("IncomeLossFromDiscontinuedOperationsNetOfTax",
                         "IncomeLossFromDiscontinuedOperationsNetOfTaxAttributableToReportingEntity",
                         "IncomeLossFromDiscontinuedOperationsNetOfTaxIncludingPortionAttributableToNoncontrollingInterest"),
        "nci_profit": ("NetIncomeLossAttributableToNoncontrollingInterest",),
        "temp_equity": ("TemporaryEquityCarryingAmountIncludingPortionAttributableToNoncontrollingInterest",
                        Sum(("TemporaryEquityCarryingAmountAttributableToParent",
                             "RedeemableNoncontrollingInterestEquityCarryingAmount"))),
    },
    "ifrs-full": {
        "discontinued": ("ProfitLossFromDiscontinuedOperations",),
        "nci_profit": ("ProfitLossAttributableToNoncontrollingInterests",),
        "temp_equity": (),
    },
}


def field_map(taxonomy: str, group: str) -> dict[str, tuple[Candidate, ...]]:
    """Candidate lists for a taxonomy, restricted to the fields that apply to `group` (arf.schema.fields_for)."""
    from arf.schema import fields_for

    base = TAXONOMIES[taxonomy]
    over = BANK_OVERRIDES[taxonomy] if group == "bank" else {}
    return {f.name: over.get(f.name, base.get(f.name, ())) for f in fields_for(group)}


def candidate_tags(c: Candidate) -> tuple[str, ...]:
    if isinstance(c, str):
        return (c,)
    if isinstance(c, Sum):
        return c.tags
    return (c.a, c.b)


@cache
def all_tags(taxonomy: str) -> frozenset[str]:
    """Every tag any field (in any group) or check may read for `taxonomy`."""
    maps = [TAXONOMIES[taxonomy], BANK_OVERRIDES[taxonomy], {"_": UNCLASSIFIED_DEBT[taxonomy]}]
    tags = {t for m in maps for cands in m.values() for c in cands for t in candidate_tags(c)}
    tags |= {t for cands in CHECK_TAGS[taxonomy].values() for c in cands for t in candidate_tags(c)}
    return frozenset(tags)


def resolve(cands: tuple[Candidate, ...], values: dict[str, float]) -> tuple[float, str] | None:
    """Apply an ordered candidate list to one filing-period's `{tag: value}`; return (value, method) or None."""
    for c in cands:
        if isinstance(c, str):
            if c in values:
                return values[c], f"xbrl:{c}"
        elif isinstance(c, Sum):
            present = [t for t in c.tags if t in values]
            if present and len(present) >= c.min_present and (not c.require_first or c.tags[0] in values):
                return sum(values[t] for t in present), "xbrl:" + "+".join(present)
        elif c.a in values and c.b in values:
            return values[c.a] - values[c.b], f"xbrl:{c.a}-{c.b}"
    return None
