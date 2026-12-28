import duckdb
import pytest

from later_rates import add_later_rates


def test_add_later_rates():
    con = duckdb.connect()
    con.execute("""
        CREATE TABLE fees AS SELECT * FROM (VALUES
            ('W', 'UPFRONT',  100::DOUBLE, NULL,        'everyone', 'start'),
            ('W', 'PERIODIC', 395,         395::DOUBLE, 'package',  'other'),
            ('W', 'EXIT',     350,         NULL,        'everyone', 'leave')
        ) AS t(product_id, fee_type, amount, fee_per_year, applies_to, switch_stage)
    """)
    con.execute("""
        CREATE TABLE rates AS SELECT * FROM (VALUES
            ('W', 'FIXED',    'PRINCIPAL_AND_INTEREST', 0.0674::DOUBLE, 24,   0.0723::DOUBLE, TRUE),
            ('W', 'FIXED',    'INTEREST_ONLY',          0.0694,         24,   0.0740,         TRUE),
            ('W', 'VARIABLE', 'PRINCIPAL_AND_INTEREST', 0.0689,         NULL, 0.0726,         TRUE)
        ) AS t(product_id, rate_type, repayment_type, rate, fixed_term_months, comparison_rate, needs_package)
    """)

    assert add_later_rates(con) == 1
    later = [row[0] for row in con.execute("SELECT later_rate FROM rates ORDER BY rate").fetchall()]
    assert later[0] == pytest.approx(0.0691, abs=0.0001)   # Westpac's real rate is 6.89%
    assert later[1] is None   # variable: there is no later rate
    assert later[2] is None   # interest-only: not estimated yet
