"""Taiwan mortgage payments (with 寬限期) and an income tax (綜所稅) estimate, computed locally."""

from .income_tax import (
    NOT_COUNTED,
    YEARS,
    TaxInputError,
    TaxYear,
    bracket_tax,
    current_tax_year,
    estimate,
    estimate_from_salary,
    normalize_tax_year,
)
from .loan_math import MAX_RATE, MAX_YEARS, LoanResult, LoanTerms, compute, in_wan, level_payment

__all__ = [
    "LoanTerms", "LoanResult", "level_payment", "compute", "in_wan", "MAX_YEARS", "MAX_RATE",
    "TaxYear", "YEARS", "NOT_COUNTED", "current_tax_year", "bracket_tax", "estimate",
    "estimate_from_salary", "normalize_tax_year", "TaxInputError",
]
