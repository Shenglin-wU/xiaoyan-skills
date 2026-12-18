# Taiwan mortgage calculator and income tax estimate (tw-loan-tax)

[中文](README.md) | **English**

Computes, locally in Python, the monthly payment on a mortgage (including a grace period) and an estimate of Taiwan's consolidated income tax (綜合所得稅). Nothing is looked up online and no AI does the arithmetic in its head.

> **Important: the income tax result is only an "estimate", not tax advice.** The tax figures are those announced by the Ministry of Finance (財政部) for **tax year 114** (2025 income, filed in May 2026) and **tax year 115** (2026 income, filed in May 2027). Tax years are counted in ROC years (民國). The "basic living cost" (基本生活費) for tax year 115 has not been announced yet, so the tax year 114 amount (NT$213,000) is used for now and the result says so. For an actual tax return, rely on the Ministry of Finance's filing software and announcements.

## What it does

**Mortgages**
- The monthly payment of a level-payment (等額本息, equal principal-and-interest) loan (the standard annuity formula; a 0% rate works too).
- Grace period (寬限期): the interest-only monthly payment during the grace period, the monthly payment after it ends, total interest and total paid.
- Total price × loan-to-value ratio (貸款成數) → loan amount and down payment.
- Amounts said in 萬 (ten thousand): `12_500_000` → "1,250 萬".

**Consolidated income tax**
- Salary + other income, less exemptions (higher for people aged 70 or over), the standard deduction, the special deduction for salary income, and the basic-living-cost difference; then the progressive rates and progressive difference are applied.
- For married couples it compares "joint taxation" (合併計稅), "spouse's salary taxed separately" (配偶薪資分開計稅) and "own salary taxed separately" (本人薪資分開計稅) and takes the lowest (the same as the tax filing system does).
- Estimates from "monthly salary × number of months" or "annual salary"; the tax year can be written as an ROC year (115) or a Western year (2026).

Uses only the Python standard library.

## Where to use it

- Estate agents, land administration agents (代書) and personal-finance tools that need to work out a monthly payment or down payment quickly.
- Chatbots or voice assistants asked "how much tax do I pay a year on a monthly salary of 50,000?".
- Anywhere you do not want an AI model to do the sums itself: the program computes the numbers and the model only reports them.

## Install

Put the `tw_loan_tax/` folder into your project. There are no dependencies (`requirements.txt` is empty).

## Quick start

```python
import tw_loan_tax as t

r = t.compute(t.LoanTerms(price=12_500_000, ratio=0.8, annual_rate=0.021, years=30))
round(r.monthly_payment)              # 37464
t.in_wan(r.terms.down_payment)        # '250 萬'

tax = t.estimate_from_salary(year=115, monthly_salary=50_000)
tax["net_income"], tax["tax"]         # (136000, 6800)
```

Run the example: `python example.py`

## API

### Mortgages (`tw_loan_tax.loan_math`)

- `LoanTerms(price, ratio, annual_rate, years, grace_years=0)`
  `price` is the total price (NT$), `ratio` the loan-to-value ratio (0–1; 80% = 0.8), `annual_rate` the annual interest rate (0–1; 2.1% = 0.021), `years` the term, `grace_years` the length of the grace period in years. Properties: `principal` (loan amount) and `down_payment`.
- `level_payment(principal, monthly_rate, months) -> float`
  The level monthly payment. Example: `level_payment(1_200_000, 0.0, 120)` → `10000.0`. `months <= 0` returns 0.
- `compute(terms) -> LoanResult`
  `LoanResult` has `monthly_payment` (after the grace period), `grace_monthly_payment` (during the grace period, interest only), `total_interest`, `total_paid` and `notes` (with a grace period, a reminder that no principal is being repaid). `result.public()` returns a rounded dict, for example `{'monthly_payment': 37464, 'down_payment': 2500000, 'loan_ratio': 80, ...}`. The grace period can be at most the term minus 1 year.
- `in_wan(amount) -> str`: `in_wan(15_000)` → `'1.5 萬'`, `in_wan(9_999)` → `'9,999 元'`.
- `MAX_YEARS = 40`, `MAX_RATE = 0.30`: sensible upper limits for callers to check input against (`compute` itself does not check them).

### Consolidated income tax (`tw_loan_tax.income_tax`)

- `estimate(*, year, salary, other_income=0, married=False, spouse_salary=0, dependents=0, elderly=0) -> dict`
  `year` is the ROC tax year (it must be in `YEARS`); amounts are whole NT$ per year. `dependents` excludes yourself and your spouse; `elderly` is the number of people in the household aged 70 or over. Example return value:
  `{'year': 115, 'filed_in': 2027, 'income_year': 2026, 'total_income': 600000, 'exemption': 101000, 'standard_deduction': 136000, 'salary_deduction': 227000, 'basic_living_difference': 0, 'basic_living_estimated': True, 'method': '合併計稅', 'net_income': 136000, 'tax': 6800, 'rate': 0.05}`
- `estimate_from_salary(*, year=None, monthly_salary=None, months=None, annual_salary=None, other_income=None, married=False, spouse_annual_salary=None, dependents=None, elderly=None, today=None) -> dict`
  Estimates from the way ordinary people put it: with no year-end bonus mentioned it is 12 months; with an annual salary the annual salary is used; the tax year can be 115 or 2026, and when none is given it is the tax year of this year's income. Numbers may be strings with thousands-separator commas. Returns the result of `estimate` plus `months` and `notes` (what was not counted, and whether the basic living cost is a placeholder value). When it cannot estimate, it raises `TaxInputError`, whose `code` is `"unknown_tax_year"`, `"bad_number"` or `"no_income"`.
- `bracket_tax(net, year: TaxYear) -> (tax, rate)`: applies the progressive rates to net taxable income. Example: `bracket_tax(610_000, YEARS[115])` → `(30500, 0.05)`.
- `current_tax_year(today=None) -> int`: which ROC tax year today's income belongs to (2026 → 115).
- `normalize_tax_year(year) -> int | None`: `2025` → `114`, `115` → `115`, `None` → `None`.
- `YEARS`: the `TaxYear` for each year (exemption, standard deduction, salary deduction, basic living cost, rate brackets).
- `NOT_COUNTED`: text describing what is not calculated.

## Limits and caveats

- **Only an estimate, not tax advice.** It handles the common cases only: salary and other income, exemptions, the standard deduction, the special salary deduction, the basic-living-cost difference, and taxing a couple's salaries separately. **Not counted**: itemised deductions, and special deductions such as rent, preschool children, long-term care, disability, and savings and investment; nor voluntary labour pension contributions (勞退自提), separate taxation of dividends, or the alternative minimum tax (最低稅負制).
- Only the figures for tax years 114 and 115 are included; any other year raises `unknown_tax_year`. Each year, after the Ministry of Finance announces new figures, an entry has to be added to `YEARS`.
- The basic living cost for tax year 115 has not been announced, so tax year 114's NT$213,000 is used for now, and `basic_living_estimated` in the result is `True`.
- Mortgages are level-payment only: no equal-principal (等額本金) repayment, stepped rates, floating-rate changes, fees or insurance.
- All amounts are in New Taiwan dollars (元).

## Running the tests

From the repo root:

```
python -m pytest skills/tw-loan-tax
```

Or inside this folder: `python -m pytest`

## Origin and licence

This skill comes from the "小言 AI" (Xiaoyan AI) project and is released under the MIT licence. `estimate_from_salary` / `normalize_tax_year` are taken from the argument-handling part of 小言 AI's income tax tool that does not depend on other modules. The tax figures are the Ministry of Finance's announced figures for tax years 114 and 115.
