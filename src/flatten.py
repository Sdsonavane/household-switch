import json
import pathlib
import re
from itertools import product

import duckdb
import pandas as pd

RAW = pathlib.Path("data/raw")
DB = pathlib.Path("data/clean/loans.duckdb")

LVR_NAME = re.compile(r"\bLVR\b|loan[\s-]*to[\s-]*value", re.IGNORECASE)

# Wording that means a loan is only for a particular group or purpose.
# Searched for in the eligibility rules, or in the name if a product has no rules.
SPECIAL = re.compile(
    r"veteran|defence force|sustainable upgrades|bridging"
    r"|existing home loan customers only|must have or be approved for",
    re.IGNORECASE,
)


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


def is_lvr_tier(tier):
    """Banks name LVR tiers differently, so check the name or a PERCENT unit."""
    return bool(LVR_NAME.search(tier.get("name") or "")) or tier.get("unitOfMeasure") == "PERCENT"


def fixed_term(rate):
    """Fixed term in months, from additionalValue or, if that is missing, a MONTH tier."""
    if rate.get("lendingRateType") != "FIXED":
        return None
    months = duration_to_months(rate.get("additionalValue"))
    if months is None:
        for tier in rate.get("tiers") or []:
            low, high = to_float(tier.get("minimumValue")), to_float(tier.get("maximumValue"))
            # only trust an exact term (12 to 12), not a range (12 to 36)
            if tier.get("unitOfMeasure") == "MONTH" and low is not None and low == high:
                return int(low)
    return months


def is_special_product(detail):
    """True if the eligibility rules limit the loan to a particular group or purpose."""
    texts = []
    for rule in detail.get("eligibility") or []:
        texts += [rule.get("additionalValue"), rule.get("additionalInfo")]
    if not any(texts):
        texts = [detail.get("name")]   # fallback: the bank gave no eligibility text
    return any(SPECIAL.search(t) for t in texts if t)


def flatten_rates(detail, bank):
    """One row per product x rate x LVR tier (x loan amount tier, if there are several)."""
    rows = []
    special = is_special_product(detail)
    for rate in detail.get("lendingRates", []):
        lvr_tiers = [t for t in rate.get("tiers", []) if is_lvr_tier(t)]
        if not lvr_tiers:
            lvr_tiers = [None]   # no LVR tier means the rate applies to any LVR
        # no DOLLAR tier means the bank stated no loan amount limits, so leave them empty
        amount_tiers = [t for t in rate.get("tiers", []) if t.get("unitOfMeasure") == "DOLLAR"] or [{}]
        for tier, amount in product(lvr_tiers, amount_tiers):
            rows.append({
                "bank": bank,
                "product_id": detail["productId"],
                "product_name": detail.get("name"),
                "rate_type": rate.get("lendingRateType"),
                "fixed_term_months": fixed_term(rate),
                "loan_purpose": rate.get("loanPurpose"),
                "repayment_type": rate.get("repaymentType"),
                "rate": to_float(rate.get("rate")),
                "comparison_rate": to_float(rate.get("comparisonRate")),
                "lvr_min": to_float(tier.get("minimumValue")) if tier else 0.0,
                # stays empty when the bank gives no maximum, e.g. "80.01% or more"
                "lvr_max": to_float(tier.get("maximumValue")) if tier else 1.0,
                "lvr_given": tier is not None,
                "loan_amount_min": to_float(amount.get("minimumValue")),
                "loan_amount_max": to_float(amount.get("maximumValue")),
                "is_discount": "DISCOUNT" in (rate.get("lendingRateType") or ""),
                "is_special": special,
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
        FROM rates WHERE NOT is_discount AND NOT is_special
        GROUP BY bank ORDER BY lowest_rate_pct
    """).df())
    con.close()
