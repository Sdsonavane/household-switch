# Household Switch Agent

Am I overpaying for my home loan? This agent compares live home loans from
5 Australian banks using the Consumer Data Right (CDR) product APIs, and
tells you whether switching saves money and how much.

## Status
- [x] Day 1: Fetch home loan products from 5 banks (36 products)
- [x] Week 1: Fetch rates and fees, flatten into one clean DuckDB table
- [ ] Week 2: Loan cost calculator and "best loans for me" search
- [ ] Week 3: AI agent and Streamlit chat app (live link)
- [ ] Week 4: Eval suite and energy plans

## Data source
- CDR Register: Get Data Holder Brands Summary (finds each bank's API address)
- Banking Product APIs: Get Products and Get Product Detail
- Public, no login needed

## How to run
    python3 -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt
    python src/fetch_products.py   # list home loans from 5 banks
    python src/fetch_details.py    # rates, fees, features for each loan
    python src/flatten.py          # validate, then build data/clean/loans.duckdb
    python -m pytest -q            # unit tests

*General information only, not financial advice.*