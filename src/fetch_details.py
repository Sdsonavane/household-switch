import json
import pathlib
import time
from datetime import datetime, timezone

import requests

RAW = pathlib.Path("data/raw")
HEADERS = {"x-v": "8", "x-min-v": "1"}   # each bank serves its newest version in this range


def load_base_uris():
    """Map each bank's brand name to its API address, using the saved register file."""
    brands = json.loads((RAW / "register_brands.json").read_text())
    return {b["brandName"]: b["publicBaseUri"] for b in brands}


def get_detail(base_uri, product_id):
    """Call Get Product Detail for one product and return its data."""
    url = f"{base_uri}/cds-au/v1/banking/products/{product_id}"
    r = requests.get(url, headers=HEADERS, timeout=30)
    r.raise_for_status()
    return r.json()["data"], r.headers.get("x-v")


if __name__ == "__main__":
    base_uris = load_base_uris()
    fetched_at = datetime.now(timezone.utc).isoformat()

    for path in sorted(RAW.glob("*_mortgages.json")):
        # "NATIONAL_AUSTRALIA_BANK_mortgages.json" -> "NATIONAL AUSTRALIA BANK"
        bank = path.stem.replace("_mortgages", "").replace("_", " ")
        base_uri = base_uris[bank]
        products = json.loads(path.read_text())

        details, failed = [], 0
        for p in products:
            try:
                data, version = get_detail(base_uri, p["productId"])
                data["_fetched_at"] = fetched_at   # remember when we got it
                details.append(data)
            except Exception as e:
                failed += 1
                print(f"  {bank} {p['productId']}: FAILED -> {e}")
            time.sleep(0.2)   # be polite: don't hammer the API

        out = RAW / path.name.replace("_mortgages", "_details")
        out.write_text(json.dumps(details, indent=2))
        print(f"{bank}: {len(details)} details saved, {failed} failed (version {version if details else '-'})")
