"""
test_toolkit.py
==============
Cross-validation test suite for the corporate finance toolkit. Each test
checks a model against an independent property or a hand-computed reference:

  three_statement  <-- balance sheet ties every year (Assets = L + E)
  valuation        <-- DCF identities; NPV/terminal-value consistency
  capital_budgeting<-- NPV(IRR)=0; PI/NPV agreement; MIRR bounds
  ratios           <-- DuPont product equals ROE; definitional identities
  variance_analysis<-- price+volume=total; rate+efficiency=total

Run:  python -m pytest tests/ -v
"""

import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from finance_toolkit import three_statement as ts
from finance_toolkit import valuation as val
from finance_toolkit import capital_budgeting as cb
from finance_toolkit import ratios as rt
from finance_toolkit import variance_analysis as va


# ======================================================================
# Three-statement model
# ======================================================================
def _model():
    a = ts.Assumptions(
        revenue_growth=[0.12, 0.10, 0.08, 0.07, 0.06],
        gross_margin=0.42, opex_pct_revenue=0.22, tax_rate=0.25,
        dso=45, dio=60, dpo=40, capex_pct_revenue=0.05,
        depreciation_pct_ppe=0.10, dividend_payout=0.30,
        interest_rate=0.06, debt_repayment=200)
    ob = ts.OpeningBalances(cash=500, receivables=370, inventory=345,
                            ppe=2000, payables=230, debt=1500, equity=1485)
    return ts.ThreeStatementModel(3000, a, ob)


def test_balance_sheet_ties_every_year():
    r = _model().run()
    for t in range(len(r["total_assets"])):
        assert abs(r["total_assets"][t] - r["total_liab_equity"][t]) < 1e-4


def test_cash_flow_ties_to_balance_sheet_cash():
    r = _model().run()
    # change in BS cash must equal net change in cash from the CF statement
    opening_cash = 500
    for t in range(len(r["cash"])):
        prev = opening_cash if t == 0 else r["cash"][t - 1]
        assert abs((r["cash"][t] - prev) - r["net_change_cash"][t]) < 1e-6


def test_net_income_flows_to_equity():
    r = _model().run()
    # equity increase = net income - dividends; dividends = 30% of NI
    opening_equity = 1485
    for t in range(len(r["equity"])):
        prev = opening_equity if t == 0 else r["equity"][t - 1]
        expected = prev + r["net_income"][t] * (1 - 0.30)
        assert abs(r["equity"][t] - expected) < 1e-6


def test_opening_balance_must_balance():
    with pytest.raises(ValueError):
        ts.OpeningBalances(cash=500, receivables=370, inventory=345,
                           ppe=2000, payables=230, debt=1500,
                           equity=999).check_balance()


# ======================================================================
# Valuation
# ======================================================================
def test_wacc_between_debt_and_equity_cost():
    re = val.cost_of_equity_capm(0.04, 1.15, 0.055)
    w = val.wacc(6000, 1500, re, 0.06, 0.25)
    # WACC should sit between after-tax cost of debt and cost of equity
    after_tax_rd = 0.06 * (1 - 0.25)
    assert after_tax_rd < w < re


def test_terminal_value_gordon_formula():
    tv = val.terminal_value_gordon(100, 0.10, 0.02)
    assert abs(tv - 100 * 1.02 / 0.08) < 1e-9


def test_gordon_requires_wacc_above_growth():
    with pytest.raises(ValueError):
        val.terminal_value_gordon(100, 0.02, 0.05)


def test_dcf_ev_equals_pv_sum():
    fcf = [282, 308, 353, 392, 431]
    res = val.dcf_valuation(fcf, 0.09, terminal_growth=0.025, net_debt=1000)
    assert abs(res.enterprise_value - (res.pv_explicit + res.pv_terminal)) < 1e-6
    assert abs(res.equity_value - (res.enterprise_value - 1000)) < 1e-6


def test_lower_wacc_raises_value():
    fcf = [282, 308, 353, 392, 431]
    hi = val.dcf_valuation(fcf, 0.11, terminal_growth=0.025).enterprise_value
    lo = val.dcf_valuation(fcf, 0.08, terminal_growth=0.025).enterprise_value
    assert lo > hi


# ======================================================================
# Capital budgeting
# ======================================================================
def test_npv_at_irr_is_zero():
    cf = [-1000, 250, 300, 350, 400, 300]
    r = cb.irr(cf)
    assert abs(cb.npv(r, cf)) < 1e-6


def test_positive_npv_accept():
    cf = [-1000, 250, 300, 350, 400, 300]
    res = cb.appraise(cf, 0.10)
    assert res["npv"] > 0
    assert res["decision"] == "ACCEPT"
    assert res["irr"] > 0.10          # IRR exceeds hurdle when NPV>0


def test_profitability_index_consistent_with_npv():
    cf = [-1000, 250, 300, 350, 400, 300]
    pi = cb.profitability_index(0.10, cf)
    npv = cb.npv(0.10, cf)
    # PI > 1  <=>  NPV > 0
    assert (pi > 1) == (npv > 0)


def test_mirr_between_finance_and_irr():
    cf = [-1000, 250, 300, 350, 400, 300]
    m = cb.mirr(cf, 0.10, 0.10)
    # MIRR is typically below IRR (conservative reinvestment)
    assert m < cb.irr(cf)


def test_no_irr_when_no_sign_change():
    assert cb.irr([100, 200, 300]) is None


def test_payback_none_if_never_recovered():
    assert cb.payback_period([-1000, 100, 100]) is None


# ======================================================================
# Ratios
# ======================================================================
def _fd():
    return rt.FinancialData(
        revenue=3360, cogs=1949, gross_profit=1411, operating_income=472,
        interest_expense=90, net_income=286, cash=497, receivables=414,
        inventory=320, current_assets=1231, total_assets=3199,
        current_liabilities=276, total_debt=1300, total_liabilities=1576,
        equity=1623)


def test_dupont_product_equals_roe():
    d = _fd()
    dp = rt.dupont(d)
    product = dp["net_margin"] * dp["asset_turnover"] * dp["equity_multiplier"]
    assert abs(product - dp["roe"]) < 1e-9
    assert abs(dp["roe"] - rt.return_on_equity(d)) < 1e-9


def test_quick_ratio_below_current_ratio():
    d = _fd()
    assert rt.quick_ratio(d) < rt.current_ratio(d)


def test_margin_ordering():
    d = _fd()
    assert rt.gross_margin(d) > rt.operating_margin(d) > rt.net_margin(d)


def test_dso_matches_definition():
    d = _fd()
    assert abs(rt.days_sales_outstanding(d) - 365 / (d.revenue / d.receivables)) < 1e-9


# ======================================================================
# Variance analysis
# ======================================================================
def test_revenue_variance_decomposition_sums():
    rv = va.revenue_variance(34.0, 100, 35.0, 110)
    assert abs(rv["price_variance"] + rv["volume_variance"] - rv["total"]) < 1e-9


def test_cost_variance_decomposition_sums():
    cv = va.cost_variance(5.0, 390, 5.2, 375)
    assert abs(cv["rate_variance"] + cv["efficiency_variance"] - cv["total"]) < 1e-9


def test_cost_line_favourable_when_under_budget():
    ln = va.LineVariance("COGS", budget=1000, actual=950, is_cost=True)
    assert ln.favourable
    assert ln.flag == "F"


def test_revenue_line_unfavourable_when_under_budget():
    ln = va.LineVariance("Revenue", budget=1000, actual=950, is_cost=False)
    assert not ln.favourable
    assert ln.flag == "U"


def test_flexible_budget_scales_with_volume():
    fb = va.flexible_budget(34.0, 20.0, fixed_costs=500, actual_units=110)
    assert fb["revenue"] == 34.0 * 110
    assert fb["variable_cost"] == 20.0 * 110
