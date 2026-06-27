# src/data/compute_technicals.py
"""
Minimal technical indicator computation.
- Input: CSVs in ../../data/raw/
- Output: dict[ticker] -> DataFrame with 11 indicators
- Only tqdm for progress
"""

from pathlib import Path
from typing import Dict

import pandas as pd
import pandas_ta as ta
from tqdm import tqdm

# --------------------------------------------------------------------------- #
# Paths (relative to this file)
# --------------------------------------------------------------------------- #
BASE_DIR = Path(__file__).resolve().parents[2]  # ../../
RAW_DIR  = BASE_DIR / "data" / "raw"
TECH_DIR = BASE_DIR / "data" / "processed" / "technicals"
TECH_DIR.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------------------------------- #
def _load_raw_csv(csv_path: Path) -> pd.DataFrame:
    """Load clean CSV (Date index, float64 columns)."""
    df = pd.read_csv(csv_path, parse_dates=['Date'], index_col='Date')
    return df.astype('float64')  # ensure float64

# --------------------------------------------------------------------------- #
def _compute_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Add the 11 indicators from Table 1."""
    df = df.copy()

    df["SMA_5"]        = ta.sma(df["Close"], length=5)
    df["SMA_20"]       = ta.sma(df["Close"], length=20)
    df["EMA_10"]       = ta.ema(df["Close"], length=10)
    df["Momentum_3"]   = ta.mom(df["Close"], length=3)
    df["Momentum_10"]  = ta.mom(df["Close"], length=10)
    df["RSI_14"]       = ta.rsi(df["Close"], length=14)

    macd = ta.macd(df["Close"], fast=12, slow=26, signal=9)
    df["MACD"]         = macd["MACD_12_26_9"]
    df["MACD_Signal"]  = macd["MACDs_12_26_9"]

    bb = ta.bbands(df["Close"], length=20, std=2)
    df["BB_Upper"]     = bb["BBU_20_2.0_2.0"]
    df["BB_Lower"]     = bb["BBL_20_2.0_2.0"]

    df["OBV"] = ta.obv(df["Close"], df["Volume"])

    return df

# --------------------------------------------------------------------------- #
def compute_all_technicals() -> Dict[str, pd.DataFrame]:
    """Public API – no args, auto-discover."""
    if not RAW_DIR.exists():
        print(f"Raw directory not found: {RAW_DIR}")
        return {}

    csv_files = sorted(RAW_DIR.glob("*.csv"))
    if not csv_files:
        print(f"No raw CSVs in {RAW_DIR}")
        return {}

    results = {}
    for csv_path in tqdm(csv_files, desc="Computing indicators"):
        ticker = csv_path.stem
        df = _load_raw_csv(csv_path)
        if df.empty:
            continue

        tech_df = _compute_indicators(df)
        out_path = TECH_DIR / f"{ticker}.csv"
        tech_df.to_csv(out_path)
        results[ticker] = tech_df

    print(f"Done: {len(results)} tickers")
    return results

# --------------------------------------------------------------------------- #
# if __name__ == "__main__":
#     tech_dfs = compute_all_technicals()