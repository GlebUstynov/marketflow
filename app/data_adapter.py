from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd
import streamlit as st

APP_DIR = Path(__file__).resolve().parent
ROOT_DIR = APP_DIR.parent
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
FALLBACK_CSV = PROCESSED_DIR / "processed_market_data.csv"


REQUIRED_CORE_COLUMNS = ["date", "symbol", "open", "high", "low", "close", "volume"]
PRICE_COLUMNS = ["open", "high", "low", "close"]
DEFAULT_SYMBOLS = ["AAPL", "NVDA", "SPY"]


def validate_and_normalize_ohlcv(df: pd.DataFrame) -> pd.DataFrame:
    
    missing = [col for col in REQUIRED_CORE_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(f"No invalid columns found: {', '.join(missing)}")

    out = df.copy()
    out["date"] = pd.to_datetime(out["date"], errors="coerce")
    out["symbol"] = out["symbol"].astype(str).str.strip().str.upper()

    for col in PRICE_COLUMNS:
        out[col] = pd.to_numeric(out[col], errors="coerce")
    out["volume"] = pd.to_numeric(out["volume"], errors="coerce")

    
    out = out.dropna(subset=REQUIRED_CORE_COLUMNS)
    out = out[
        (out["open"] > 0)
        & (out["high"] > 0)
        & (out["low"] > 0)
        & (out["close"] > 0)
        & (out["volume"] >= 0)
    ]

    
    max_body = out[["open", "close", "low"]].max(axis=1)
    min_body = out[["open", "close", "high"]].min(axis=1)
    out = out[(out["high"] >= max_body) & (out["low"] <= min_body)]

    out["volume"] = out["volume"].astype(np.int64)
    out = out.sort_values(["symbol", "date"]).drop_duplicates(
        subset=["date", "symbol"], keep="last"
    )

    if out.empty:
        raise ValueError("After validation, the DataFrame is empty. No valid OHLCV data found.")
    return out.reset_index(drop=True)


def add_analytics_columns(df: pd.DataFrame) -> pd.DataFrame:
   
    parts: list[pd.DataFrame] = []
    for _, grp in df.groupby("symbol", sort=True):
        g = grp.sort_values("date").copy()
        if "daily_return" not in g.columns:
            g["daily_return"] = g["close"].pct_change()
        if "cumulative_return" not in g.columns:
            first_close = float(g["close"].iloc[0])
            g["cumulative_return"] = (g["close"] / first_close) - 1.0
        if "ma_20" not in g.columns:
            g["ma_20"] = g["close"].rolling(window=20, min_periods=20).mean()
        if "volatility_20" not in g.columns:
            g["volatility_20"] = g["daily_return"].rolling(window=20, min_periods=20).std(ddof=1)
        parts.append(g)

    result = pd.concat(parts, ignore_index=True)
    return result.sort_values(["symbol", "date"]).reset_index(drop=True)


def generate_sample_data(symbols: list[str] | None = None, periods: int = 260) -> pd.DataFrame:
   
    target_symbols = symbols or DEFAULT_SYMBOLS
    rng = np.random.default_rng(42)
    dates = pd.bdate_range(end=pd.Timestamp("2024-12-31"), periods=periods)

    starting_prices = {"AAPL": 190.0, "NVDA": 125.0, "SPY": 480.0}
    base_volumes = {"AAPL": 52_000_000, "NVDA": 240_000_000, "SPY": 65_000_000}

    frames: list[pd.DataFrame] = []
    for sym in target_symbols:
        start = starting_prices.get(sym, 150.0)
        rets = rng.normal(loc=0.0011, scale=0.015, size=periods)
        spike_idx = [48, 82, 145, 210, 244]
        rets[[i for i in spike_idx if i < periods]] = [-0.052, 0.056, -0.061, 0.049, -0.055]

        close = start * np.cumprod(1.0 + rets)
        open_p = np.roll(close, 1)
        open_p[0] = start
        spread = np.abs(rng.normal(0.008, 0.005, size=periods))
        high = np.maximum(open_p, close) * (1.0 + spread)
        low = np.minimum(open_p, close) * (1.0 - spread)
        volume = (
            base_volumes.get(sym, 30_000_000) * rng.uniform(0.55, 1.65, size=periods)
        ).astype(np.int64)

        frames.append(
            pd.DataFrame(
                {
                    "date": dates,
                    "symbol": sym,
                    "open": np.round(open_p, 2),
                    "high": np.round(high, 2),
                    "low": np.round(low, 2),
                    "close": np.round(close, 2),
                    "volume": volume,
                }
            )
        )

    raw = pd.concat(frames, ignore_index=True)
    return add_analytics_columns(validate_and_normalize_ohlcv(raw))


@st.cache_data(show_spinner=False)
def load_market_data() -> tuple[pd.DataFrame, str, bool]:
    
    candidates: list[Path] = []
    if PROCESSED_DIR.exists():
        candidates = sorted(
            [p for p in PROCESSED_DIR.glob("*.csv") if p.stat().st_size > 0],
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
    if not candidates and FALLBACK_CSV.exists() and FALLBACK_CSV.stat().st_size > 0:
        candidates = [FALLBACK_CSV]

    for csv_path in candidates:
        try:
            df = pd.read_csv(csv_path, encoding="utf-8")
            df = validate_and_normalize_ohlcv(df)
            df = add_analytics_columns(df)
            return df, f"CSV ({csv_path.name})", False
        except Exception:
            continue

    return generate_sample_data(DEFAULT_SYMBOLS), "Sample Data", True




def compute_asset_summary(df: pd.DataFrame, is_sample: bool) -> pd.DataFrame:
    tag = "Sample Data" if is_sample else "Processed CSV"
    rows = []
    for sym, grp in df.groupby("symbol", sort=True):
        grp = grp.sort_values("date")
        if len(grp) < 2:
            continue
        last_close = float(grp["close"].iloc[-1])
        prev_close = float(grp["close"].iloc[-2])
        first_close = float(grp["close"].iloc[0])
        daily_ret = (last_close - prev_close) / prev_close if prev_close else 0.0
        cum_ret = (last_close - first_close) / first_close if first_close else 0.0
        rows.append(
            {
                "Asset": sym,
                "Latest Close": round(last_close, 2),
                "Daily Return": daily_ret,          # доля (0.025 = 2.5%)
                "Cumulative Return": cum_ret,       # доля
                "Volume": int(grp["volume"].iloc[-1]),
                "Source": tag,
                "Last Date": grp["date"].iloc[-1].strftime("%b %d, %Y"),
                "Delta Abs": last_close - prev_close,
            }
        )
    return pd.DataFrame(rows)


def compute_risk_metrics(df: pd.DataFrame, rf_annual: float = 0.043) -> pd.DataFrame:
    
    rows = []
    for sym, grp in df.groupby("symbol", sort=True):
        grp = grp.sort_values("date").copy()
        rets = grp["close"].pct_change().dropna()
        if len(rets) < 2:
            continue
        vol_ann = float(rets.std(ddof=1) * np.sqrt(252))
        mean_ann = float(rets.mean() * 252)
        sharpe = (mean_ann - rf_annual) / vol_ann if vol_ann > 0 else 0.0
        running_max = grp["close"].cummax()
        max_dd = float(((grp["close"] / running_max) - 1.0).min())
        var_95 = float(np.percentile(rets, 5))
        rows.append(
            {
                "Asset": sym,
                "Volatility": vol_ann,
                "Sharpe Ratio": sharpe,
                "Max Drawdown": max_dd,
                "VaR (95%)": var_95,
            }
        )
    return pd.DataFrame(rows)


def compute_correlation_matrix(df: pd.DataFrame) -> pd.DataFrame:
    piv = df.pivot(index="date", columns="symbol", values="close").sort_index()
    return piv.pct_change().dropna(how="all").corr()


def detect_anomalies(
    df: pd.DataFrame,
    symbol: str,
    method: str = "Z-Score",
    threshold: float = 3.0,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """TODO(backend): перенести в backend/analytics/."""
    sub = df[df["symbol"] == symbol].sort_values("date").copy()
    sub["daily_return"] = sub["close"].pct_change().fillna(0.0)

    if method == "IQR":
        q1, q3 = sub["daily_return"].quantile(0.25), sub["daily_return"].quantile(0.75)
        iqr = q3 - q1
        denom = iqr if iqr > 0 else 1e-9
        sub["score"] = (sub["daily_return"] - sub["daily_return"].median()) / denom
    else:
        std = float(sub["daily_return"].std(ddof=1))
        mean = float(sub["daily_return"].mean())
        sub["score"] = (sub["daily_return"] - mean) / std if std > 0 else 0.0

    sub["is_anomaly"] = sub["score"].abs() >= float(threshold)
    events = sub[sub["is_anomaly"]].copy()
    events["Event"] = np.where(
        events["daily_return"] < 0, "Large negative return", "Large positive return"
    )
    return sub, events


def get_etl_telemetry(df: pd.DataFrame, is_sample: bool) -> dict:
    
    history = pd.DataFrame(
        [
            {"Run Time": "Dec 31, 2024 21:17:03", "Status": "Success", "Rows Processed": len(df), "Duration": "00:00:14"},
        ]
    )
    dates = pd.date_range("2024-12-22", "2024-12-31", freq="D")
    quality_trend = pd.DataFrame(
        {
            "Date": dates,
            "Missing Values": [0] * len(dates),
            "Duplicate Rows": [0] * len(dates),
            "Invalid Rows": [0] * len(dates),
        }
    )
    return {
        "db_status": "Sample / Stub" if is_sample else "Processed CSV",
        "db_uri": "postgresql://localhost:5432/marketflow (stub)",
        "source": "Yahoo Finance (yfinance)",
        "last_ingestion": df["date"].max().strftime("%b %d, %Y") if not df.empty else "N/A",
        "total_rows": int(len(df)),
        "missing": 0,
        "duplicates": 0,
        "invalid": 0,
        "history": history,
        "quality_trend": quality_trend,
    }
