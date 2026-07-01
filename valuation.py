"""
valuation.py
===========
Discounted Cash Flow (DCF) valuation: the central tool of corporate finance
and FP&A for valuing a business, a project, or an investment.

Implements:
  * WACC (weighted average cost of capital) from CAPM cost of equity and
    after-tax cost of debt.
  * Enterprise-value DCF: discount unlevered free cash flows at WACC, add a
    terminal value (Gordon growth OR exit-multiple), bridge to equity value.
  * Sensitivity grid: enterprise value across WACC x terminal-growth.

References:
  Koller, Goedhart & Wessels (2020). Valuation: Measuring and Managing the
    Value of Companies, 7th ed. (McKinsey).
  Damodaran, A. (2012). Investment Valuation, 3rd ed.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


# ----------------------------------------------------------------------
# Cost of capital
# ----------------------------------------------------------------------
def cost_of_equity_capm(risk_free, beta, equity_risk_premium):
    """CAPM: Re = Rf + beta * ERP."""
    return risk_free + beta * equity_risk_premium


def wacc(equity_value, debt_value, cost_equity, cost_debt, tax_rate):
    """
    Weighted average cost of capital.
        WACC = E/V * Re + D/V * Rd * (1 - tax)
    """
    v = equity_value + debt_value
    we = equity_value / v
    wd = debt_value / v
    return we * cost_equity + wd * cost_debt * (1 - tax_rate)


# ----------------------------------------------------------------------
# Terminal value
# ----------------------------------------------------------------------
def terminal_value_gordon(final_fcf, wacc_rate, growth):
    """Gordon growth (perpetuity): TV = FCF*(1+g) / (WACC - g)."""
    if wacc_rate <= growth:
        raise ValueError("WACC must exceed terminal growth for Gordon model.")
    return final_fcf * (1 + growth) / (wacc_rate - growth)


def terminal_value_exit_multiple(final_metric, multiple):
    """Exit-multiple TV: e.g. final EBITDA * EV/EBITDA multiple."""
    return final_metric * multiple


# ----------------------------------------------------------------------
# DCF
# ----------------------------------------------------------------------
@dataclass
class DCFResult:
    enterprise_value: float
    equity_value: float
    pv_explicit: float
    pv_terminal: float
    terminal_value: float
    implied_share_price: float | None

    def __repr__(self):
        tv_pct = self.pv_terminal / self.enterprise_value * 100
        s = (f"Enterprise Value : {self.enterprise_value:,.0f}\n"
             f"  PV explicit FCF: {self.pv_explicit:,.0f}\n"
             f"  PV terminal    : {self.pv_terminal:,.0f} "
             f"({tv_pct:.0f}% of EV)\n"
             f"Equity Value     : {self.equity_value:,.0f}")
        if self.implied_share_price is not None:
            s += f"\nImplied share px : {self.implied_share_price:,.2f}"
        return s


def dcf_valuation(fcf, wacc_rate, terminal_growth=None,
                  exit_ebitda=None, exit_multiple=None,
                  net_debt=0.0, shares_outstanding=None,
                  mid_year_convention=False):
    """
    Enterprise-value DCF.

    Parameters
    ----------
    fcf : list of unlevered free cash flows for the explicit forecast period.
    wacc_rate : discount rate.
    terminal_growth : if given, Gordon-growth terminal value on the last FCF.
    exit_ebitda, exit_multiple : alternative exit-multiple terminal value.
    net_debt : subtracted from EV to get equity value.
    shares_outstanding : if given, returns implied per-share value.
    mid_year_convention : discount at t-0.5 (cash flows arrive mid-year).
    """
    fcf = np.asarray(fcf, dtype=float)
    n = len(fcf)
    periods = np.arange(1, n + 1, dtype=float)
    if mid_year_convention:
        periods = periods - 0.5

    discount_factors = 1.0 / (1 + wacc_rate) ** periods
    pv_explicit = float(np.sum(fcf * discount_factors))

    # Terminal value
    if terminal_growth is not None:
        tv = terminal_value_gordon(fcf[-1], wacc_rate, terminal_growth)
    elif exit_ebitda is not None and exit_multiple is not None:
        tv = terminal_value_exit_multiple(exit_ebitda, exit_multiple)
    else:
        raise ValueError("Provide terminal_growth OR (exit_ebitda & exit_multiple).")

    # discount TV using the final period's factor
    tv_period = periods[-1]
    pv_terminal = tv / (1 + wacc_rate) ** tv_period

    ev = pv_explicit + pv_terminal
    equity_value = ev - net_debt
    share_price = (equity_value / shares_outstanding
                   if shares_outstanding else None)

    return DCFResult(ev, equity_value, pv_explicit, pv_terminal, tv,
                     share_price)


# ----------------------------------------------------------------------
# Sensitivity analysis
# ----------------------------------------------------------------------
def sensitivity_grid(fcf, wacc_range, growth_range, net_debt=0.0):
    """
    Enterprise value across a WACC x terminal-growth grid - the classic
    'football field' sensitivity table for a DCF.
    Returns (grid, wacc_range, growth_range).
    """
    grid = np.zeros((len(wacc_range), len(growth_range)))
    for i, w in enumerate(wacc_range):
        for j, g in enumerate(growth_range):
            try:
                grid[i, j] = dcf_valuation(fcf, w, terminal_growth=g,
                                           net_debt=net_debt).enterprise_value
            except ValueError:
                grid[i, j] = np.nan
    return grid, wacc_range, growth_range


if __name__ == "__main__":
    # Cost of capital
    re = cost_of_equity_capm(risk_free=0.04, beta=1.15, equity_risk_premium=0.055)
    w = wacc(equity_value=6000, debt_value=1500, cost_equity=re,
             cost_debt=0.06, tax_rate=0.25)
    print(f"Cost of equity (CAPM): {re*100:.2f}%")
    print(f"WACC                 : {w*100:.2f}%\n")

    # DCF on a 5-year FCF forecast
    fcf = [282, 308, 353, 392, 431]
    result = dcf_valuation(fcf, wacc_rate=w, terminal_growth=0.025,
                           net_debt=1000, shares_outstanding=100,
                           mid_year_convention=True)
    print(result)

    print("\nSensitivity: Enterprise Value (WACC x terminal growth)")
    waccs = [w - 0.01, w, w + 0.01]
    growths = [0.015, 0.025, 0.035]
    grid, _, _ = sensitivity_grid(fcf, waccs, growths, net_debt=1000)
    header = "  WACC\\g   " + "".join(f"{g*100:8.1f}%" for g in growths)
    print(header)
    for i, wv in enumerate(waccs):
        print(f"  {wv*100:5.2f}%  " + "".join(f"{grid[i,j]:9,.0f}"
              for j in range(len(growths))))
