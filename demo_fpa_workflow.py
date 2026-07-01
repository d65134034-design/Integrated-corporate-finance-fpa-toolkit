#!/usr/bin/env python3
"""
demo_fpa_workflow.py
==================
End-to-end finance-manager / FP&A workflow, exercising the whole toolkit on a
single illustrative company ("Meridian Manufacturing", figures in $000s):

  1. Build a linked three-statement operating model from drivers.
  2. Value the business with a WACC-based DCF (+ sensitivity).
  3. Appraise a proposed capacity-expansion capital project.
  4. Run ratio analysis + DuPont on the year-1 financials.
  5. Produce a budget-vs-actual variance report.

Run:  python examples/demo_fpa_workflow.py
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from finance_toolkit import three_statement as ts
from finance_toolkit import valuation as val
from finance_toolkit import capital_budgeting as cb
from finance_toolkit import ratios as rt
from finance_toolkit import variance_analysis as va


def hr(t):
    print("\n" + "=" * 68 + f"\n{t}\n" + "=" * 68)


def main():
    print("MERIDIAN MANUFACTURING — Integrated Financial Analysis")
    print("(all figures in $000s unless noted)")

    # ---- 1. Three-statement model ------------------------------------
    hr("1. THREE-STATEMENT OPERATING MODEL (5-year forecast)")
    assumptions = ts.Assumptions(
        revenue_growth=[0.12, 0.10, 0.08, 0.07, 0.06],
        gross_margin=0.42, opex_pct_revenue=0.22, tax_rate=0.25,
        dso=45, dio=60, dpo=40, capex_pct_revenue=0.05,
        depreciation_pct_ppe=0.10, dividend_payout=0.30,
        interest_rate=0.06, debt_repayment=200)
    opening = ts.OpeningBalances(cash=500, receivables=370, inventory=345,
                                 ppe=2000, payables=230, debt=1500, equity=1485)
    model = ts.ThreeStatementModel(3000, assumptions, opening)
    r = model.run()
    print(model.summary_table())
    print("\n[Balance sheet ties in all 5 years — model is self-consistent]")

    # ---- 2. DCF valuation --------------------------------------------
    hr("2. DCF VALUATION")
    re = val.cost_of_equity_capm(risk_free=0.04, beta=1.15,
                                 equity_risk_premium=0.055)
    w = val.wacc(equity_value=6000, debt_value=1500, cost_equity=re,
                 cost_debt=0.06, tax_rate=0.25)
    print(f"Cost of equity (CAPM) : {re*100:.2f}%")
    print(f"WACC                  : {w*100:.2f}%\n")
    result = val.dcf_valuation(r["fcf"], wacc_rate=w, terminal_growth=0.025,
                               net_debt=r["debt"][-1] - r["cash"][-1],
                               shares_outstanding=100,
                               mid_year_convention=True)
    print(result)

    print("\nSensitivity — Enterprise Value (WACC × terminal growth):")
    grid, waccs, growths = val.sensitivity_grid(
        r["fcf"], [w - 0.01, w, w + 0.01], [0.015, 0.025, 0.035],
        net_debt=r["debt"][-1] - r["cash"][-1])
    print("  WACC\\g   " + "".join(f"{g*100:9.1f}%" for g in growths))
    for i, wv in enumerate(waccs):
        print(f"  {wv*100:5.2f}%  " + "".join(f"{grid[i,j]:10,.0f}"
              for j in range(len(growths))))

    # ---- 3. Capital project appraisal --------------------------------
    hr("3. CAPITAL PROJECT — proposed capacity expansion")
    project_cf = [-1500, 380, 460, 520, 540, 500]
    print(f"Cash flows: {project_cf}")
    print(f"Hurdle rate (= WACC): {w*100:.2f}%\n")
    appraisal = cb.appraise(project_cf, w)
    for k, v in appraisal.items():
        if v is None:
            print(f"  {k:22s} n/a")
        elif k == "decision":
            print(f"  {k:22s} {v}")
        elif "payback" in k:
            print(f"  {k:22s} {v:.2f} years")
        elif k in ("irr", "mirr"):
            print(f"  {k:22s} {v*100:.2f}%")
        else:
            print(f"  {k:22s} {v:,.2f}")

    # ---- 4. Ratio analysis -------------------------------------------
    hr("4. RATIO ANALYSIS & DuPONT (Year 1)")
    d = rt.FinancialData(
        revenue=r["revenue"][0], cogs=r["cogs"][0],
        gross_profit=r["gross_profit"][0], operating_income=r["ebit"][0],
        interest_expense=r["interest"][0], net_income=r["net_income"][0],
        cash=r["cash"][0], receivables=r["receivables"][0],
        inventory=r["inventory"][0],
        current_assets=r["cash"][0] + r["receivables"][0] + r["inventory"][0],
        total_assets=r["total_assets"][0],
        current_liabilities=r["payables"][0],
        total_debt=r["debt"][0],
        total_liabilities=r["payables"][0] + r["debt"][0],
        equity=r["equity"][0])
    report = rt.full_analysis(d)
    for group in ("liquidity", "leverage", "efficiency", "profitability"):
        print(f"\n{group.upper()}")
        for name, val_ in report[group].items():
            if "margin" in name or name in ("roa", "roe"):
                print(f"  {name:20s} {val_*100:6.1f}%")
            elif name in ("dso", "dio"):
                print(f"  {name:20s} {val_:6.1f} days")
            else:
                print(f"  {name:20s} {val_:6.2f}x")
    dp = report["dupont"]
    print(f"\nDuPont: ROE {dp['roe']*100:.1f}% = "
          f"margin {dp['net_margin']*100:.1f}% × "
          f"turnover {dp['asset_turnover']:.2f} × "
          f"leverage {dp['equity_multiplier']:.2f}")

    # ---- 5. Variance analysis ----------------------------------------
    hr("5. BUDGET vs ACTUAL VARIANCE (Q3)")
    lines = [
        va.LineVariance("Revenue", 3400, 3360, is_cost=False),
        va.LineVariance("COGS", 1950, 1949, is_cost=True),
        va.LineVariance("Operating expenses", 740, 762, is_cost=True),
        va.LineVariance("Marketing", 180, 165, is_cost=True),
    ]
    print(va.budget_report(lines))
    rv = va.revenue_variance(34.0, 100, 33.6, 100)
    print(f"\nRevenue bridge: price {rv['price_variance']:+,.0f} ({rv['price_flag']})"
          f"  volume {rv['volume_variance']:+,.0f} ({rv['volume_flag']})"
          f"  = total {rv['total']:+,.0f}")

    print("\n" + "=" * 68)
    print("Workflow complete — all five modules exercised.")
    print("=" * 68)


if __name__ == "__main__":
    main()
