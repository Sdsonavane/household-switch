import duckdb

from calculator import cost_over_years
from loan_fees import DB, one_off_fees, yearly_fees


def read_rate(con, product_name, rate, purpose, lvr):
    """Return (product_id, rate, needs_package) for a variable, principal-and-interest rate."""
    lvr = round(lvr, 4)   # 4 decimals = 0.01%, so nobody falls between two tiers
    return con.execute("""
        SELECT product_id, rate, needs_package FROM rates
        WHERE product_name = ? AND rate = ? AND loan_purpose = ?
          AND rate_type = 'VARIABLE' AND repayment_type = 'PRINCIPAL_AND_INTEREST'
          AND round(lvr_min, 4) <= ? AND (lvr_max >= ? OR lvr_max IS NULL)
    """, [product_name, rate, purpose, lvr, lvr]).fetchone()


def switch_saving(con, old, new, loan_left, years_left, compare_years=5):
    """Return (saving, complete) for moving from the old rate to the new one."""
    old_id, old_rate, old_package = old
    new_id, new_rate, new_package = new

    leave, leave_ok = one_off_fees(con, old_id, "leave", old_package)
    start, start_ok = one_off_fees(con, new_id, "start", new_package)
    old_yearly, old_ok = yearly_fees(con, old_id, old_package)
    new_yearly, new_ok = yearly_fees(con, new_id, new_package)

    stay = cost_over_years(loan_left, old_rate, years_left, compare_years, fees_per_year=old_yearly)
    switch = cost_over_years(loan_left, new_rate, years_left, compare_years,
                             upfront_fees=leave + start, fees_per_year=new_yearly)
    return stay - switch, leave_ok and start_ok and old_ok and new_ok


def describe_saving(saving, complete, compare_years=5):
    """Turn the numbers into one plain sentence."""
    amount = f"${abs(saving):,.0f}"
    if saving > 0:
        words = f"You'd save about {amount}" if complete else f"You'd save at most {amount}"
    else:
        words = f"It would cost about {amount} more" if complete else f"It would cost at least {amount} more"
    sentence = f"{words} over {compare_years} years."
    if not complete:
        sentence += " Some fees aren't known, so check with the bank."
    return sentence


if __name__ == "__main__":
    con = duckdb.connect(DB, read_only=True)
    rocket = "Rocket Loan: Variable Home Loan with Offset (Owner Occupied)"
    nab = read_rate(con, "NAB Tailored Home Loan", 0.0729, "OWNER_OCCUPIED", 0.65)
    rocket_package = read_rate(con, rocket, 0.0689, "OWNER_OCCUPIED", 0.65)
    rocket_basic = read_rate(con, rocket, 0.0923, "OWNER_OCCUPIED", 0.65)

    for name, new in [("Rocket with package", rocket_package), ("Rocket without package", rocket_basic)]:
        saving, complete = switch_saving(con, nab, new, loan_left=600_000, years_left=30)
        print(name + ":", describe_saving(saving, complete))
    print("If a fee was missing:", describe_saving(10385, False))
    print("Rocket at 85% LVR:", read_rate(con, rocket, 0.0689, "OWNER_OCCUPIED", 0.85))
