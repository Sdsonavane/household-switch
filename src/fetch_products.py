import json
import pathlib
import requests

REGISTER = "https://api.cdr.gov.au/cdr-register/v1/all/data-holders/brands/summary"
TARGETS = ["CommBank", "Westpac", "ANZ", "NATIONAL AUSTRALIA BANK", "Macquarie Bank Limited"]
RAW = pathlib.Path("data/raw")
RAW.mkdir(parents=True, exist_ok=True)


def get_brands():
    """Get every bank brand and its public API address from the CDR register."""
    r = requests.get(REGISTER, headers={"x-v": "1", "User-Agent": "Mozilla/5.0"}, timeout=30)
    r.raise_for_status()
    brands = r.json()["data"]
    (RAW / "register_brands.json").write_text(json.dumps(brands, indent=2))
    return brands


def get_mortgages(base_uri):
    """Get all home loan products from one bank, following every page."""
    url = f"{base_uri}/cds-au/v1/banking/products"
    params = {"product-category": "RESIDENTIAL_MORTGAGES", "page-size": 100}
    headers = {"x-v": "5", "x-min-v": "1"}
    products = []
    while url:
        r = requests.get(url, params=params, headers=headers, timeout=30)
        r.raise_for_status()
        body = r.json()
        products += body["data"]["products"]
        url = body.get("links", {}).get("next")
        params = None  # the next link already contains the params
    return products


if __name__ == "__main__":
    brands = get_brands()
    print("Brands in register:", len(brands))
    for b in brands:
        name = b.get("brandName", "")
        if not any(t.lower() == name.lower() for t in TARGETS):
            continue
        try:
            items = get_mortgages(b["publicBaseUri"])
            out = RAW / f"{name.replace(' ', '_')}_mortgages.json"
            out.write_text(json.dumps(items, indent=2))
            print(f"{name}: {len(items)} home loan products")
        except Exception as e:
            print(f"{name}: FAILED -> {e}")