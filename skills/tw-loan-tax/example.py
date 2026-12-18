"""Demo: a mortgage and an income tax estimate, computed locally."""

import tw_loan_tax as t

terms = t.LoanTerms(price=12_500_000, ratio=0.8, annual_rate=0.021, years=30)
r = t.compute(terms)
print(f"總價 {t.in_wan(terms.price)}，貸 8 成（{t.in_wan(terms.principal)}），利率 2.1%，30 年")
print(f"  每月本息 {r.monthly_payment:,.0f} 元，自備款 {t.in_wan(terms.down_payment)}，"
      f"總利息 {t.in_wan(r.total_interest)}")

g = t.compute(t.LoanTerms(12_500_000, 0.8, 0.021, 30, grace_years=3))
print(f"  有 3 年寬限期：前 3 年每月 {g.grace_monthly_payment:,.0f} 元（只繳息），"
      f"之後每月 {g.monthly_payment:,.0f} 元，總利息 {t.in_wan(g.total_interest)}")

tax = t.estimate_from_salary(year=115, monthly_salary=50_000)
print(f"115年度，月薪 5 萬 × 12 個月：所得淨額 {tax['net_income']:,} 元，"
      f"應納稅額約 {tax['tax']:,} 元（{tax['filed_in']} 年 5 月申報）")
print("  注意：這是估算，不是報稅建議。" + tax["notes"][0])
