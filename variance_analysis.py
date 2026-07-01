"""
variance_analysis.py
==================
Budget-vs-actual variance analysis: the monthly/quarterly discipline at the
heart of FP&A (financial planning & analysis). It quantifies where actual
performance diverged from plan and decomposes revenue and cost variances into
their price and volume/efficiency drivers.

Implements:
  * Line-item budget vs actual with favourable/unfavourable flagging
  * Revenue variance decomposition: price variance + volume variance
  * Cost variance decomposition: rate/price variance + quantity/efficiency
    variance (the standard-costing flexible-budget framework)
  * A flexible budget (budget re-cast at actual volume)

Convention: a variance is FAVOURABLE (F) if it improves operating profit
(higher revenue, lower cost) and UNFAVOURABLE (U) otherwise.

References:
  Horngren, Datar & Rajan (2015). Cost Accounting: A Managerial Emphasis.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class LineVariance:
    name: str
    budget: float
    actual: float
    is_cost: bool = False

    @property
    def variance(self):
        return self.actual - self.budget

    @property
    def pct(self):
        return self.variance / self.budget if self.budget else float("nan")

    @property
    def favourable(self):
        # For revenue/profit lines, actual > budget is favourable.
        # For cost lines, actual < budget is favourable.
        if self.is_cost:
            return self.actual < self.budget
        return self.actual > self.budget

    @property
    def flag(self):
        return "F" if self.favourable else "U"


def budget_report(lines: list[LineVariance]) -> str:
    out = [f"{'Line':<22}{'Budget':>12}{'Actual':>12}"
           f"{'Variance':>12}{'%':>8}{'F/U':>5}"]
    out.append("-" * 71)
    for ln in lines:
        out.append(f"{ln.name:<22}{ln.budget:>12,.0f}{ln.actual:>12,.0f}"
                   f"{ln.variance:>12,.0f}{ln.pct*100:>7.1f}%{ln.flag:>5}")
    return "\n".join(out)


# ----------------------------------------------------------------------
# Revenue variance decomposition (price vs volume)
# ----------------------------------------------------------------------
def revenue_variance(budget_price, budget_units, actual_price, actual_units):
    """
    Decompose the total revenue variance into:
      price  variance = (actual_price - budget_price) * actual_units
      volume variance = (actual_units - budget_units) * budget_price
    price + volume = total revenue variance.
    """
    total = actual_price * actual_units - budget_price * budget_units
    price_var = (actual_price - budget_price) * actual_units
    volume_var = (actual_units - budget_units) * budget_price
    return {
        "total": total,
        "price_variance": price_var,
        "volume_variance": volume_var,
        "price_flag": "F" if price_var > 0 else "U",
        "volume_flag": "F" if volume_var > 0 else "U",
    }


# ----------------------------------------------------------------------
# Cost variance decomposition (rate vs efficiency)
# ----------------------------------------------------------------------
def cost_variance(std_rate, std_qty, actual_rate, actual_qty):
    """
    Standard-costing decomposition of a variable cost:
      rate/price   variance = (actual_rate - std_rate) * actual_qty
      efficiency   variance = (actual_qty  - std_qty)  * std_rate
    A positive variance means higher cost => UNFAVOURABLE.
    """
    total = actual_rate * actual_qty - std_rate * std_qty
    rate_var = (actual_rate - std_rate) * actual_qty
    eff_var = (actual_qty - std_qty) * std_rate
    return {
        "total": total,
        "rate_variance": rate_var,
        "efficiency_variance": eff_var,
        "rate_flag": "U" if rate_var > 0 else "F",
        "efficiency_flag": "U" if eff_var > 0 else "F",
    }


# ----------------------------------------------------------------------
# Flexible budget: budget re-cast at actual volume
# ----------------------------------------------------------------------
def flexible_budget(budget_price, budget_unit_cost, fixed_costs, actual_units):
    """
    A flexible budget answers 'what SHOULD costs/revenue have been at the
    volume we actually achieved', separating volume effects from performance.
    """
    revenue = budget_price * actual_units
    variable_cost = budget_unit_cost * actual_units
    return {
        "revenue": revenue,
        "variable_cost": variable_cost,
        "fixed_cost": fixed_costs,
        "operating_profit": revenue - variable_cost - fixed_costs,
    }


if __name__ == "__main__":
    print("BUDGET vs ACTUAL - Q3\n")
    lines = [
        LineVariance("Revenue", 3400, 3360, is_cost=False),
        LineVariance("COGS", 1950, 1949, is_cost=True),
        LineVariance("Operating expenses", 740, 762, is_cost=True),
        LineVariance("Marketing", 180, 165, is_cost=True),
    ]
    print(budget_report(lines))

    print("\nREVENUE VARIANCE DECOMPOSITION")
    rv = revenue_variance(budget_price=34.0, budget_units=100,
                          actual_price=33.6, actual_units=100)
    print(f"  Total revenue variance : {rv['total']:>8,.1f}")
    print(f"  Price variance         : {rv['price_variance']:>8,.1f} "
          f"({rv['price_flag']})")
    print(f"  Volume variance        : {rv['volume_variance']:>8,.1f} "
          f"({rv['volume_flag']})")

    print("\nCOST VARIANCE DECOMPOSITION (direct materials)")
    cv = cost_variance(std_rate=5.0, std_qty=390, actual_rate=5.2, actual_qty=375)
    print(f"  Total cost variance    : {cv['total']:>8,.1f}")
    print(f"  Rate variance          : {cv['rate_variance']:>8,.1f} "
          f"({cv['rate_flag']})")
    print(f"  Efficiency variance    : {cv['efficiency_variance']:>8,.1f} "
          f"({cv['efficiency_flag']})")
