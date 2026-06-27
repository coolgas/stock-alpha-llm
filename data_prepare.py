# data_prepare.py
"""
Full workflow: fetch → compute technicals → generate JSONs
Modify tickers and dates via CLI
"""

import argparse
from pathlib import Path
from typing import List

from tqdm import tqdm

# Import your modules
from src.data.fetch_raw_data import download_and_clean, save_clean_csv
from src.data.compute_technicals import _load_raw_csv, _compute_indicators
from src.data.generate_jsons import _df_to_json_records

# --------------------------------------------------------------------------- #
# Paths
# --------------------------------------------------------------------------- #
BASE_DIR = Path(__file__).resolve().parent
RAW_DIR = BASE_DIR / "data" / "raw"
TECH_DIR = BASE_DIR / "data" / "processed" / "technicals"
JSON_DIR = BASE_DIR / "data" / "jsons"
RAW_DIR.mkdir(parents=True, exist_ok=True)
TECH_DIR.mkdir(parents=True, exist_ok=True)
JSON_DIR.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------------------------------- #
def fetch(tickers: List[str], start: str, end: str):
    """Step 1: Fetch clean CSVs"""
    for ticker in tqdm(tickers, desc="Fetching raw data"):
        df = download_and_clean(ticker, start, end)
        if not df.empty:
            save_clean_csv(df, ticker)

# --------------------------------------------------------------------------- #
def compute_technicals():
    """Step 2: Compute indicators"""
    csv_files = sorted(RAW_DIR.glob("*.csv"))
    for csv_path in tqdm(csv_files, desc="Computing technicals"):
        ticker = csv_path.stem
        df = _load_raw_csv(csv_path)
        if df.empty:
            continue
        tech_df = _compute_indicators(df)
        out_path = TECH_DIR / f"{ticker}.csv"
        tech_df.to_csv(out_path)
    print(f"Done: {len(csv_files)} technicals saved")

# --------------------------------------------------------------------------- #
def generate_jsons():
    """Step 3: Generate JSONs (no sliding windows)"""
    csv_files = sorted(TECH_DIR.glob("*.csv"))
    for csv_path in tqdm(csv_files, desc="Generating JSONs"):
        ticker = csv_path.stem
        df = _load_raw_csv(csv_path)
        if df.empty:
            continue
        records = _df_to_json_records(df)
        out_path = JSON_DIR / f"{ticker}.json"
        with open(out_path, 'w') as f:
            import json
            json.dump(records, f, indent=2, default=str)
    print(f"Done: {len(csv_files)} JSONs saved")

# --------------------------------------------------------------------------- #
def main():
    parser = argparse.ArgumentParser(description="Full workflow")
    parser.add_argument("--tickers", type=str, required=True, help="e.g. AAPL,0700.HK")
    parser.add_argument("--start", type=str, required=True, help="YYYY-MM-DD")
    parser.add_argument("--end", type=str, required=True, help="YYYY-MM-DD")
    args = parser.parse_args()

    tickers = [t.strip() for t in args.tickers.split(",") if t.strip()]

    print(f"Starting workflow for {len(tickers)} tickers: {args.start} → {args.end}")
    fetch(tickers, args.start, args.end)
    compute_technicals()
    generate_jsons()
    print("Data preparation complete!")

if __name__ == "__main__":
    main()