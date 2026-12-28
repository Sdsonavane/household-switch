from src.flatten import (
    to_float, duration_to_months, is_lvr_tier, fixed_term, is_special_product,
    fee_per_year, flatten_fees, needs_package, rate_label, fee_applies_to,
    switch_stage,
)


def test_to_float():
    assert to_float("0.0669") == 0.0669
    assert to_float(None) is None
    assert to_float("abc") is None


def test_duration_to_months():
    assert duration_to_months("P2Y") == 24
    assert duration_to_months("P6M") == 6
    assert duration_to_months("P1Y6M") == 18
    assert duration_to_months(None) is None


def test_is_lvr_tier():
    assert is_lvr_tier({"name": "LVR", "unitOfMeasure": "PERCENT"})
    assert is_lvr_tier({"name": "Loan-to-Value Ratio (LVR)", "unitOfMeasure": "PERCENT"})
    assert not is_lvr_tier({"name": "BALANCE", "unitOfMeasure": "DOLLAR"})


def test_fixed_term():
    assert fixed_term({"lendingRateType": "FIXED", "additionalValue": "P3Y"}) == 36
    assert fixed_term({"lendingRateType": "VARIABLE", "additionalValue": "P1Y"}) is None


def test_fixed_term_from_month_tier():
    exact = [{"unitOfMeasure": "MONTH", "minimumValue": "24", "maximumValue": "24"}]
    a_range = [{"unitOfMeasure": "MONTH", "minimumValue": "12", "maximumValue": "36"}]
    assert fixed_term({"lendingRateType": "FIXED", "tiers": exact}) == 24
    assert fixed_term({"lendingRateType": "FIXED", "tiers": a_range}) is None


def test_is_special_product():
    rule = [{"additionalInfo": "Restricted to eligible Australian Defence Force members"}]
    assert is_special_product({"name": "Home Loan", "eligibility": rule})
    assert is_special_product({"name": "Veterans Loan"})   # no rules, so use the name
    assert not is_special_product({"name": "Basic Home Loan"})


def test_fee_per_year():
    assert fee_per_year(10.0, "P1M") == 120
    assert fee_per_year(395.0, "P1Y") == 395
    assert fee_per_year(1.0, "P1D") == 365
    assert fee_per_year(1.0, "P1W") == 52
    assert fee_per_year(1.0, "P2W") == 26
    assert fee_per_year(100.0, "P3M") == 400
    assert fee_per_year(100.0, "P6M") == 200
    assert fee_per_year(None, "P1M") is None
    assert fee_per_year(20.0, "5 Business Days") is None   # late fee, not a repeating one


def nab_style_fee(frequency):
    return {"productId": "x", "fees": [{
        "name": "Annual service fee", "feeType": "PERIODIC", "feeMethodUType": "fixedAmount",
        "fixedAmount": {"amount": "250.00"}, "additionalValue": frequency}]}


def test_nab_annual_fee_corrected_when_sent_as_daily():
    fee = flatten_fees(nab_style_fee("P1D"), "NATIONAL AUSTRALIA BANK")[0]
    assert fee["frequency"] == "P1D"          # raw value kept
    assert fee["frequency_corrected"] is True
    assert fee["fee_per_year"] == 250


def test_nab_correction_stops_when_nab_changes_its_data():
    fixed = flatten_fees(nab_style_fee("P1Y"), "NATIONAL AUSTRALIA BANK")[0]
    assert fixed["frequency_corrected"] is False
    assert fixed["fee_per_year"] == 250

    monthly = flatten_fees(nab_style_fee("P1M"), "NATIONAL AUSTRALIA BANK")[0]
    assert monthly["frequency_corrected"] is False
    assert monthly["fee_per_year"] == 250 * 12   # trust the new value


def test_correction_is_only_for_nab():
    fee = flatten_fees(nab_style_fee("P1D"), "ANZ")[0]
    assert fee["frequency_corrected"] is False
    assert fee["fee_per_year"] == 250 * 365


def test_needs_package():
    assert needs_package({"additionalInfo": "Our Premier Advantage Package offers a discount"})
    assert needs_package({"additionalInfo": "Principal and Interest repayment type with Package"})
    assert not needs_package({"additionalInfo": "Online Offer"})
    assert not needs_package({})


def test_rate_label():
    assert rate_label({"additionalInfo": "Online Offer"}) == "online_offer"
    assert rate_label({"additionalInfo": "Interest in Advance - Share Investment"}) == "share_investment"
    assert rate_label({"additionalInfo": "This is the minimum advertised rate"}) == "minimum"
    assert rate_label({"additionalValue": "This is the maximum rate for the product"}) == "maximum"
    assert rate_label({}) == "standard"


def test_fee_applies_to():
    waiver = {"description": "This fee is waived for customers that have Premier Advantage Package"}
    assert fee_applies_to({"additionalInfo": "Payable if your loan is with the former State Bank of Victoria"}) == "old_loans"
    assert fee_applies_to({"additionalInfo": "Charged when your home loan has package benefits"}) == "package"
    assert fee_applies_to({"additionalInfo": "For customers opting for Premier Advantage Package"}) == "package"
    assert fee_applies_to({"discounts": [waiver]}) == "without_package"
    assert fee_applies_to({"additionalInfo": "One package fee covers up to 5 loan applications"}) == "everyone"
    assert fee_applies_to({}) == "everyone"


def test_switch_stage():
    assert switch_stage("CommBank", {"name": "Settlement Fee"}) == "start"
    assert switch_stage("CommBank", {"name": "Settlement Fee (Discharge)"}) == "leave"
    assert switch_stage("ANZ", {"name": "Settlement Fee"}) == "other"
    assert switch_stage("Westpac", {"name": "Lending Establishment Fee"}) == "start"
    assert switch_stage("Westpac", {"name": "Late Payment Fee"}) == "other"
    assert switch_stage("Westpac", {}) == "other"
