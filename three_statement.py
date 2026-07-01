"""
three_statement.py
=================
An integrated three-statement financial model: Income Statement, Balance
Sheet, and Cash Flow Statement that are fully linked and self-consistent.

The defining discipline of corporate financial modelling is that the three
statements must ARTICULATE:
  * Net income flows from the P&L into retained earnings on the balance sheet
    and is the starting point of the cash-flow statement.
  * The change in cash on the cash-flow statement must equal the change in the
    cash line of the balance sheet.
  * The balance sheet must balance: Assets = Liabilities + Equity, every period.

If any of these fail, the model is wrong. This engine enforces all three and
raises if the balance sheet does not tie (a built-in audit that spreadsheets
rarely have).

Driver-based forecasting: revenue growth, margins, working-capital days,
capex and financing assumptions drive the projection.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


@dataclass
class Assumptions:
    """Forecast drivers for the projection period."""
    revenue_growth: list[float]         # yoy growth per forecast year
    gross_margin: float                 # COGS = revenue * (1 - gross_margin)
    opex_pct_revenue: float             # operating expenses as % of revenue
    tax_rate: float
    # working capital (days)
    dso: float                          # days sales outstanding (receivables)
    dio: float                          # days inventory outstanding
    dpo: float                          # days payable outstanding
    # capital
    capex_pct_revenue: float
    depreciation_pct_ppe: float         # depreciation as % of opening PP&E
    dividend_payout: float              # % of net income paid as dividends
    interest_rate: float                # on opening debt
    # financing
    debt_repayment: float = 0.0         # fixed annual principal repayment


@dataclass
class OpeningBalances:
    """Balance-sheet starting point (year 0)."""
    cash: float
    receivables: float
    inventory: float
    ppe: float                          # net property, plant & equipment
    payables: float
    debt: float
    equity: float                       # common + retained earnings

    def total_assets(self):
        return self.cash + self.receivables + self.inventory + self.ppe

    def check_balance(self, tol=1e-6):
        lhs = self.total_assets()
        rhs = self.payables + self.debt + self.equity
        if abs(lhs - rhs) > tol:
            raise ValueError(
                f"Opening balance sheet does not balance: "
                f"assets {lhs:.2f} != L+E {rhs:.2f}")


class ThreeStatementModel:
    """Builds a linked three-statement projection from drivers."""

    def __init__(self, base_revenue: float, assumptions: Assumptions,
                 opening: OpeningBalances):
        opening.check_balance()
        self.base_revenue = base_revenue
        self.a = assumptions
        self.opening = opening
        self.n = len(assumptions.revenue_growth)
        self.results: dict[str, list[float]] = {}

    # ------------------------------------------------------------------
    def run(self) -> dict:
        a = self.a
        ob = self.opening

        rows = {k: [] for k in (
            "revenue", "cogs", "gross_profit", "opex", "ebitda",
            "depreciation", "ebit", "interest", "ebt", "tax", "net_income",
            "cash", "receivables", "inventory", "ppe", "total_assets",
            "payables", "debt", "equity", "total_liab_equity",
            "cfo", "cfi", "cff", "net_change_cash", "fcf")}

        rev_prev = self.base_revenue
        cash = ob.cash
        ppe = ob.ppe
        debt = ob.debt
        equity = ob.equity

        for t in range(self.n):
            # ---------------- Income statement ----------------
            revenue = rev_prev * (1 + a.revenue_growth[t])
            cogs = revenue * (1 - a.gross_margin)
            gross_profit = revenue - cogs
            opex = revenue * a.opex_pct_revenue
            ebitda = gross_profit - opex
            depreciation = ppe * a.depreciation_pct_ppe
            ebit = ebitda - depreciation
            interest = debt * a.interest_rate
            ebt = ebit - interest
            tax = max(ebt, 0.0) * a.tax_rate
            net_income = ebt - tax

            # ---------------- Working capital ----------------
            receivables = a.dso / 365.0 * revenue
            inventory = a.dio / 365.0 * cogs
            payables = a.dpo / 365.0 * cogs

            # prior-period WC (for cash-flow deltas)
            if t == 0:
                rec_prev, inv_prev, pay_prev = ob.receivables, ob.inventory, ob.payables
            else:
                rec_prev = rows["receivables"][-1]
                inv_prev = rows["inventory"][-1]
                pay_prev = rows["payables"][-1]

            d_rec = receivables - rec_prev
            d_inv = inventory - inv_prev
            d_pay = payables - pay_prev
            change_in_nwc = d_rec + d_inv - d_pay   # increase in NWC uses cash

            # ---------------- Capital & PP&E roll-forward ----------------
            capex = revenue * a.capex_pct_revenue
            ppe_close = ppe + capex - depreciation

            # ---------------- Cash-flow statement ----------------
            cfo = net_income + depreciation - change_in_nwc
            cfi = -capex
            dividends = max(net_income, 0.0) * a.dividend_payout
            debt_repay = min(a.debt_repayment, debt)
            cff = -dividends - debt_repay
            net_change_cash = cfo + cfi + cff
            cash_close = cash + net_change_cash

            fcf = cfo + cfi          # free cash flow (to firm, pre-financing)

            # ---------------- Balance sheet roll-forward ----------------
            debt_close = debt - debt_repay
            equity_close = equity + net_income - dividends
            total_assets = cash_close + receivables + inventory + ppe_close
            total_liab_equity = payables + debt_close + equity_close

            # ---------------- AUDIT: balance sheet must tie ----------------
            if abs(total_assets - total_liab_equity) > 1e-4:
                raise ValueError(
                    f"Year {t+1}: balance sheet does not balance "
                    f"(assets {total_assets:.2f} vs L+E {total_liab_equity:.2f})")

            # ---------------- Record ----------------
            rec = dict(
                revenue=revenue, cogs=cogs, gross_profit=gross_profit,
                opex=opex, ebitda=ebitda, depreciation=depreciation,
                ebit=ebit, interest=interest, ebt=ebt, tax=tax,
                net_income=net_income, cash=cash_close,
                receivables=receivables, inventory=inventory, ppe=ppe_close,
                total_assets=total_assets, payables=payables, debt=debt_close,
                equity=equity_close, total_liab_equity=total_liab_equity,
                cfo=cfo, cfi=cfi, cff=cff, net_change_cash=net_change_cash,
                fcf=fcf)
            for k, v in rec.items():
                rows[k].append(v)

            # advance
            rev_prev, cash, ppe, debt, equity = (
                revenue, cash_close, ppe_close, debt_close, equity_close)

        self.results = rows
        return rows

    # ------------------------------------------------------------------
    def summary_table(self) -> str:
        if not self.results:
            self.run()
        r = self.results
        lines = ["Year        " + "".join(f"{t+1:>12}" for t in range(self.n))]
        for key, label in [("revenue", "Revenue"), ("ebitda", "EBITDA"),
                           ("ebit", "EBIT"), ("net_income", "Net Income"),
                           ("fcf", "Free Cash Flow"), ("cash", "Cash"),
                           ("total_assets", "Total Assets")]:
            vals = "".join(f"{v:>12,.0f}" for v in r[key])
            lines.append(f"{label:<12}{vals}")
        return "\n".join(lines)


if __name__ == "__main__":
    assumptions = Assumptions(
        revenue_growth=[0.12, 0.10, 0.08, 0.07, 0.06],
        gross_margin=0.42, opex_pct_revenue=0.22, tax_rate=0.25,
        dso=45, dio=60, dpo=40,
        capex_pct_revenue=0.05, depreciation_pct_ppe=0.10,
        dividend_payout=0.30, interest_rate=0.06, debt_repayment=200)

    opening = OpeningBalances(
        cash=500, receivables=370, inventory=345, ppe=2000,
        payables=230, debt=1500, equity=1485)

    model = ThreeStatementModel(base_revenue=3000, assumptions=assumptions,
                                opening=opening)
    model.run()
    print("Three-Statement Model (all figures $000s)\n")
    print(model.summary_table())
    print("\n[Balance sheet ties every year - model is internally consistent]")
