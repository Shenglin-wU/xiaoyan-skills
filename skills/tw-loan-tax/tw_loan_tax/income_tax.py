"""Taiwan comprehensive income tax (綜合所得稅), estimated locally from the published figures.

Ported from 小言 AI. Looking 「月薪 5 萬，一年所得稅大概要繳多少」 up on the web mixed tax
years and assumed a 14-month salary. The figures are public and change once a year, so
they live here, each year exactly as the Ministry of Finance announced it.

Only the common case is modelled: salaries plus other income, exemptions, the standard
deduction, the salary special deduction, the basic-living-cost difference, and for a
married couple the cheapest of joint filing and taxing either spouse's salary separately.
Itemised deductions and the other special deductions (rent, preschool children, long-term
care, disability, savings) are not, and every result says so rather than pretend.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Optional


@dataclass(frozen=True)
class TaxYear:
    exemption: int            # 免稅額, per person
    exemption_70: int         # 年滿 70 歲
    standard_single: int      # 標準扣除額
    standard_married: int
    salary_deduction: int     # 薪資所得特別扣除額, per earner, capped at the salary
    basic_living: int         # 每人基本生活費
    basic_living_announced: bool
    # (upper bound of net income, rate, 累進差額); the last bound is None
    brackets: tuple


# 財政部公告: 114年度 (filed May 2026) and 115年度 (filed May 2027).
# 115年度's 基本生活費 is announced late in the year; until then the 114年度 amount stands
# in for it and every result says so.
YEARS: dict[int, TaxYear] = {
    114: TaxYear(97_000, 145_500, 131_000, 262_000, 218_000, 213_000, True,
                 ((590_000, 0.05, 0), (1_330_000, 0.12, 41_300), (2_660_000, 0.20, 147_700),
                  (4_980_000, 0.30, 413_700), (None, 0.40, 911_700))),
    115: TaxYear(101_000, 151_500, 136_000, 272_000, 227_000, 213_000, False,
                 ((610_000, 0.05, 0), (1_380_000, 0.12, 42_700), (2_770_000, 0.20, 153_100),
                  (5_190_000, 0.30, 430_100), (None, 0.40, 949_100))),
}

NOT_COUNTED = "列舉扣除、房租、幼兒學前、長照、身障、儲蓄投資等扣除額，以及勞退自提"


def current_tax_year(today: Optional[date] = None) -> int:
    """The year whose income is being earned now (民國年), filed the following May."""
    return (today or date.today()).year - 1911


def bracket_tax(net: int, year: TaxYear) -> tuple[int, float]:
    for bound, rate, diff in year.brackets:
        if bound is None or net <= bound:
            return max(0, round(net * rate - diff)), rate
    return 0, 0.0  # unreachable: the last bracket has no bound


def estimate(*, year: int, salary: int, other_income: int = 0, married: bool = False,
             spouse_salary: int = 0, dependents: int = 0, elderly: int = 0) -> dict:
    """One household's tax for one year. Amounts are whole NT dollars per year."""
    y = YEARS[year]
    people = 1 + (1 if married else 0) + max(0, dependents)
    elderly = min(max(0, elderly), people)
    exemption = y.exemption * (people - elderly) + y.exemption_70 * elderly
    standard = y.standard_married if married else y.standard_single
    basic_diff = max(0, y.basic_living * people - (exemption + standard))
    self_ded = min(salary, y.salary_deduction)
    spouse_ded = min(spouse_salary, y.salary_deduction) if married else 0
    total_income = salary + other_income + (spouse_salary if married else 0)

    joint_net = max(0, total_income - exemption - standard - self_ded - spouse_ded - basic_diff)
    joint_tax, joint_rate = bracket_tax(joint_net, y)
    best = {"method": "合併計稅", "net_income": joint_net, "tax": joint_tax, "rate": joint_rate}

    if married and salary and spouse_salary:
        # 薪資分開計稅: one spouse's salary, less its own deduction and that spouse's
        # exemption, is taxed on its own; the rest stays joint. The system picks the cheaper.
        for who, wage, ded in (("配偶薪資分開計稅", spouse_salary, spouse_ded),
                               ("本人薪資分開計稅", salary, self_ded)):
            part_net = max(0, wage - ded - y.exemption)
            part_tax, _ = bracket_tax(part_net, y)
            rest_net = max(0, total_income - wage - (exemption - y.exemption) - standard
                           - (self_ded + spouse_ded - ded) - basic_diff)
            rest_tax, rest_rate = bracket_tax(rest_net, y)
            if part_tax + rest_tax < best["tax"]:
                best = {"method": who, "net_income": rest_net + part_net,
                        "tax": part_tax + rest_tax, "rate": rest_rate}

    return {
        "year": year, "filed_in": year + 1912, "income_year": year + 1911,
        "total_income": total_income, "exemption": exemption, "standard_deduction": standard,
        "salary_deduction": self_ded + spouse_ded, "basic_living_difference": basic_diff,
        "basic_living_estimated": not y.basic_living_announced, **best,
    }


# ── from 小言's income_tax_estimate tool: the pure part of its argument handling ──

class TaxInputError(ValueError):
    """An estimate that cannot be made from what was given. ``code`` says which:
    "unknown_tax_year", "bad_number" or "no_income"."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def normalize_tax_year(year) -> Optional[int]:
    """A tax year as 民國年: 115 -> 115, 2026 -> 115 (a Western year said), None/"" -> None.
    Raises TaxInputError("unknown_tax_year") for something that is not a year."""
    if year in (None, ""):
        return None
    try:
        y = int(year)
    except (TypeError, ValueError):
        raise TaxInputError("unknown_tax_year", f"{year!r} 不是年度。") from None
    return y - 1911 if y > 1911 else y


def _num(value, name: str) -> int:
    if value is None or value == "":
        return 0
    try:
        return max(0, int(round(float(str(value).replace(",", "").strip() or 0))))
    except (TypeError, ValueError):
        raise TaxInputError("bad_number", f"{name} 不是數字：{value!r}") from None


def estimate_from_salary(*, year=None, monthly_salary=None, months=None, annual_salary=None,
                         other_income=None, married: bool = False, spouse_annual_salary=None,
                         dependents=None, elderly=None, today: Optional[date] = None) -> dict:
    """`estimate` from the way people say it: a monthly salary times the months paid
    (12 unless a year-end bonus was said), or an annual salary; the year as 民國 or 西元
    (default: the year whose income is being earned now). Numbers may be strings with
    thousands commas. Raises TaxInputError for an unknown year, a value that is not a
    number, or no income at all. The result also carries "months" and "notes"."""
    y = normalize_tax_year(year) or current_tax_year(today)
    if y not in YEARS:
        known = "、".join(f"{k}年度" for k in sorted(YEARS))
        raise TaxInputError("unknown_tax_year", f"{y}年度的稅額標準沒有，目前有的是{known}。")
    fields = {"monthly_salary": monthly_salary, "months": months, "annual_salary": annual_salary,
              "other_income": other_income, "spouse_annual_salary": spouse_annual_salary,
              "dependents": dependents, "elderly": elderly}
    n = {k: _num(v, k) for k, v in fields.items()}
    paid_months = n["months"] or 12
    salary = n["annual_salary"] or n["monthly_salary"] * paid_months
    if not salary and not n["other_income"]:
        raise TaxInputError("no_income", "沒有收入金額（monthly_salary 或 annual_salary）。")
    r = estimate(year=y, salary=salary, other_income=n["other_income"], married=bool(married),
                 spouse_salary=n["spouse_annual_salary"], dependents=n["dependents"],
                 elderly=n["elderly"])
    notes = [f"沒算進：{NOT_COUNTED}"]
    # The basic living cost only changes the result for a household it can exceed.
    if r["basic_living_estimated"] and (r["basic_living_difference"] or married or n["dependents"]):
        notes.append(f"{y}年度的基本生活費還沒公告，先用上一年度的金額")
    r["months"] = paid_months if not n["annual_salary"] else None
    r["notes"] = notes
    return r
