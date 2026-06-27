# src/data/fetch_raw_data.py
"""
Fetch raw OHLCV data using yfinance and save *clean* CSVs:
  - Only tqdm for progress
  - No logging
  - All OHLCV columns as float64
  - One file per ticker in data/raw/
"""

import argparse
from pathlib import Path
from typing import List

import pandas as pd
import yfinance as yf
from tqdm import tqdm

# --------------------------------------------------------------------------- #
# Paths
# --------------------------------------------------------------------------- #
RAW_DIR = Path("data/raw")
RAW_DIR.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------------------------------- #
def download_and_clean(ticker: str, start: str, end: str) -> pd.DataFrame:
    """Download from yfinance, clean junk rows, force float64."""
    df = yf.download(
        tickers=ticker,
        start=start,
        end=end,
        interval="1d",
        progress=False,
        auto_adjust=True,
        threads=True,
    )
    if df.empty:
        return pd.DataFrame()

    # Fix MultiIndex
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    df = df.reset_index()

    # Remove malformed ticker row
    if len(df) > 0 and pd.isna(df.iloc[0, 0]):
        df = df.iloc[1:].copy()

    df = df[['Date', 'Open', 'High', 'Low', 'Close', 'Volume']]
    df['Date'] = pd.to_datetime(df['Date']).dt.date
    # df.iloc[:, 1:] = df.iloc[:, 1:].astype('float64', copy=False)

    return df

# --------------------------------------------------------------------------- #
def save_clean_csv(df: pd.DataFrame, ticker: str):
    path = RAW_DIR / f"{ticker}.csv"
    df.to_csv(path, index=False)

# --------------------------------------------------------------------------- #
def fetch_all(tickers: List[str], start: str, end: str):
    for ticker in tqdm(tickers, desc="Fetching tickers"):
        df = download_and_clean(ticker, start, end)
        if not df.empty:
            save_clean_csv(df, ticker)

# --------------------------------------------------------------------------- #
def parse_args():
    parser = argparse.ArgumentParser(description="Fetch clean OHLCV data")
    parser.add_argument("--tickers", type=str, required=True, help="e.g. AAPL,0700.HK")
    parser.add_argument("--start", type=str, required=True, help="YYYY-MM-DD")
    parser.add_argument("--end", type=str, required=True, help="YYYY-MM-DD")
    return parser.parse_args()

# --------------------------------------------------------------------------- #
# def main():
#     args = parse_args()
#     tickers = [t.strip() for t in args.tickers.split(",") if t.strip()]
#     fetch_all(tickers, args.start, args.end)

# if __name__ == "__main__":
#     main()