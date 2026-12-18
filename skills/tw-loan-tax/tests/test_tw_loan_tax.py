"""Mortgage arithmetic and the income tax estimate, against hand-worked figures."""

from __future__ import annotations

from datetime import date

import pytest

import tw_loan_tax as t
from tw_loan_tax import income_tax, loan_math


# ── mortgage (ported) ─────────────────────────────────────────────────────────
def test_the_level_payment_is_the_standard_formula():
    """1,000萬 at 2.1% over 30 years is about 37,469 a month."""
    monthly = loan_math.level_payment(10_000_000, 0.021 / 12, 360)
    assert 37_400 <= monthly <= 37_540


def test_a_zero_rate_is_not_a_division_by_zero():
    assert loan_math.level_payment(1_200_000, 0.0, 120) == 10_000


def test_no_months_is_no_payment():
    assert loan_math.level_payment(1_000_000, 0.01, 0) == 0.0


def test_the_grace_period_pays_interest_only_and_costs_more_overall():
    plain = loan_math.compute(loan_math.LoanTerms(12_500_000, 0.8, 0.021, 30))
    graced = loan_math.compute(loan_math.LoanTerms(12_500_000, 0.8, 0.021, 30, grace_years=3))
    assert graced.grace_monthly_payment == pytest.approx(10_000_000 * 0.021 / 12, rel=1e-6)
    assert graced.monthly_payment > plain.monthly_payment, "the rest is repaid in fewer years"
    assert graced.total_interest > plain.total_interest, "nothing is free"


def test_the_principal_is_never_reported_as_repaid_during_the_grace_period():
    graced = loan_math.compute(loan_math.LoanTerms(10_000_000, 1.0, 0.02, 20, grace_years=3))
    assert any("本金" in note for note in graced.notes)


def test_the_everyday_question_to_the_dollar():
    """1250萬, 貸八成, 2.1%, 30 年: 37,464 a month, 250萬 down."""
    r = t.compute(t.LoanTerms(12_500_000, 0.8, 0.021, 30))
    assert round(r.monthly_payment) == 37_464
    out = r.public()
    assert out["monthly_payment"] == 37_464 and out["down_payment"] == 2_500_000
    assert out["principal"] == 10_000_000 and out["loan_ratio"] == 80 and out["grace_monthly_payment"] == 0
    assert out["total_paid"] == round(r.monthly_payment * 360)
    assert out["total_interest"] == out["total_paid"] - 10_000_000


def test_nothing_borrowed_is_nothing_owed():
    r = t.compute(t.LoanTerms(10_000_000, 0.0, 0.02, 30))
    assert r.monthly_payment == 0 and r.total_interest == 0


def test_a_grace_period_as_long_as_the_loan_leaves_a_year_to_repay():
    r = t.compute(t.LoanTerms(1_200_000, 1.0, 0.0, 2, grace_years=5))
    assert r.monthly_payment == pytest.approx(100_000)        # 12 months of repayment


@pytest.mark.parametrize("amount,said", [
    (12_500_000, "1,250 萬"), (2_500_000, "250 萬"), (15_000, "1.5 萬"), (9_999, "9,999 元"),
])
def test_money_in_wan(amount, said):
    assert t.in_wan(amount) == said


# ── income tax (ported from the tool's tests) ─────────────────────────────────
def test_a_single_salary_is_taxed_by_the_announced_figures():
    # 115年度: 600,000 - 101,000 - 136,000 - 227,000 = 136,000 net, 5% = 6,800
    r = t.estimate_from_salary(monthly_salary=50000, year=115)
    assert r["net_income"] == 136_000 and r["tax"] == 6_800 and r["months"] == 12
    assert r["filed_in"] == 2027 and r["income_year"] == 2026
    assert not any("基本生活費還沒公告" in n for n in r["notes"]) and "沒算進" in r["notes"][0]
    family = t.estimate_from_salary(monthly_salary=40000, married=True, dependents=2, year=115)
    assert any("基本生活費還沒公告" in n for n in family["notes"]) and family["basic_living_difference"] > 0
    # 114年度: 600,000 - 97,000 - 131,000 - 218,000 = 154,000 net, 5% = 7,700
    old = t.estimate_from_salary(monthly_salary=50000, year=114)
    assert old["tax"] == 7_700 and not any("基本生活費還沒公告" in n for n in old["notes"])
    # A year-end bonus is only counted when it was said.
    assert t.estimate_from_salary(monthly_salary=50000, months=14, year=115)["total_income"] == 700_000


def test_brackets_and_progressive_difference():
    y = income_tax.YEARS[115]
    assert income_tax.bracket_tax(610_000, y) == (30_500, 0.05)
    assert income_tax.bracket_tax(1_000_000, y)[0] == 120_000 - 42_700
    assert income_tax.bracket_tax(6_000_000, y)[0] == 2_400_000 - 949_100
    # Each 累進差額 makes the tax continuous at the bracket bound.
    for year in income_tax.YEARS.values():
        for (bound, rate, diff), (_, next_rate, next_diff) in zip(year.brackets, year.brackets[1:]):
            assert round(bound * rate - diff) == round(bound * next_rate - next_diff)


def test_a_married_couple_pays_the_cheaper_method():
    r = t.estimate_from_salary(annual_salary=2_000_000, married=True,
                               spouse_annual_salary=1_200_000, year=115)
    joint = income_tax.estimate(year=115, salary=2_000_000, married=True, spouse_salary=0)
    assert r["tax"] > 0 and r["months"] is None
    assert r["method"] in ("合併計稅", "配偶薪資分開計稅", "本人薪資分開計稅")
    # Separate taxation never costs more than joint filing.
    all_joint_net = max(0, 3_200_000 - 202_000 - 272_000 - 454_000)
    assert r["tax"] <= income_tax.bracket_tax(all_joint_net, income_tax.YEARS[115])[0]
    assert joint["tax"] < r["tax"]


def test_what_it_cannot_estimate_is_said():
    with pytest.raises(t.TaxInputError) as e:
        t.estimate_from_salary(monthly_salary=50000, year=99)
    assert e.value.code == "unknown_tax_year"
    assert t.estimate_from_salary(monthly_salary=50000, year=2026)["year"] == 115
    with pytest.raises(t.TaxInputError) as e:
        t.estimate_from_salary()
    assert e.value.code == "no_income"
    with pytest.raises(t.TaxInputError) as e:
        t.estimate_from_salary(monthly_salary="很多")
    assert e.value.code == "bad_number"
    # Low income: nothing is owed, and that is a real answer, not a failure.
    assert t.estimate_from_salary(monthly_salary=28000, year=115)["tax"] == 0


def test_amounts_may_be_written_with_commas():
    assert t.estimate_from_salary(monthly_salary="50,000", year="115")["tax"] == 6_800


def test_the_elderly_get_the_larger_exemption():
    young = t.estimate(year=115, salary=1_500_000, dependents=1)
    old = t.estimate(year=115, salary=1_500_000, dependents=1, elderly=1)
    assert old["exemption"] - young["exemption"] == 151_500 - 101_000
    # Here the basic-living-cost difference already covered the gap: the larger exemption
    # only shrinks that difference, the tax stays the same.
    assert old["basic_living_difference"] == young["basic_living_difference"] - 50_500
    assert old["tax"] == young["tax"]
    single_old = t.estimate(year=115, salary=1_500_000, elderly=1)
    assert single_old["tax"] < t.estimate(year=115, salary=1_500_000)["tax"]


def test_tax_years():
    assert t.current_tax_year(date(2026, 12, 18)) == 115
    assert t.estimate_from_salary(monthly_salary=50000, today=date(2026, 6, 1))["year"] == 115
    assert t.normalize_tax_year(None) is None and t.normalize_tax_year("") is None
    assert t.normalize_tax_year(114) == 114 and t.normalize_tax_year("2025") == 114
    with pytest.raises(t.TaxInputError):
        t.normalize_tax_year("去年")
