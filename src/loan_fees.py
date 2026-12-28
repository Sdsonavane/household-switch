import duckdb

from calculator import add_up_fees

DB = "data/clean/loans.duckdb"


def one_off_fees(con, product_id, stage, with_package):
    """Return (total, complete) for the fees to 'start' or 'leave' a loan."""
    package_label = "package" if with_package else "without_package"
    rows = con.execute("""
        SELECT amount FROM fees
        WHERE product_id = ? AND switch_stage = ? AND applies_to IN ('everyone', ?)
    """, [product_id, stage, package_label]).fetchall()
    return add_up_fees([row[0] for row in rows])


def yearly_fees(con, product_id, with_package):
    """Return (total, complete) for one year of regular fees."""
    package_label = "package" if with_package else "without_package"
    rows = con.execute("""
        SELECT fee_per_year FROM fees
        WHERE product_id = ? AND fee_type = 'PERIODIC' AND applies_to IN ('everyone', ?)
    """, [product_id, package_label]).fetchall()
    if not rows:
        return 0, True   # the bank lists no regular fees for this loan
    return add_up_fees([row[0] for row in rows])


def find_product_id(con, product_name):
    """Look up a loan's id from its name."""
    row = con.execute("SELECT product_id FROM rates WHERE product_name = ?", [product_name]).fetchone()
    return row[0]


if __name__ == "__main__":
    con = duckdb.connect(DB, read_only=True)
    rocket = find_product_id(con, "Rocket Loan: Variable Home Loan with Offset (Owner Occupied)")
    simple = find_product_id(con, "Simple Home Loan (Owner Occupied)")
    nab = find_product_id(con, "NAB Tailored Home Loan")
    print("Start Rocket, with package:", one_off_fees(con, rocket, "start", True))
    print("Start Rocket, no package:", one_off_fees(con, rocket, "start", False))
    print("Start CommBank Simple:", one_off_fees(con, simple, "start", False))
    print("Leave NAB Tailored:", one_off_fees(con, nab, "leave", False))
    offset = find_product_id(con, "Macquarie Offset Home Loan")
    base = find_product_id(con, "NAB Base Variable Rate Home Loan")
    print("Yearly, Rocket with package:", yearly_fees(con, rocket, True))
    print("Yearly, Rocket no package:", yearly_fees(con, rocket, False))
    print("Yearly, CommBank Simple:", yearly_fees(con, simple, False))
    print("Yearly, Macquarie Offset:", yearly_fees(con, offset, False))
    print("Yearly, NAB Base:", yearly_fees(con, base, False))
