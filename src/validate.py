import duckdb
import pandera.pandas as pa

DB = "data/clean/loans.duckdb"
BANKS = {"ANZ", "CommBank", "Macquarie Bank Limited", "NATIONAL AUSTRALIA BANK", "Westpac"}

rates_schema = pa.DataFrameSchema(
    columns={
        "bank": pa.Column(str),
        "product_id": pa.Column(str),
        "rate_type": pa.Column(str, pa.Check.isin(["FIXED", "VARIABLE", "DISCOUNT"])),
        "loan_purpose": pa.Column(str, pa.Check.isin(["OWNER_OCCUPIED", "INVESTMENT"])),
        "repayment_type": pa.Column(str, pa.Check.isin(["PRINCIPAL_AND_INTEREST", "INTEREST_ONLY"])),
        "rate": pa.Column(float, pa.Check.in_range(0, 0.20)),
        "comparison_rate": pa.Column(float, pa.Check.in_range(0, 0.20), nullable=True),
        "lvr_min": pa.Column(float, pa.Check.in_range(0, 1)),
        "lvr_max": pa.Column(float, pa.Check.in_range(0, 1), nullable=True),
        "loan_amount_min": pa.Column(float, pa.Check.ge(0), nullable=True),
        "loan_amount_max": pa.Column(float, pa.Check.ge(0), nullable=True),
    },
    checks=[
        # real rates must look like real Australian home loan rates
        pa.Check(lambda df: df.loc[~df.is_discount, "rate"].between(0.03, 0.12),
                 name="real_rate_between_3_and_12_pct"),
        # LVR range must make sense
        pa.Check(lambda df: df.lvr_max.isna() | (df.lvr_min <= df.lvr_max),
                 name="lvr_min_le_max"),
        # loan amount range must make sense
        pa.Check(lambda df: df.loan_amount_max.isna() | df.loan_amount_min.isna()
                 | (df.loan_amount_min <= df.loan_amount_max),
                 name="amount_min_le_max"),
        # every fixed rate needs a term, and only fixed rates have one
        pa.Check(lambda df: (df.rate_type == "FIXED") == df.fixed_term_months.notna(),
                 name="fixed_term_only_for_fixed"),
        # whole-table checks: each row can look fine while the table is wrong
        pa.Check(lambda df: set(df.bank) == BANKS, name="all_five_banks_present"),
        # if most of a bank's rates lose their LVR, tier matching has probably broken
        pa.Check(lambda df: bool((df.groupby("bank").lvr_given.mean() >= 0.5).all()),
                 name="most_rates_have_lvr"),
        pa.Check(lambda df: not df.duplicated().any(), name="no_duplicate_rows"),
    ],
)


def validate():
    con = duckdb.connect(DB, read_only=True)
    df = con.execute("SELECT * FROM rates").df()
    con.close()
    rates_schema.validate(df, lazy=True)   # lazy=True reports ALL failures, not just the first
    print(f"rates: {len(df)} rows passed all checks")


if __name__ == "__main__":
    validate()
