import duckdb

from calculator import estimate_later_rate
from loan_fees import DB, one_off_fees, yearly_fees


def add_later_rates(con):
    """Save the estimated rate after the fixed term for each fixed principal and interest rate."""
    con.execute("ALTER TABLE rates ADD COLUMN IF NOT EXISTS later_rate DOUBLE")
    rows = con.execute("""
        SELECT rowid, product_id, rate, fixed_term_months, comparison_rate, needs_package
        FROM rates
        WHERE rate_type = 'FIXED' AND repayment_type = 'PRINCIPAL_AND_INTEREST'
          AND fixed_term_months IS NOT NULL AND comparison_rate IS NOT NULL
    """).fetchall()

    for row_id, product_id, rate, months, published, package in rows:
        start, _ = one_off_fees(con, product_id, "start", package)
        yearly, _ = yearly_fees(con, product_id, package)
        leave, _ = one_off_fees(con, product_id, "leave", package)
        estimate = estimate_later_rate(rate, int(months), published, start, yearly, leave)
        con.execute("UPDATE rates SET later_rate = ? WHERE rowid = ?", [estimate, row_id])
    return len(rows)


if __name__ == "__main__":
    con = duckdb.connect(DB)
    print("Later rates saved:", add_later_rates(con))
    print(con.execute("""
        SELECT bank, COUNT(*) AS how_many,
               ROUND(MIN(later_rate) * 100, 1) AS lowest, ROUND(MAX(later_rate) * 100, 1) AS highest
        FROM rates WHERE later_rate IS NOT NULL
        GROUP BY bank ORDER BY bank
    """).df())
    con.close()
