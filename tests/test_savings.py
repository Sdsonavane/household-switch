import duckdb
import pytest

from savings import describe_saving, read_rate, switch_saving


def small_database():
    """Three made-up loans: Old, New (needs a package) and Mystery (one unknown fee)."""
    con = duckdb.connect()
    con.execute("""
        CREATE TABLE rates AS SELECT *, 'OWNER_OCCUPIED' AS loan_purpose, 'VARIABLE' AS rate_type,
                                     'PRINCIPAL_AND_INTEREST' AS repayment_type
        FROM (VALUES
            ('old', 'Old',     0.0729::DOUBLE, false, 0.0::DOUBLE,        0.6::DOUBLE),
            ('old', 'Old',     0.0729,         false, 0.6001,             0.7),
            ('old', 'Old',     0.0749,         false, 0.7001000000000001, 0.8),
            ('new', 'New',     0.0689,         true,  0.0,                0.7),
            ('mys', 'Mystery', 0.0689,         false, 0.0,                0.7)
        ) AS t(product_id, product_name, rate, needs_package, lvr_min, lvr_max)
    """)
    con.execute("""
        CREATE TABLE fees AS SELECT * FROM (VALUES
            ('old', 'EXIT',     350.0::DOUBLE, NULL::DOUBLE, 'everyone', 'leave'),
            ('old', 'PERIODIC', 12.0,  144.0, 'everyone', 'other'),
            ('new', 'UPFRONT',  100.0, NULL,  'everyone', 'start'),
            ('new', 'PERIODIC', 395.0, 395.0, 'package',  'other'),
            ('mys', 'UPFRONT',  NULL,  NULL,  'everyone', 'start')
        ) AS t(product_id, fee_type, amount, fee_per_year, applies_to, switch_stage)
    """)
    return con


def test_read_rate_checks_lvr():
    con = small_database()
    assert read_rate(con, "New", 0.0689, "OWNER_OCCUPIED", 0.65) == ("new", 0.0689, True)
    assert read_rate(con, "New", 0.0689, "OWNER_OCCUPIED", 0.85) is None
    assert read_rate(con, "Old", 0.0729, "OWNER_OCCUPIED", 0.60005) is not None   # between two tiers
    assert read_rate(con, "Old", 0.0749, "OWNER_OCCUPIED", 0.7001) is not None


def test_switch_saving():
    con = small_database()
    old = read_rate(con, "Old", 0.0729, "OWNER_OCCUPIED", 0.65)
    new = read_rate(con, "New", 0.0689, "OWNER_OCCUPIED", 0.65)
    mystery = read_rate(con, "Mystery", 0.0689, "OWNER_OCCUPIED", 0.65)

    saving, complete = switch_saving(con, old, new, loan_left=600_000, years_left=30)
    assert saving == pytest.approx(10385.32, abs=0.01)
    assert complete

    saving, complete = switch_saving(con, old, mystery, loan_left=600_000, years_left=30)
    assert not complete


def test_describe_saving():
    assert describe_saving(10385, True) == "You'd save about $10,385 over 5 years."
    assert describe_saving(-59683, True) == "It would cost about $59,683 more over 5 years."
    assert describe_saving(10385, False).startswith("You'd save at most $10,385")
    assert describe_saving(-59683, False).startswith("It would cost at least $59,683 more")


def test_read_rate_skips_other_kinds_of_loan():
    con = small_database()
    con.execute("""
        INSERT INTO rates VALUES
            ('x', 'X', 0.05, false, 0.0, 0.7,  'OWNER_OCCUPIED', 'FIXED',    'PRINCIPAL_AND_INTEREST'),
            ('x', 'X', 0.06, false, 0.0, 0.7,  'OWNER_OCCUPIED', 'VARIABLE', 'INTEREST_ONLY'),
            ('x', 'X', 0.07, false, 0.0, 0.7,  'INVESTMENT',     'VARIABLE', 'PRINCIPAL_AND_INTEREST'),
            ('x', 'X', 0.08, false, 0.8, NULL, 'OWNER_OCCUPIED', 'VARIABLE', 'PRINCIPAL_AND_INTEREST')
    """)
    assert read_rate(con, "X", 0.05, "OWNER_OCCUPIED", 0.65) is None       # fixed
    assert read_rate(con, "X", 0.06, "OWNER_OCCUPIED", 0.65) is None       # interest-only
    assert read_rate(con, "X", 0.07, "OWNER_OCCUPIED", 0.65) is None       # investment
    assert read_rate(con, "X", 0.08, "OWNER_OCCUPIED", 0.90) is not None   # no upper limit
