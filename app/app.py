from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


# 1. APP SETTINGS

st.set_page_config(
    page_title="MarketFlow",
    page_icon="📈",
    layout="wide",
)

APP_DIR = Path(__file__).resolve().parent
DATA_PATH = APP_DIR / "data" / "processed_market_data.csv"

REQUIRED_COLUMNS = [
    "date", "symbol", "open", "high", "low", "close", "volume"
]
PRICE_COLUMNS = ["open", "high", "low", "close"]

# 2. SAMPLE DATA

def generate_sample_data() -> pd.DataFrame:
    """Create reproducible demonstration data. This is not real market data."""
    rng = np.random.default_rng(42)
    dates = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=260)

    starting_prices = {
        "AAPL": 190.0,
        "NVDA": 125.0,
        "SPY": 520.0,
    }

    frames = []

    for symbol, starting_price in starting_prices.items():
        daily_returns = rng.normal(0.0004, 0.018, len(dates))
        closes = starting_price * np.cumprod(1 + daily_returns)

        previous_close = starting_price
        rows = []

        for date, close in zip(dates, closes):
            open_price = previous_close * (1 + rng.normal(0, 0.004))
            high = max(open_price, close) * (1 + rng.uniform(0.001, 0.012))
            low = min(open_price, close) * (1 - rng.uniform(0.001, 0.012))
            volume = int(rng.integers(1_000_000, 12_000_000))

            rows.append({
                "date": date,
                "symbol": symbol,
                "open": round(float(open_price), 4),
                "high": round(float(high), 4),
                "low": round(float(low), 4),
                "close": round(float(close), 4),
                "volume": volume,
            })
            previous_close = close

        frames.append(pd.DataFrame(rows))

    return pd.concat(frames, ignore_index=True)

# 3. LOAD AND STANDARDIZE DATA

def load_data() -> tuple[pd.DataFrame, str]:
    """
    Load the backend CSV if present; otherwise use sample data.
    Expected columns: date, symbol, open, high, low, close, volume.
    """
    if DATA_PATH.exists():
        data = pd.read_csv(DATA_PATH)
        source = "Backend CSV"
    else:
        data = generate_sample_data()
        source = "Synthetic demo data"

    data.columns = [str(column).strip().lower() for column in data.columns]

    missing_columns = [column for column in REQUIRED_COLUMNS if column not in data.columns]
    if missing_columns:
        raise ValueError(
            "CSV is missing required columns: " + ", ".join(missing_columns)
        )

    data = data.copy()
    data["date"] = pd.to_datetime(data["date"], errors="coerce")
    data["symbol"] = data["symbol"].astype("string").str.strip().str.upper()

    for column in PRICE_COLUMNS + ["volume"]:
        data[column] = pd.to_numeric(data[column], errors="coerce")

    data = data.sort_values(["symbol", "date"], na_position="last").reset_index(drop=True)

    # Recalculate indicators consistently from close prices.
    grouped_close = data.groupby("symbol", sort=False)["close"]
    data["daily_return"] = grouped_close.pct_change(fill_method=None)
    data["cumulative_return"] = (
        (1 + data["daily_return"].fillna(0))
        .groupby(data["symbol"], sort=False)
        .cumprod() - 1
    )
    data["ma_20"] = (
        data.groupby("symbol", sort=False)["close"]
        .transform(lambda series: series.rolling(window=20, min_periods=1).mean())
    )
    data["volatility_20"] = (
        data.groupby("symbol", sort=False)["daily_return"]
        .transform(lambda series: series.rolling(window=20, min_periods=2).std() * np.sqrt(252))
    )

    return data, source



