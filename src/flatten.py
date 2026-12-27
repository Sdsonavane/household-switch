import json
import pathlib
import re

import duckdb
import pandas as pd

RAW = pathlib.Path("data/raw")
DB = pathlib.Path("data/clean/loans.duckdb")


def to_float(value):
    """Turn '0.0669' into 0.0669. Return None if missing or not a number."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def duration_to_months(value):
    """Turn ISO durations like 'P2Y', 'P6M' or 'P1Y6M' into months. None if not a duration."""
    if not value:
        return None
    m = re.fullmatch(r"P(?:(\d+)Y)?(?:(\d+)M)?", value)
    if not m or not any(m.groups()):
        return None
    years, months = m.groups()
    return int(years or 0) * 12 + int(months or 0)


def flatten_rates(detail, bank):
    """One row per product x rate x LVR tier."""
    rows = []
    for rate in detail.get("lendingRates", []):
        lvr_tiers = [t for t in rate.get("tiers", []) if t.get("name") == "LVR"]
        if not lvr_tiers:
            lvr_tiers = [None]   # no LVR tier means the rate applies to any LVR
        for tier in lvr_tiers:
            rows.append({
                "bank": bank,
                "product_id": detail["productId"],
                "product_name": detail.get("name"),
                "rate_type": rate.get("lendingRateType"),
                "fixed_term_months": duration_to_months(rate.get("additionalValue"))
                    if rate.get("lendingRateType") == "FIXED" else None,
                "loan_purpose": rate.get("loanPurpose"),
                "repayment_type": rate.get("repaymentType"),
                "rate": to_float(rate.get("rate")),
                "comparison_rate": to_float(rate.get("comparisonRate")),
                "lvr_min": to_float(tier.get("minimumValue")) if tier else 0.0,
                "lvr_max": to_float(tier.get("maximumValue")) if tier else 1.0,
                "lvr_given": tier is not None,
                "product_last_updated": detail.get("lastUpdated"),
                "fetched_at": detail.get("_fetched_at"),
                "application_uri": detail.get("applicationUri"),
            })
    return rows


def flatten_fees(detail, bank):
    """One row per product x fee."""
    return [{
        "bank": bank,
        "product_id": detail["productId"],
        "fee_name": f.get("name"),
        "fee_type": f.get("feeType"),
        "amount": to_float(f.get("amount")),
        "frequency": f.get("additionalValue"),
        "info": f.get("additionalInfo"),
    } for f in detail.get("fees", [])]


def flatten_features(detail, bank):
    """One row per product x feature."""
    return [{
        "bank": bank,
        "product_id": detail["productId"],
        "feature_type": f.get("featureType"),
        "value": f.get("additionalValue"),
        "info": f.get("additionalInfo"),
    } for f in detail.get("features", [])]


if __name__ == "__main__":
    rates, fees, features = [], [], []

    for path in sorted(RAW.glob("*_details.json")):
        bank = path.stem.replace("_details", "").replace("_", " ")
        for detail in json.loads(path.read_text()):
            rates += flatten_rates(detail, bank)
            fees += flatten_fees(detail, bank)
            features += flatten_features(detail, bank)

    rates_df = pd.DataFrame(rates)
    fees_df = pd.DataFrame(fees)
    features_df = pd.DataFrame(features)

    DB.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB))
    con.execute("CREATE OR REPLACE TABLE rates AS SELECT * FROM rates_df")
    con.execute("CREATE OR REPLACE TABLE fees AS SELECT * FROM fees_df")
    con.execute("CREATE OR REPLACE TABLE features AS SELECT * FROM features_df")

    print("rates:", len(rates_df), "| fees:", len(fees_df), "| features:", len(features_df))
    print(con.execute("""
        SELECT bank, COUNT(*) AS rate_rows, ROUND(MIN(rate) * 100, 2) AS lowest_rate_pct
        FROM rates GROUP BY bank ORDER BY lowest_rate_pct
    """).df())
    con.close()
