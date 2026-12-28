import pytest
from calculator import (
    monthly_repayment,
    balance_after,
    interest_paid,
    cost_over_years,
    add_up_fees,
    fixed_then_variable_interest,
    comparison_rate,
    estimate_later_rate,
)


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


def test_fixed_then_variable_interest():
    # Same rate before and after, so it matches a normal loan
    same_rate = fixed_then_variable_interest(600_000, 0.06, 24, 0.06, 30, 5)
    assert same_rate == pytest.approx(interest_paid(600_000, 0.06, 30, 60))

    # Fixed for 7 years, so the 9% variable rate is never used
    all_fixed = fixed_then_variable_interest(600_000, 0.06, 84, 0.09, 30, 5)
    assert all_fixed == pytest.approx(interest_paid(600_000, 0.06, 30, 60))

    # Fixed for 2 years, then a higher rate for 3 years
    rate_jumps = fixed_then_variable_interest(600_000, 0.0682, 24, 0.0858, 30, 5)
    assert rate_jumps == pytest.approx(230_022, abs=1)


def test_comparison_rate():
    # No fees and no rate change, so it equals the loan's own rate
    assert comparison_rate(0.0694, 0, 0.0694) == pytest.approx(0.0694, abs=0.00001)

    # Westpac Rocket without the package: the bank publishes 9.37%
    assert comparison_rate(0.0923, 0, 0.0923, 700, 96, 350) == pytest.approx(0.0937, abs=0.0002)

    # A leave fee makes the loan cost more, so the rate goes up
    assert comparison_rate(0.0694, 0, 0.0694, leave_fees=400) > 0.06944

    # ANZ fixed for 2 years, then 7.74%: the bank publishes 7.54%
    assert comparison_rate(0.0674, 24, 0.0774) == pytest.approx(0.0754, abs=0.0002)


def test_estimate_later_rate():
    # Round trip: turn 8.6% into a comparison rate, then get 8.6% back
    published = comparison_rate(0.0682, 24, 0.086, 200, 395, 350)
    estimate = estimate_later_rate(0.0682, 24, published, 200, 395, 350)
    assert estimate == pytest.approx(0.086, abs=0.00001)
