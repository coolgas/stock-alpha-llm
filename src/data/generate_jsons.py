# src/data/generate_jsons.py
"""
Convert technicals DataFrames to JSON files (one per ticker).
- Input: data/processed/technicals/*.csv
- Output: data/processed/jsons/{ticker}.json
- No sliding windows
- Handles NaN: ffill → fillna(0)
- Only tqdm
"""

from pathlib import Path
from typing import List

import pandas as pd
from tqdm import tqdm

# --------------------------------------------------------------------------- #
# Paths
# --------------------------------------------------------------------------- #
BASE_DIR = Path(__file__).resolve().parents[2]  # ../../
TECH_DIR = BASE_DIR / "data" / "processed" / "technicals"
JSON_DIR = BASE_DIR / "data" / "jsons"
JSON_DIR.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------------------------------- #
def _load_tech_csv(csv_path: Path) -> pd.DataFrame:
    """Load technicals CSV (Date index)."""
    df = pd.read_csv(csv_path, parse_dates=['Date'], index_col='Date')
    return df

# --------------------------------------------------------------------------- #
def _df_to_json_records(df: pd.DataFrame) -> List[dict]:
    """Convert DataFrame to list of dicts with NaN handling."""
    df = df.copy()

    # 1. Sort by date
    df = df.sort_index()

    # 2. Handle NaN: forward-fill → zero-fill
    df = df.ffill().fillna(0)

    # 3. Select only required columns (paper order)
    cols = [
        'Close', 'Open', 'High', 'Low', 'Volume',
        'SMA_5', 'SMA_20', 'EMA_10',
        'Momentum_3', 'Momentum_10', 'RSI_14',
        'MACD', 'MACD_Signal', 'BB_Upper', 'BB_Lower', 'OBV'
    ]
    df = df[cols]

    # 4. Convert to list of dicts
    return df.reset_index().to_dict(orient='records')

# --------------------------------------------------------------------------- #
def generate_all_jsons():
    """Public API – no args."""
    csv_files = sorted(TECH_DIR.glob("*.csv"))
    if not csv_files:
        print(f"No technicals in {TECH_DIR}")
        return

    for csv_path in tqdm(csv_files, desc="Generating JSONs"):
        ticker = csv_path.stem
        df = _load_tech_csv(csv_path)
        if df.empty:
            continue

        records = _df_to_json_records(df)
        out_path = JSON_DIR / f"{ticker}.json"
        with open(out_path, 'w') as f:
            import json
            json.dump(records, f, indent=2, default=str)

    print(f"Done: {len(csv_files)} JSONs in {JSON_DIR}")

# --------------------------------------------------------------------------- #
# if __name__ == "__main__":
#     generate_all_jsons()