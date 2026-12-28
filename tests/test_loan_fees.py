import duckdb

from loan_fees import one_off_fees, yearly_fees


def small_database():
    """A tiny made-up fees table that lives only in memory."""
    con = duckdb.connect()
    con.execute("""
        CREATE TABLE fees AS SELECT * FROM (VALUES
            ('A', 'UPFRONT',  600.0, NULL,  'without_package', 'start'),
            ('A', 'UPFRONT',  100.0, NULL,  'everyone',        'start'),
            ('A', 'PERIODIC', 395.0, 395.0, 'package',         'other'),
            ('A', 'PERIODIC', 8.0,   96.0,  'without_package', 'other'),
            ('A', 'PERIODIC', 33.0,  33.0,  'old_loans',       'other')
        ) AS t(product_id, fee_type, amount, fee_per_year, applies_to, switch_stage)
    """)
    return con


def test_one_off_fees():
    con = small_database()
    assert one_off_fees(con, "A", "start", True) == (100, True)
    assert one_off_fees(con, "A", "start", False) == (700, True)
    assert one_off_fees(con, "A", "leave", False) == (0, False)   # no exit fee listed


def test_yearly_fees():
    con = small_database()
    assert yearly_fees(con, "A", True) == (395, True)
    assert yearly_fees(con, "A", False) == (96, True)   # the $33 old_loans fee is left out
    assert yearly_fees(con, "B", False) == (0, True)    # no regular fees listed
