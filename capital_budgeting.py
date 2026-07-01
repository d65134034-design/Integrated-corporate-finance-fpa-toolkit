"""
capital_budgeting.py
==================
Project appraisal / capital budgeting: the tools a finance manager uses to
decide whether to fund a project or investment.

Implements:
  * NPV   - net present value at a discount rate
  * IRR   - internal rate of return (Newton with bisection fallback)
  * MIRR  - modified IRR (realistic reinvestment assumption)
  * Payback and discounted payback periods
  * Profitability index (PI)
  * Equivalent annual annuity (EAA) for comparing unequal-life projects

References:
  Brealey, Myers & Allen (2020). Principles of Corporate Finance, 13th ed.
  Ross, Westerfield & Jaffe (2019). Corporate Finance, 12th ed.
"""

from __future__ import annotations

import numpy as np


def npv(rate, cashflows):
    """
    Net present value. cashflows[0] is t=0 (usually the negative outlay).
        NPV = sum_t  CF_t / (1+rate)^t
    """
    cashflows = np.asarray(cashflows, dtype=float)
    t = np.arange(len(cashflows))
    return float(np.sum(cashflows / (1 + rate) ** t))


def irr(cashflows, guess=0.1, tol=1e-8, max_iter=200):
    """
    Internal rate of return: the rate at which NPV = 0.
    Newton-Raphson with a bracketing (bisection) fallback for robustness.
    Returns None if no sign change exists (no real IRR).
    """
    cashflows = np.asarray(cashflows, dtype=float)
    if np.all(cashflows >= 0) or np.all(cashflows <= 0):
        return None  # need at least one sign change

    t = np.arange(len(cashflows))

    def f(r):
        return np.sum(cashflows / (1 + r) ** t)

    def fprime(r):
        return np.sum(-t * cashflows / (1 + r) ** (t + 1))

    # Newton
    r = guess
    for _ in range(max_iter):
        fr = f(r)
        if abs(fr) < tol:
            return float(r)
        d = fprime(r)
        if abs(d) < 1e-12:
            break
        r_new = r - fr / d
        if r_new <= -0.999:            # keep out of the singularity
            break
        if abs(r_new - r) < tol:
            return float(r_new)
        r = r_new

    # Bisection fallback over a wide range
    lo, hi = -0.9599, 10.0
    flo, fhi = f(lo), f(hi)
    if flo * fhi > 0:
        return None
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        fm = f(mid)
        if abs(fm) < tol:
            return float(mid)
        if flo * fm < 0:
            hi, fhi = mid, fm
        else:
            lo, flo = mid, fm
    return float(0.5 * (lo + hi))


def mirr(cashflows, finance_rate, reinvest_rate):
    """
    Modified IRR: assumes negative flows financed at `finance_rate` and
    positive flows reinvested at `reinvest_rate` - avoids IRR's unrealistic
    reinvestment assumption and multiple-root problems.
    """
    cashflows = np.asarray(cashflows, dtype=float)
    n = len(cashflows) - 1
    t = np.arange(len(cashflows))
    neg = np.where(cashflows < 0, cashflows, 0.0)
    pos = np.where(cashflows > 0, cashflows, 0.0)
    pv_neg = np.sum(neg / (1 + finance_rate) ** t)
    fv_pos = np.sum(pos * (1 + reinvest_rate) ** (n - t))
    if pv_neg == 0:
        return None
    return float((fv_pos / -pv_neg) ** (1 / n) - 1)


def payback_period(cashflows):
    """
    Simple payback: years to recover the initial outlay (with fractional
    interpolation within the recovery year). Returns None if never recovered.
    """
    cashflows = np.asarray(cashflows, dtype=float)
    cum = np.cumsum(cashflows)
    if cum[-1] < 0:
        return None
    idx = np.argmax(cum >= 0)
    if idx == 0:
        return 0.0
    prev_cum = cum[idx - 1]
    period_cf = cashflows[idx]
    frac = -prev_cum / period_cf if period_cf != 0 else 0.0
    return float(idx - 1 + frac)


def discounted_payback(cashflows, rate):
    """Payback using discounted cash flows."""
    cashflows = np.asarray(cashflows, dtype=float)
    t = np.arange(len(cashflows))
    disc = cashflows / (1 + rate) ** t
    cum = np.cumsum(disc)
    if cum[-1] < 0:
        return None
    idx = np.argmax(cum >= 0)
    if idx == 0:
        return 0.0
    prev_cum = cum[idx - 1]
    frac = -prev_cum / disc[idx] if disc[idx] != 0 else 0.0
    return float(idx - 1 + frac)


def profitability_index(rate, cashflows):
    """PI = PV(future inflows) / initial outlay. PI > 1 => accept."""
    cashflows = np.asarray(cashflows, dtype=float)
    outlay = -cashflows[0]
    t = np.arange(1, len(cashflows))
    pv_inflows = np.sum(cashflows[1:] / (1 + rate) ** t)
    return float(pv_inflows / outlay) if outlay > 0 else np.nan


def equivalent_annual_annuity(rate, cashflows):
    """
    EAA converts a project's NPV into an equivalent level annual cash flow,
    enabling comparison of projects with different lives.
    """
    project_npv = npv(rate, cashflows)
    n = len(cashflows) - 1
    annuity_factor = (1 - (1 + rate) ** -n) / rate
    return float(project_npv / annuity_factor)


def appraise(cashflows, hurdle_rate, reinvest_rate=None):
    """Full appraisal summary for a single project."""
    reinvest_rate = reinvest_rate if reinvest_rate is not None else hurdle_rate
    project_irr = irr(cashflows)
    return {
        "npv": npv(hurdle_rate, cashflows),
        "irr": project_irr,
        "mirr": mirr(cashflows, hurdle_rate, reinvest_rate),
        "payback": payback_period(cashflows),
        "discounted_payback": discounted_payback(cashflows, hurdle_rate),
        "profitability_index": profitability_index(hurdle_rate, cashflows),
        "decision": ("ACCEPT" if npv(hurdle_rate, cashflows) > 0 else "REJECT"),
    }


if __name__ == "__main__":
    # A project: invest 1,000 today, returns over 5 years
    cf = [-1000, 250, 300, 350, 400, 300]
    hurdle = 0.10
    print("Project cash flows:", cf)
    print(f"Hurdle rate: {hurdle*100:.0f}%\n")
    result = appraise(cf, hurdle)
    for k, v in result.items():
        if v is None:
            print(f"  {k:20s} n/a")
        elif k == "decision":
            print(f"  {k:20s} {v}")
        elif "payback" in k:
            print(f"  {k:20s} {v:.2f} years")
        elif k in ("irr", "mirr"):
            print(f"  {k:20s} {v*100:.2f}%")
        else:
            print(f"  {k:20s} {v:,.2f}")
