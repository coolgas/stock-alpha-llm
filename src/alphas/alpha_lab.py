# minimal_alpha_lab.py
import json
import logging
import pandas as pd
import re

from pathlib import Path
from typing import List 

# Setup
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("AlphaLab")

# Paths
BASE_DIR = Path(__file__).resolve().parents[2]
JSON_DIR = BASE_DIR / "data" / "jsons"
RET_DIR = BASE_DIR / "data" / "returns"

# DATAFRAME_DIR = BASE_DIR / "data" / "processed" / "technicals"

class AlphaLab:
    def __init__(self, llm_generate, num_alphas):
        self.llm_generate = llm_generate
        self.num_alphas = num_alphas

    def load_data(self, ticker: str) -> pd.DataFrame:
        path = JSON_DIR / f"{ticker}.json"
        print(path)
        if not path.exists():
            return pd.DataFrame()
        with open(path) as f:
            return pd.DataFrame(json.load(f))

    def generate_initial_alphas(self, ticker: str, batch: pd.DataFrame):
        num_alphas = self.num_alphas
        if batch.empty:
            logger.error(f"[{ticker}] No batch data")
            return

        json_batch = batch.to_json(orient='records')
        prompt = f"""
            You are an expert quantitative researcher specializing in alpha generation for stock price prediction. Your goal is to create robust, predictive signals that capture short-term directional moves (1-5 days ahead) without lookahead bias.

            FULL INPUT DATA: {json_batch}  # JSON array of daily OHLCV data plus technical indicators (e.g., RSI, MACD, volume) for {ticker}. Inspect the columns to identify patterns like momentum, volatility, or volume anomalies.

            TASK: Generate exactly {num_alphas} formulaic alpha signals using only existing columns. Each alpha should be a simple, executable mathematical expression (e.g., z-score normalized returns or rank-based scores) that outputs a value interpretable as bullish (+ direction) or bearish (- direction). Normalize where appropriate (e.g., z-score over 20-252 day windows) to range roughly -1 to +1, but raw scores are fine if economically intuitive. Ensure:
            - Conciseness: Mathematical and economically sound (e.g., leverage mean-reversion or trend-following).
            - Non-leakage: No future data in formulas.
            - Diversity: Vary across factors like momentum, value, volatility.

            PROCESS:
            1. Scan columns for correlations or edges (e.g., high volume + price gap).
            2. Brainstorm 2-3x more ideas, then select and formula-ize the top {num_alphas}.
            3. Test mentally for edge cases (e.g., NaN handling via forward-fill or drop).

            OUTPUT: Strictly valid JSON (no extra text):
            [
                {{
                    "alphas": ["formula1", "formula2", ..., "formula{{num_alphas}}"],
                    "thoughts": "1-2 sentences on rationale, key assumptions (e.g., market regime), and 2-3 refinement ideas for the next batch (e.g., add sector filters)."
                }}
            ]

            CRITICAL: Output EXCLUSIVELY the JSON array above. Any deviation (text, code blocks) will cause errors—stick to raw JSON.
        """
        responses = self.llm_generate(prompt)
        # print(responses)

        data = json.loads(responses)

        if not data:
            logger.warning(f"[{ticker}] No responses. Raw: {responses[:500]}")
        
        with open(RET_DIR / f"{ticker}.json", "w") as f:
            json.dump(data, f, indent=4)

        logger.info(f"[{ticker}] json initial returns saved.")
        return
    
    def generate_later_alphas(self, ticker: str, batch: pd.DataFrame):
        num_alphas = self.num_alphas
        if batch.empty:
            logger.error(f"[{ticker}] No bactch data")
            return
        
        try:
            with open(RET_DIR / f"{ticker}.json", "r") as f:
                prev_data = json.load(f) 
        except FileExistsError:
                prev_data = []

        prev_rets = prev_data[-1]
        pre_alphas = prev_rets["alphas"]
        pre_alphas_str = '\n '.join([f"{alpha}," for i, alpha in enumerate(pre_alphas)]) # merge the list of strings into a string
        pre_thoughts = prev_rets["thoughts"]
        
        json_batch = batch.to_json(orient='records')
        prompt = f"""
            You are an expert quantitative researcher specializing in alpha generation for stock price prediction. Build on prior work to iteratively improve signals for short-term directional moves (1-5 days ahead) in {ticker}, incorporating new data insights.

            FULL INPUT DATA: {json_batch}  # Latest JSON array of daily OHLCV + technical indicators for {ticker}.
            PREVIOUS ALPHAS: {pre_alphas_str}  # Formulas from last batch.
            PREVIOUS THOUGHTS: {pre_thoughts}  # Rationale, assumptions, and suggested refinements (e.g., normalize volatility, diversify factors).

            TASK: Refine the previous {num_alphas} alphas or evolve them into {num_alphas} new/improved versions, using only existing columns. Base changes on prior thoughts and fresh data patterns (e.g., tweak windows if volatility spiked). Each alpha: Simple executable formula (e.g., ts_zscore(close / sma(close, 20), 60)), roughly -1 to +1 normalized where fitting. Prioritize:
            - Conciseness: Tight math with economic intuition.
            - Non-leakage: Strictly backward-looking.
            - Diversity: Balance factors; avoid redundancy.

            PROCESS:
            1. Re-inspect columns + prior alphas for synergies or weaknesses (e.g., correlate with returns mentally).
            2. Apply refinements (e.g., add decay, combine signals) and formula-ize {num_alphas} variants.
            3. Evaluate: Which hold up in current batch? Flag drops.

            OUTPUT: Respond with ONLY the following valid JSON object—no extra text, markdown, or explanations:
            {{
            "alphas": ["formula1", "formula2", ..., "formula{{num_alphas}}"],
            "thoughts": "1-2 sentences on rationale, key assumptions (e.g., market regime), and 2-3 refinement ideas for the next batch (e.g., add sector filters)."
            }}

            CRITICAL: Output EXCLUSIVELY the JSON array above. Any deviation (text, code blocks) will cause errors—stick to raw JSON.
            """
        responses = self.llm_generate(prompt)
        new_entry = json.loads(responses)

        if not new_entry:
            logger.warning(f"[{ticker}] No responses. Raw: {responses[:500]}")

        prev_data.append(new_entry)     
        with open(RET_DIR / f"{ticker}.json", "w") as f:
            json.dump(prev_data, f, indent=4)

        logger.info(f"[{ticker}] json further returns saved.")
        return
    
    def run(self, ticker: str, batch_size: int):
        df = self.load_data(ticker)
        if df.empty:
            logger.error(f"[{ticker}] No data")
        
        df['Date'] = pd.to_datetime(df['Date'])
        df['cum_days'] = (df['Date'] - df['Date'].min()).dt.days
        df['batch_id'] = df['cum_days'] // batch_size

        for batch_id, batch in df.groupby('batch_id'):
            # print(batch_id)
            if batch_id == 0:
                self.generate_initial_alphas(ticker, batch)
            else:
                self.generate_later_alphas(ticker, batch)
        return 