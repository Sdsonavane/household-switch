def monthly_repayment(principal, annual_rate, years):
    """Monthly principal-and-interest repayment."""
    n = years * 12          # number of monthly payments
    r = annual_rate / 12    # interest rate per month
    if r == 0:
        return principal / n
    return principal * r / (1 - (1 + r) ** -n)


def balance_after(principal, annual_rate, years, months_paid):
    """How much is still owed after some monthly repayments."""
    r = annual_rate / 12
    repayment = monthly_repayment(principal, annual_rate, years)
    balance = principal
    for month in range(months_paid):
        interest = balance * r
        balance = balance + interest - repayment
    return balance


def interest_paid(principal, annual_rate, years, months_paid):
    """How much of the money paid so far was interest."""
    total_paid = monthly_repayment(principal, annual_rate, years) * months_paid
    loan_reduced_by = principal - balance_after(principal, annual_rate, years, months_paid)
    return total_paid - loan_reduced_by


def cost_over_years(principal, annual_rate, years, compare_years, upfront_fees=0, fees_per_year=0):
    """Real cost of a loan over the next few years: interest plus fees."""
    interest = interest_paid(principal, annual_rate, years, compare_years * 12)
    fees = upfront_fees + fees_per_year * compare_years
    return interest + fees


def add_up_fees(amounts):
    """Return (total, complete). complete is False if any fee is unknown."""
    known = [a for a in amounts if a is not None]
    complete = len(amounts) > 0 and len(known) == len(amounts)
    return sum(known), complete


def fixed_then_variable_interest(principal, fixed_rate, fixed_months, variable_rate, years, compare_years):
    """Interest paid when a fixed rate changes to a variable rate partway through."""
    months = compare_years * 12
    if fixed_months >= months:
        return interest_paid(principal, fixed_rate, years, months)
    fixed_part = interest_paid(principal, fixed_rate, years, fixed_months)
    still_owed = balance_after(principal, fixed_rate, years, fixed_months)
    years_left = years - fixed_months / 12
    variable_part = interest_paid(still_owed, variable_rate, years_left, months - fixed_months)
    return fixed_part + variable_part


def comparison_rate(first_rate, first_months, later_rate, start_fees=0, fees_per_year=0, leave_fees=0):
    """One yearly rate that includes the fees, on the standard $150,000 loan over 25 years."""
    loan, years = 150_000, 25
    still_owed = balance_after(loan, first_rate, years, first_months)
    first_payment = monthly_repayment(loan, first_rate, years)
    later_payment = monthly_repayment(still_owed, later_rate, years - first_months / 12)

    payments = [first_payment] * first_months + [later_payment] * (years * 12 - first_months)
    payments = [payment + fees_per_year / 12 for payment in payments]
    payments[-1] += leave_fees

    low, high = 0, 0.30
    for _ in range(50):
        guess = (low + high) / 2
        balance = loan - start_fees
        for payment in payments:
            balance = balance * (1 + guess / 12) - payment
        if balance > 0:
            high = guess
        else:
            low = guess
    return guess


def estimate_later_rate(first_rate, first_months, published_rate, start_fees=0, fees_per_year=0, leave_fees=0):
    """Estimate the variable rate after a fixed term, from the bank's published comparison rate."""
    low, high = 0, 0.30
    for _ in range(40):
        guess = (low + high) / 2
        result = comparison_rate(first_rate, first_months, guess, start_fees, fees_per_year, leave_fees)
        if result > published_rate:
            high = guess
        else:
            low = guess
    return guess


if __name__ == "__main__":
    current = cost_over_years(600_000, 0.0640, 30, 5)
    new = cost_over_years(600_000, 0.0589, 30, 5, upfront_fees=600, fees_per_year=395)
    print("Current loan costs:", round(current))
    print("New loan costs:", round(new))
    print("You save:", round(current - new))
