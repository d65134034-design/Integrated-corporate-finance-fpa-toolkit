# Corporate Finance & FP&A Toolkit — Technical Report

**Author:** Dylan Baker
**Language:** Python 3 (NumPy / SciPy)
**Domain:** Corporate finance, financial planning & analysis (FP&A),
valuation, and management reporting.

---

## 1. Executive Summary

This project is an integrated **corporate finance / FP&A toolkit** that
implements the core analytical workflow of a finance manager: building a
driver-based operating model, valuing the business, appraising capital
projects, and monitoring performance through ratio and variance analysis.

Its distinguishing feature is **internal consistency enforced in code**. The
three-statement model does not merely present three tables — it links them so
net income flows to equity, the cash-flow statement reconciles to the balance
sheet, and the balance sheet must balance every period, with a built-in audit
that raises an error if it does not. This is the discipline that separates a
genuine financial model from a spreadsheet of disconnected assumptions.

Every module is validated by an independent property or a hand-computed
reference; the test suite encodes 24 such checks, all passing.

---

## 2. Architecture

```
finance_toolkit/
  three_statement.py     Linked IS / BS / CF model with balance-sheet audit
  valuation.py           WACC, CAPM, DCF (Gordon & exit-multiple), sensitivity
  capital_budgeting.py   NPV, IRR, MIRR, payback, PI, EAA, project appraisal
  ratios.py              Liquidity/leverage/efficiency/profitability + DuPont
  variance_analysis.py   Budget-vs-actual + price/volume & rate/efficiency
tests/                   24 cross-validation tests
examples/                End-to-end FP&A workflow on a sample company
```

The only dependencies are NumPy and SciPy.

---

## 3. Modules

### 3.1 Three-Statement Model (`three_statement.py`)

A driver-based five-statement projection built from revenue growth, margins,
working-capital days (DSO/DIO/DPO), capex, depreciation, financing and payout
assumptions. It rolls forward PP&E, debt and equity, derives working capital
from activity days, and constructs the cash-flow statement from net income,
non-cash charges and working-capital movements.

**Consistency guarantees, checked in code and tests:**
- Assets = Liabilities + Equity in every forecast year (audit raises otherwise);
- the period change in balance-sheet cash equals the net change on the
  cash-flow statement;
- retained earnings increase by net income less dividends.

*Result:* on the sample company, revenue grows 3,000 → 4,527 over five years,
free cash flow is positive and rising, and **the balance sheet ties every
year**.

### 3.2 Valuation (`valuation.py`)

Enterprise-value DCF with:
- **CAPM** cost of equity and **WACC**;
- terminal value by **Gordon growth** or **exit multiple**;
- **mid-year discounting convention**;
- an **EV → equity bridge** and implied share price;
- a **WACC × terminal-growth sensitivity grid** (the standard "football
  field").

*Result:* WACC of 9.16%, enterprise value ≈ 5,874, with the terminal value
representing 76% of EV — a realistic proportion that the sensitivity table
then stress-tests.

### 3.3 Capital Budgeting (`capital_budgeting.py`)

Project appraisal: **NPV, IRR** (Newton with a bisection fallback for
robustness), **MIRR** (realistic reinvestment), simple and **discounted
payback**, **profitability index**, and **equivalent annual annuity** for
comparing unequal-life projects. A single `appraise()` call returns the full
decision set with an ACCEPT/REJECT verdict.

*Validation:* NPV evaluated at the computed IRR is zero to 1e-6 (the defining
property); PI > 1 exactly when NPV > 0; MIRR lies below IRR as expected.

### 3.4 Ratio Analysis (`ratios.py`)

The diagnostic suite: liquidity (current/quick/cash), leverage
(debt/equity, debt/assets, interest coverage), efficiency (asset & inventory
turnover, DSO, DIO), profitability (gross/operating/net margin, ROA, ROE),
and a **DuPont decomposition** of ROE into margin × turnover × leverage.

*Validation:* the DuPont product reproduces ROE exactly; margin ordering
(gross > operating > net) and quick < current hold by construction.

### 3.5 Variance Analysis (`variance_analysis.py`)

The monthly FP&A discipline: budget-vs-actual reporting with
favourable/unfavourable flagging, plus standard-costing decompositions —
**revenue variance** into price and volume components, and **cost variance**
into rate and efficiency components — and a **flexible budget** recast at
actual volume.

*Validation:* each decomposition sums exactly to the total variance; F/U flags
follow the correct sign convention for revenue vs cost lines.

---

## 4. Integrated Workflow

`examples/demo_fpa_workflow.py` runs the modules as one pipeline on a sample
manufacturer: it builds the operating model, feeds the model's free cash flows
and net-debt position directly into the DCF, appraises a capacity-expansion
project against the derived WACC, computes ratios from the year-1 financials,
and produces a variance report — mirroring how these tools are used together
in practice.

---

## 5. Validation Philosophy

Financial models fail silently — a broken link still produces numbers. This
toolkit mitigates that with layered checks:

1. **Accounting identities** — the balance sheet ties; cash flow reconciles;
   equity rolls forward correctly.
2. **Definitional properties** — NPV(IRR) = 0; DuPont product = ROE; variance
   components sum to the total.
3. **Monotonicity** — lower WACC raises value; higher confidence/hurdle
   changes outcomes in the expected direction.
4. **Cross-module consistency** — the DCF consumes the three-statement model's
   own outputs, so an error upstream surfaces downstream.

All encoded in `tests/test_toolkit.py` (24 tests).

---

## 6. Limitations & Extensions

1. **Single-scenario drivers.** A scenario/Monte-Carlo layer over the
   assumptions would turn point estimates into distributions.
2. **No explicit debt schedule / circularity.** Interest is on opening debt;
   a full cash-sweep revolver with interest circularity would add realism.
3. **Valuation.** An LBO module and comparable-company multiples would
   complement the intrinsic DCF.
4. **Reporting.** Output is tabular text; an Excel/PDF export layer would make
   it presentation-ready for stakeholders.

---

## 7. Reproducing

```bash
pip install numpy scipy pytest

# Each module has a self-demo
python finance_toolkit/three_statement.py
python finance_toolkit/valuation.py
python finance_toolkit/capital_budgeting.py
python finance_toolkit/ratios.py
python finance_toolkit/variance_analysis.py

# Full integrated workflow
python examples/demo_fpa_workflow.py

# Test suite (24 cross-validation tests)
python -m pytest tests/ -v
```

Tested on Python 3.12, NumPy 2.x, SciPy 1.x.

---

## References

- Koller, Goedhart & Wessels (2020). *Valuation: Measuring and Managing the
  Value of Companies*, 7th ed. (McKinsey).
- Damodaran, A. (2012). *Investment Valuation*, 3rd ed.
- Brealey, Myers & Allen (2020). *Principles of Corporate Finance*, 13th ed.
- Horngren, Datar & Rajan (2015). *Cost Accounting: A Managerial Emphasis.*
- Palepu, Healy & Peek (2019). *Business Analysis and Valuation.*

---

**Dylan Baker** — Corporate Finance / FP&A
