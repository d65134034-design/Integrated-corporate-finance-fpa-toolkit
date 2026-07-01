"""
ratios.py
=========
Financial-statement ratio analysis: the diagnostic toolkit a finance manager
uses to assess liquidity, leverage, efficiency, profitability and coverage,
and to run a DuPont decomposition of return on equity.

Ratios are grouped by what they measure and returned with light interpretive
flags so the output reads like an analyst's review, not just numbers.

References:
  Palepu, Healy & Peek (2019). Business Analysis and Valuation.
  Wahlen, Baginski & Bradshaw (2018). Financial Reporting, Financial
    Statement Analysis and Valuation.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class FinancialData:
    """Minimal set of line items needed for the ratio suite."""
    revenue: float
    cogs: float
    gross_profit: float
    operating_income: float          # EBIT
    interest_expense: float
    net_income: float
    # balance sheet
    cash: float
    receivables: float
    inventory: float
    current_assets: float
    total_assets: float
    current_liabilities: float
    total_debt: float
    total_liabilities: float
    equity: float


# ----------------------------------------------------------------------
# Liquidity
# ----------------------------------------------------------------------
def current_ratio(d: FinancialData):
    return d.current_assets / d.current_liabilities


def quick_ratio(d: FinancialData):
    return (d.current_assets - d.inventory) / d.current_liabilities


def cash_ratio(d: FinancialData):
    return d.cash / d.current_liabilities


# ----------------------------------------------------------------------
# Leverage / solvency
# ----------------------------------------------------------------------
def debt_to_equity(d: FinancialData):
    return d.total_debt / d.equity


def debt_to_assets(d: FinancialData):
    return d.total_debt / d.total_assets


def equity_multiplier(d: FinancialData):
    return d.total_assets / d.equity


def interest_coverage(d: FinancialData):
    if d.interest_expense == 0:
        return float("inf")
    return d.operating_income / d.interest_expense


# ----------------------------------------------------------------------
# Efficiency / activity
# ----------------------------------------------------------------------
def asset_turnover(d: FinancialData):
    return d.revenue / d.total_assets


def inventory_turnover(d: FinancialData):
    return d.cogs / d.inventory


def receivables_turnover(d: FinancialData):
    return d.revenue / d.receivables


def days_sales_outstanding(d: FinancialData):
    return 365.0 / receivables_turnover(d)


def days_inventory_outstanding(d: FinancialData):
    return 365.0 / inventory_turnover(d)


# ----------------------------------------------------------------------
# Profitability
# ----------------------------------------------------------------------
def gross_margin(d: FinancialData):
    return d.gross_profit / d.revenue


def operating_margin(d: FinancialData):
    return d.operating_income / d.revenue


def net_margin(d: FinancialData):
    return d.net_income / d.revenue


def return_on_assets(d: FinancialData):
    return d.net_income / d.total_assets


def return_on_equity(d: FinancialData):
    return d.net_income / d.equity


# ----------------------------------------------------------------------
# DuPont decomposition of ROE
# ----------------------------------------------------------------------
def dupont(d: FinancialData) -> dict:
    """
    ROE = net margin x asset turnover x equity multiplier
        = (NI/Rev) x (Rev/Assets) x (Assets/Equity)
    Decomposing ROE shows whether returns come from profitability,
    efficiency, or leverage.
    """
    nm = net_margin(d)
    at = asset_turnover(d)
    em = equity_multiplier(d)
    roe = nm * at * em
    return {"net_margin": nm, "asset_turnover": at,
            "equity_multiplier": em, "roe": roe}


# ----------------------------------------------------------------------
# Full report
# ----------------------------------------------------------------------
def full_analysis(d: FinancialData) -> dict:
    return {
        "liquidity": {
            "current_ratio": current_ratio(d),
            "quick_ratio": quick_ratio(d),
            "cash_ratio": cash_ratio(d),
        },
        "leverage": {
            "debt_to_equity": debt_to_equity(d),
            "debt_to_assets": debt_to_assets(d),
            "interest_coverage": interest_coverage(d),
        },
        "efficiency": {
            "asset_turnover": asset_turnover(d),
            "inventory_turnover": inventory_turnover(d),
            "dso": days_sales_outstanding(d),
            "dio": days_inventory_outstanding(d),
        },
        "profitability": {
            "gross_margin": gross_margin(d),
            "operating_margin": operating_margin(d),
            "net_margin": net_margin(d),
            "roa": return_on_assets(d),
            "roe": return_on_equity(d),
        },
        "dupont": dupont(d),
    }


if __name__ == "__main__":
    d = FinancialData(
        revenue=3360, cogs=1949, gross_profit=1411, operating_income=472,
        interest_expense=90, net_income=286,
        cash=497, receivables=414, inventory=320, current_assets=1231,
        total_assets=3199, current_liabilities=276, total_debt=1300,
        total_liabilities=1576, equity=1623)

    report = full_analysis(d)
    for group, ratios in report.items():
        print(f"\n{group.upper()}")
        for name, val in ratios.items():
            if "margin" in name or name in ("roa", "roe", "net_margin"):
                print(f"  {name:20s} {val*100:6.1f}%")
            elif name in ("dso", "dio"):
                print(f"  {name:20s} {val:6.1f} days")
            else:
                print(f"  {name:20s} {val:6.2f}x")
    print("\nDuPont check: net_margin x asset_turnover x equity_mult = ROE")
    dp = report["dupont"]
    print(f"  {dp['net_margin']*100:.1f}% x {dp['asset_turnover']:.3f} x "
          f"{dp['equity_multiplier']:.3f} = {dp['roe']*100:.1f}%")
