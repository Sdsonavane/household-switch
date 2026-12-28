import pytest
from calculator import monthly_repayment, balance_after, interest_paid, cost_over_years, add_up_fees


def test_monthly_repayment():
    assert monthly_repayment(500_000, 0.06, 30) == pytest.approx(2997.75, abs=0.01)


def test_loan_is_paid_off_at_the_end():
    assert balance_after(500_000, 0.06, 30, 360) == pytest.approx(0, abs=0.01)


def test_interest_in_first_year():
    assert interest_paid(500_000, 0.06, 30, 12) == pytest.approx(29832.97, abs=0.01)


def test_small_loan_is_not_worth_switching():
    current = cost_over_years(50_000, 0.0640, 30, 5)
    new = cost_over_years(50_000, 0.0589, 30, 5, upfront_fees=600, fees_per_year=395)
    assert new > current


def test_fees_are_added_exactly():
    without_fees = cost_over_years(600_000, 0.0589, 30, 5)
    with_fees = cost_over_years(600_000, 0.0589, 30, 5, upfront_fees=600, fees_per_year=395)
    assert with_fees - without_fees == pytest.approx(600 + 395 * 5)


def test_zero_interest_loan():
    assert monthly_repayment(360_000, 0, 30) == 1000


def test_add_up_fees():
    assert add_up_fees([600, 100]) == (700, True)
    assert add_up_fees([200, None]) == (200, False)
    assert add_up_fees([None]) == (0, False)
    assert add_up_fees([]) == (0, False)
