# SEC XBRL facts coverage (`data/sec/facts.parquet`)

Built 2026-12-16 by `uv run python -m arf.sec build`. 3,540,031 rows (2,703,266 current, 836,765 comparative); 11,040 companies; 95,928 company-years with current-basis values (fiscal years 2005–2026).

Company-year = a (CIK, fiscal year) with at least one value first reported in that year's own annual report. Fiscal year = calendar year in which the period ends.

## Companies by group

| group | companies |
|---|---|
| nonfin | 9199 |
| bank | 747 |
| insurer | 234 |
| reit | 421 |
| divfin | 439 |

## Filings by form

| form | filings |
|---|---|
| 10-K | 86527 |
| 20-F | 7762 |
| 10-K/A | 2147 |
| 40-F | 1029 |
| 20-F/A | 401 |
| 40-F/A | 49 |

## Reporting currency (companies, top 10)

| currency | companies |
|---|---|
| USD | 10484 |
| CNY | 178 |
| CAD | 113 |
| EUR | 63 |
| BRL | 34 |
| GBP | 23 |
| HKD | 17 |
| MXN | 15 |
| ARS | 14 |
| JPY | 13 |

## Company-years by fiscal year and group

| fiscal_year | nonfin | bank | insurer | reit | divfin | total |
|---|---|---|---|---|---|---|
| 2005 | 1 | 0 | 0 | 0 | 0 | 1 |
| 2006 | 1 | 0 | 0 | 0 | 0 | 1 |
| 2007 | 1 | 0 | 0 | 0 | 0 | 1 |
| 2008 | 2 | 0 | 0 | 1 | 0 | 3 |
| 2009 | 314 | 24 | 26 | 15 | 17 | 396 |
| 2010 | 977 | 75 | 76 | 77 | 43 | 1248 |
| 2011 | 4201 | 472 | 152 | 250 | 188 | 5263 |
| 2012 | 5269 | 509 | 162 | 269 | 221 | 6430 |
| 2013 | 5569 | 531 | 164 | 296 | 234 | 6794 |
| 2014 | 5540 | 518 | 169 | 304 | 248 | 6779 |
| 2015 | 5287 | 493 | 156 | 305 | 245 | 6486 |
| 2016 | 5014 | 467 | 155 | 304 | 238 | 6178 |
| 2017 | 5128 | 470 | 163 | 304 | 246 | 6311 |
| 2018 | 5107 | 477 | 153 | 296 | 246 | 6279 |
| 2019 | 5067 | 461 | 155 | 282 | 255 | 6220 |
| 2020 | 5155 | 444 | 157 | 276 | 279 | 6311 |
| 2021 | 5423 | 431 | 162 | 263 | 303 | 6582 |
| 2022 | 5383 | 417 | 157 | 255 | 311 | 6523 |
| 2023 | 5091 | 410 | 152 | 246 | 310 | 6209 |
| 2024 | 4733 | 390 | 150 | 242 | 297 | 5812 |
| 2025 | 4267 | 344 | 143 | 228 | 283 | 5265 |
| 2026 | 773 | 16 | 6 | 2 | 39 | 836 |

## Field fill rates (% of company-years, current basis)

Per group: % of that group's company-years with a current-basis value; `–` = field not applicable (arf.schema groups). `all_any_basis` also counts values only available as later comparatives.

| field | nonfin | bank | insurer | reit | divfin | all_current | all_any_basis | top_tags |
|---|---|---|---|---|---|---|---|---|
| revenue | 87 | 94 | 98 | 84 | 74 | 87.0 | 88.9 | Revenues 46%; RevenueFromContractWithCustomerExcludingAssessedTax 19% |
| other_income | 73 | 94 | 74 | 60 | 61 | 73.3 | 77.1 | OtherNonoperatingIncomeExpense 57%; NonoperatingIncomeExpense 20% |
| cost_of_sales | 60 | – | – | 13 | – | 57.5 | 59.9 | CostOfGoodsAndServicesSold 39%; CostOfRevenue 37% |
| materials_expense | 1 | – | – | 0 | – | 0.8 | 0.9 | RawMaterialsAndConsumablesUsed 100% |
| employee_expense | 12 | 98 | 21 | 10 | 56 | 20.4 | 21.9 | LaborAndRelatedExpense 64%; EmployeeBenefitsExpense 12% |
| d_and_a | 89 | 96 | 85 | 86 | 87 | 89.1 | 90.6 | DepreciationDepletionAndAmortization 51%; DepreciationAndAmortization 19% |
| impairment_expense | 46 | 45 | 38 | 53 | 40 | 45.7 | 52.9 | AssetImpairmentCharges 37%; GoodwillImpairmentLoss 17% |
| ebit | 88 | – | – | 55 | – | 86.3 | 88.2 | OperatingIncomeLoss 96%; ProfitLossFromOperatingActivities 4% |
| finance_income | 33 | – | – | 33 | – | 33.2 | 35.9 | InvestmentIncomeInterest 76%; InterestAndOtherIncome 11% |
| finance_costs | 65 | – | – | 85 | – | 66.5 | 70.1 | InterestExpense 80%; InterestExpenseDebt 6% |
| lease_interest | 11 | – | – | 6 | – | 10.8 | 11.8 | FinanceLeaseInterestExpense 80%; InterestExpenseOnLeaseLiabilities 20% |
| share_of_associates | 19 | 7 | 27 | 48 | 23 | 19.9 | 22.0 | IncomeLossFromEquityMethodInvestments 93%; ShareOfProfitLossOfAssociatesAndJointVenturesAccountedForUsingEquityMethod 7% |
| profit_before_tax | 80 | 97 | 93 | 51 | 86 | 80.7 | 83.8 | IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest 61%; IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments 31% |
| income_tax_expense | 78 | 98 | 96 | 59 | 79 | 78.8 | 81.5 | IncomeTaxExpenseBenefit 95%; IncomeTaxExpenseContinuingOperations 5% |
| npat | 97 | 98 | 97 | 98 | 95 | 97.4 | 98.4 | NetIncomeLoss 53%; ProfitLoss 47% |
| npat_attributable | 91 | 93 | 90 | 82 | 86 | 90.5 | 92.6 | NetIncomeLoss 97%; ProfitLossAttributableToOwnersOfParent 3% |
| net_interest_income | – | 99 | – | – | – | 98.5 | 98.8 | InterestIncomeExpenseNet 96%; InterestRevenueExpense 4% |
| credit_impairment_expense | – | 93 | – | – | – | 93.2 | 94.4 | ProvisionForLoanAndLeaseLosses 46%; ProvisionForLoanLeaseAndOtherLosses 40% |
| cash | 98 | 99 | 99 | 98 | 98 | 98.1 | 98.8 | CashAndCashEquivalentsAtCarryingValue 86%; Cash 6% |
| receivables_current | 74 | – | – | 10 | – | 70.9 | 72.5 | AccountsReceivableNetCurrent 82%; ReceivablesNetCurrent 9% |
| inventories | 54 | – | – | 4 | – | 51.5 | 52.7 | InventoryNet 91%; Inventories 5% |
| total_current_assets | 95 | – | – | 6 | – | 90.0 | 90.7 | AssetsCurrent 96%; CurrentAssets 4% |
| ppe | 86 | 98 | 61 | 17 | 79 | 82.5 | 83.9 | PropertyPlantAndEquipmentNet 92%; PropertyPlantAndEquipment 4% |
| right_of_use_assets | 34 | 32 | 29 | 26 | 34 | 33.7 | 36.1 | OperatingLeaseRightOfUseAsset 70%; OperatingLeaseRightOfUseAsset+FinanceLeaseRightOfUseAsset 22% |
| intangibles | 64 | 76 | 70 | 56 | 60 | 64.7 | 66.6 | Goodwill+IntangibleAssetsNetExcludingGoodwill 42%; Goodwill+FiniteLivedIntangibleAssetsNet 14% |
| investment_property | 2 | – | – | 70 | 1 | 4.9 | 5.1 | RealEstateInvestmentPropertyNet 91%; InvestmentProperty 9% |
| total_assets | 99 | 100 | 100 | 99 | 99 | 98.9 | 99.3 | Assets 100% |
| payables_current | 91 | – | – | 8 | – | 86.9 | 88.1 | AccountsPayableCurrent 76%; AccountsPayableAndAccruedLiabilitiesCurrent 15% |
| borrowings_current | 55 | – | – | 8 | 29 | 51.1 | 54.4 | LongTermDebtCurrent 38%; NotesPayableCurrent 13% |
| borrowings_noncurrent | 59 | – | – | 85 | 49 | 60.1 | 63.1 | LongTermDebtNoncurrent 51%; LongTermDebtAndCapitalLeaseObligations 12% |
| lease_liabilities_current | 40 | 2 | 9 | 3 | 18 | 33.9 | 36.1 | OperatingLeaseLiabilityCurrent 52%; OperatingLeaseLiabilityCurrent+FinanceLeaseLiabilityCurrent 23% |
| lease_liabilities_noncurrent | 39 | 2 | 9 | 4 | 17 | 33.4 | 35.7 | OperatingLeaseLiabilityNoncurrent 53%; OperatingLeaseLiabilityNoncurrent+FinanceLeaseLiabilityNoncurrent 23% |
| total_current_liabilities | 94 | – | – | 6 | – | 89.9 | 90.7 | LiabilitiesCurrent 96%; CurrentLiabilities 4% |
| total_liabilities | 98 | 100 | 100 | 99 | 99 | 98.5 | 98.7 | Liabilities 81%; LiabilitiesAndStockholdersEquity-StockholdersEquity 11% |
| total_equity | 97 | 100 | 100 | 96 | 95 | 96.8 | 97.1 | StockholdersEquity 61%; StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest 35% |
| equity_attributable | 91 | 96 | 94 | 92 | 87 | 90.9 | 92.5 | StockholdersEquity 97%; EquityAttributableToOwnersOfParent 3% |
| retained_earnings | 92 | 97 | 95 | 68 | 92 | 91.2 | 92.2 | RetainedEarningsAccumulatedDeficit 96%; RetainedEarnings 4% |
| loans_advances | – | 85 | – | – | – | 85.4 | 87.9 | LoansAndLeasesReceivableNetReportedAmount 81%; FinancingReceivableExcludingAccruedInterestAfterAllowanceForCreditLoss 13% |
| deposits | – | 95 | – | – | – | 95.1 | 95.5 | Deposits 97%; DepositsFromCustomers 3% |
| shares_on_issue | 84 | 93 | 85 | 84 | 71 | 84.4 | 85.6 | CommonStockSharesOutstanding 86%; CommonStockSharesIssued 12% |
| cfo | 99 | 100 | 100 | 98 | 98 | 98.6 | 99.2 | NetCashProvidedByUsedInOperatingActivities 82%; NetCashProvidedByUsedInOperatingActivitiesContinuingOperations 14% |
| interest_paid | 72 | 95 | 80 | 92 | 73 | 75.0 | 78.7 | InterestPaidNet 57%; InterestPaid 39% |
| income_tax_paid | 66 | 92 | 87 | 49 | 69 | 67.5 | 71.6 | IncomeTaxesPaidNet 55%; IncomeTaxesPaid 42% |
| capex_ppe | 77 | 88 | 59 | 50 | 67 | 76.0 | 78.2 | PaymentsToAcquirePropertyPlantAndEquipment 81%; PaymentsToAcquireProductiveAssets 11% |
| capex_intangibles | 17 | 5 | 7 | 3 | 15 | 15.3 | 17.4 | PaymentsToAcquireIntangibleAssets 66%; PaymentsToDevelopSoftware 11% |
| acquisitions | 28 | 17 | 34 | 12 | 22 | 26.4 | 30.7 | PaymentsToAcquireBusinessesNetOfCashAcquired 92%; CashFlowsUsedInObtainingControlOfSubsidiariesOrOtherBusinessesClassifiedAsInvestingActivities 4% |
| lease_principal_paid | 19 | 8 | 11 | 7 | 9 | 17.0 | 19.0 | FinanceLeasePrincipalPayments 55%; RepaymentsOfLongTermCapitalLeaseObligations 31% |
| dividends_paid | 27 | 78 | 66 | 81 | 42 | 34.8 | 36.6 | PaymentsOfDividendsCommonStock 54%; PaymentsOfDividends 37% |
| equity_issued | 34 | 31 | 28 | 60 | 32 | 34.3 | 38.7 | ProceedsFromIssuanceOfCommonStock 87%; ProceedsFromIssuanceOrSaleOfEquity 9% |
| debt_proceeds | 53 | – | – | 74 | 48 | 53.8 | 60.0 | ProceedsFromIssuanceOfLongTermDebt 27%; ProceedsFromNotesPayable 10% |
| debt_repaid | 53 | – | – | 79 | 49 | 54.2 | 59.3 | RepaymentsOfLongTermDebt 33%; RepaymentsOfNotesPayable 11% |

## Consistency checks (company-years, current filing)

- `bs_balance` failed (assets ≠ liabilities + equity within 1%; mostly temporary/mezzanine equity outside both totals): 2.7%
- `npat_tax` failed (npat ≠ pbt − tax within 2%, allowing tagged equity-method income, discontinued operations and NCI profit as reconciling items): 2.2%

## Notes and caveats

- Source: SEC company facts and submissions JSON from data.sec.gov (per CIK; the www.sec.gov bulk zips refused the declared User-Agent with HTTP 403). CIKs enumerated from the XBRL frames API (us-gaap/ifrs-full `Assets`, every calendar quarter).
- Universe and SIC → group table: `src/arf/sec_map.py`. Companies need ≥ 3 fiscal years with current-basis values since 2005.
- A blank means the filer did not tag the item in a standard taxonomy element (custom tags are not in company facts); it is not a zero. Debt-free companies, for example, usually tag no borrowings.
- US GAAP presents expenses by function: `materials_expense` exists only for IFRS filers and `employee_expense` mainly for banks. Operating-lease liabilities and right-of-use assets exist from ASC 842 (fiscal 2019+); earlier lease fields are capital/finance leases only.
- Unclassified balance sheets (most REITs): total debt is recorded as `borrowings_noncurrent` (see `UNCLASSIFIED_DEBT`).
- IFRS banks: `revenue` and `other_income` blank (no standard total-operating-income element).
- 15 companies have an Australian business address (EDGAR code C3, column `location`), e.g. Westpac (20-F). The address is not a complete ASX-listing flag (BHP Group, CIK 811809, has no business address on EDGAR), so excluding ASX dual listings from pretraining needs a CIK list.

## Spot-checks against the raw XBRL JSON

Each value re-read from the company-facts JSON by accession, tag and period end, independently of the build code path. 36/36 match.

| company | cik | fy | form | accession | field | value_m | raw_json_m | currency | tag | match |
|---|---|---|---|---|---|---|---|---|---|---|
| Apple Inc. | 320193 | 2023 | 10-K | 0000320193-23-000106 | cfo | 110,543.0 | 110,543.0 | USD | NetCashProvidedByUsedInOperatingActivities | True |
| Apple Inc. | 320193 | 2023 | 10-K | 0000320193-23-000106 | npat | 96,995.0 | 96,995.0 | USD | NetIncomeLoss | True |
| Apple Inc. | 320193 | 2023 | 10-K | 0000320193-23-000106 | revenue | 383,285.0 | 383,285.0 | USD | RevenueFromContractWithCustomerExcludingAssessedTax | True |
| Apple Inc. | 320193 | 2023 | 10-K | 0000320193-23-000106 | total_assets | 352,583.0 | 352,583.0 | USD | Assets | True |
| Apple Inc. | 320193 | 2023 | 10-K | 0000320193-23-000106 | total_equity | 62,146.0 | 62,146.0 | USD | StockholdersEquity | True |
| Apple Inc. | 320193 | 2023 | 10-K | 0000320193-23-000106 | total_liabilities | 290,437.0 | 290,437.0 | USD | Liabilities | True |
| JPMORGAN CHASE & CO | 19617 | 2019 | 10-K | 0000019617-20-000257 | cfo | 6,046.0 | 6,046.0 | USD | NetCashProvidedByUsedInOperatingActivities | True |
| JPMORGAN CHASE & CO | 19617 | 2019 | 10-K | 0000019617-20-000257 | npat | 36,431.0 | 36,431.0 | USD | NetIncomeLoss | True |
| JPMORGAN CHASE & CO | 19617 | 2019 | 10-K | 0000019617-20-000257 | revenue | 115,627.0 | 115,627.0 | USD | RevenuesNetOfInterestExpense | True |
| JPMORGAN CHASE & CO | 19617 | 2019 | 10-K | 0000019617-20-000257 | total_assets | 2,687,379.0 | 2,687,379.0 | USD | Assets | True |
| JPMORGAN CHASE & CO | 19617 | 2019 | 10-K | 0000019617-20-000257 | total_equity | 261,330.0 | 261,330.0 | USD | StockholdersEquity | True |
| JPMORGAN CHASE & CO | 19617 | 2019 | 10-K | 0000019617-20-000257 | total_liabilities | 2,426,049.0 | 2,426,049.0 | USD | Liabilities | True |
| Walmart Inc. | 104169 | 2016 | 10-K | 0000104169-16-000079 | cfo | 27,389.0 | 27,389.0 | USD | NetCashProvidedByUsedInOperatingActivities | True |
| Walmart Inc. | 104169 | 2016 | 10-K | 0000104169-16-000079 | npat | 15,080.0 | 15,080.0 | USD | ProfitLoss | True |
| Walmart Inc. | 104169 | 2016 | 10-K | 0000104169-16-000079 | revenue | 482,130.0 | 482,130.0 | USD | Revenues | True |
| Walmart Inc. | 104169 | 2016 | 10-K | 0000104169-16-000079 | total_assets | 199,581.0 | 199,581.0 | USD | Assets | True |
| Walmart Inc. | 104169 | 2016 | 10-K | 0000104169-16-000079 | total_equity | 83,611.0 | 83,611.0 | USD | StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest | True |
| Walmart Inc. | 104169 | 2016 | 10-K | 0000104169-16-000079 | total_liabilities | 115,970.0 | 115,970.0 | USD | LiabilitiesAndStockholdersEquity-StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest | True |
| REALTY INCOME CORP | 726728 | 2021 | 10-K | 0000726728-22-000046 | cfo | 1,322.2 | 1,322.2 | USD | NetCashProvidedByUsedInOperatingActivities | True |
| REALTY INCOME CORP | 726728 | 2021 | 10-K | 0000726728-22-000046 | npat | 360.7 | 360.7 | USD | ProfitLoss | True |
| REALTY INCOME CORP | 726728 | 2021 | 10-K | 0000726728-22-000046 | revenue | 2,080.5 | 2,080.5 | USD | Revenues | True |
| REALTY INCOME CORP | 726728 | 2021 | 10-K | 0000726728-22-000046 | total_assets | 43,137.5 | 43,137.5 | USD | Assets | True |
| REALTY INCOME CORP | 726728 | 2021 | 10-K | 0000726728-22-000046 | total_equity | 25,129.4 | 25,129.4 | USD | StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest | True |
| REALTY INCOME CORP | 726728 | 2021 | 10-K | 0000726728-22-000046 | total_liabilities | 18,008.1 | 18,008.1 | USD | Liabilities | True |
| AMERICAN INTERNATIONAL GROUP, INC. | 5272 | 2015 | 10-K | 0000005272-16-000035 | cfo | 2,877.0 | 2,877.0 | USD | NetCashProvidedByUsedInOperatingActivities | True |
| AMERICAN INTERNATIONAL GROUP, INC. | 5272 | 2015 | 10-K | 0000005272-16-000035 | npat | 2,222.0 | 2,222.0 | USD | ProfitLoss | True |
| AMERICAN INTERNATIONAL GROUP, INC. | 5272 | 2015 | 10-K | 0000005272-16-000035 | revenue | 58,327.0 | 58,327.0 | USD | Revenues | True |
| AMERICAN INTERNATIONAL GROUP, INC. | 5272 | 2015 | 10-K | 0000005272-16-000035 | total_assets | 496,943.0 | 496,943.0 | USD | Assets | True |
| AMERICAN INTERNATIONAL GROUP, INC. | 5272 | 2015 | 10-K | 0000005272-16-000035 | total_equity | 90,210.0 | 90,210.0 | USD | StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest | True |
| AMERICAN INTERNATIONAL GROUP, INC. | 5272 | 2015 | 10-K | 0000005272-16-000035 | total_liabilities | 406,733.0 | 406,733.0 | USD | Liabilities | True |
| BHP Group Ltd | 811809 | 2022 | 20-F | 0001193125-22-238375 | cfo | 32,174.0 | 32,174.0 | USD | CashFlowsFromUsedInOperatingActivities | True |
| BHP Group Ltd | 811809 | 2022 | 20-F | 0001193125-22-238375 | npat | 33,055.0 | 33,055.0 | USD | ProfitLoss | True |
| BHP Group Ltd | 811809 | 2022 | 20-F | 0001193125-22-238375 | revenue | 65,098.0 | 65,098.0 | USD | Revenue | True |
| BHP Group Ltd | 811809 | 2022 | 20-F | 0001193125-22-238375 | total_assets | 95,166.0 | 95,166.0 | USD | Assets | True |
| BHP Group Ltd | 811809 | 2022 | 20-F | 0001193125-22-238375 | total_equity | 48,766.0 | 48,766.0 | USD | Equity | True |
| BHP Group Ltd | 811809 | 2022 | 20-F | 0001193125-22-238375 | total_liabilities | 46,400.0 | 46,400.0 | USD | Liabilities | True |

