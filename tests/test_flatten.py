from src.flatten import to_float, duration_to_months, is_lvr_tier, fixed_term, is_special_product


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
