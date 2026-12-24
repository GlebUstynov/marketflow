from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import streamlit as st

from backend.analytics.financial import (
    calculate_annualized_volatility,
    calculate_benchmark_comparison,
    calculate_correlation_matrix,
    calculate_cumulative_returns,
    calculate_daily_returns,
    calculate_moving_averages,
    calculate_rolling_volatility,
)
from backend.analytics.risk import calculate_risk_summary
from backend.database.connection import get_engine
from backend.database.csv_storage import load_processed_data
from backend.database.postgres_storage import load_market_data as load_pg_market_data
from backend.pipeline import MarketDataPipeline
from backend.processing.normalization import REQUIRED_COLUMNS, validate_market_data_with_report

ROOT_DIR = Path(__file__).resolve().parent.parent
PROCESSED_CSV = ROOT_DIR / "data" / "processed" / "market_data.csv"
DEFAULT_SYMBOLS = ["AAPL", "NVDA", "SPY"]


def _to_datetime_frame(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    if "date" in out.columns:
        out["date"] = pd.to_datetime(out["date"], errors="coerce")
    if "symbol" in out.columns:
        out["symbol"] = out["symbol"].astype(str).str.strip().str.upper()
    out = out.dropna(subset=[c for c in ("date", "symbol") if c in out.columns])
    if {"symbol", "date"}.issubset(out.columns):
        out = out.sort_values(["symbol", "date"])
    return out.reset_index(drop=True)


def generate_sample_data(symbols: list[str] | None = None, periods: int = 260) -> pd.DataFrame:
    target = [s.upper() for s in (symbols or DEFAULT_SYMBOLS)]
    periods = max(int(periods), 2)
    rng = np.random.default_rng(42)
    dates = pd.bdate_range(end=pd.Timestamp("2024-12-31"), periods=periods)

    bases = {"AAPL": 190.0, "NVDA": 125.0, "SPY": 480.0}
    vols = {"AAPL": 52_000_000, "NVDA": 240_000_000, "SPY": 65_000_000}
    spike_pairs = [(48, -0.052), (82, 0.056), (145, -0.061), (210, 0.049), (244, -0.055)]

    frames: list[pd.DataFrame] = []
    for sym in target:
        start = bases.get(sym, 150.0)
        rets = rng.normal(0.0011, 0.015, size=periods)
        for idx, val in spike_pairs:
            if idx < periods:
                rets[idx] = val

        close = start * np.cumprod(1.0 + rets)
        open_p = np.roll(close, 1)
        open_p[0] = start
        spread = np.abs(rng.normal(0.008, 0.005, size=periods))
        high = np.maximum(open_p, close) * (1.0 + spread)
        low = np.minimum(open_p, close) * (1.0 - spread)
        volume = (vols.get(sym, 30_000_000) * rng.uniform(0.6, 1.6, size=periods)).astype(np.int64)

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
    return _to_datetime_frame(pd.concat(frames, ignore_index=True))


def enrich_with_backend_analytics(df: pd.DataFrame, benchmark: str = "SPY") -> pd.DataFrame:
    norm = _to_datetime_frame(df)
    if norm.empty:
        return norm

    enriched = calculate_daily_returns(norm)
    enriched = calculate_cumulative_returns(enriched)
    enriched = calculate_moving_averages(enriched, windows=(20, 50, 200))
    enriched = calculate_rolling_volatility(enriched, window=20)
    enriched = calculate_annualized_volatility(enriched, trading_days=252)
    if benchmark in set(enriched["symbol"].unique()):
        enriched = calculate_benchmark_comparison(enriched, benchmark=benchmark)
    return _to_datetime_frame(enriched)


def _load_offline_storage() -> tuple[pd.DataFrame, str]:
    if os.environ.get("MARKETFLOW_DB_PASSWORD"):
        try:
            pg_df = load_pg_market_data()
            if isinstance(pg_df, pd.DataFrame) and not pg_df.empty:
                valid_df, _ = validate_market_data_with_report(_to_datetime_frame(pg_df))
                if not valid_df.empty:
                    return valid_df, "PostgreSQL Cache"
        except Exception:
            pass

    csv_df = load_processed_data(str(PROCESSED_CSV))
    if isinstance(csv_df, pd.DataFrame) and not csv_df.empty:
        valid_df, _ = validate_market_data_with_report(_to_datetime_frame(csv_df))
        if not valid_df.empty:
            return valid_df, "CSV Fallback"

    return pd.DataFrame(columns=REQUIRED_COLUMNS), "Unavailable"


@st.cache_data(show_spinner=False)
def _load_market_data_cached(cache_nonce: int, run_online_etl: bool) -> dict[str, Any]:
    _ = cache_nonce
    quality_report: dict[str, int | float] | None = None
    etl_error: str | None = None

    if run_online_etl:
        try:
            pipeline = MarketDataPipeline(symbols=DEFAULT_SYMBOLS, period="5y", interval="1d")
            raw_df = pipeline.run()
            quality_report = pipeline.quality_report or None
            if isinstance(raw_df, pd.DataFrame) and not raw_df.empty:
                valid_df, rep = validate_market_data_with_report(_to_datetime_frame(raw_df))
                quality_report = quality_report or rep
                if not valid_df.empty:
                    return {
                        "df": enrich_with_backend_analytics(valid_df),
                        "mode": "Online",
                        "source_label": "Yahoo Finance (ETL)",
                        "is_sample": False,
                        "quality_report": quality_report,
                        "error": None,
                    }
        except Exception as exc:
            etl_error = str(exc)

    offline_df, storage_label = _load_offline_storage()
    if not offline_df.empty:
        return {
            "df": enrich_with_backend_analytics(offline_df),
            "mode": "Offline",
            "source_label": storage_label,
            "is_sample": False,
            "quality_report": None,
            "error": etl_error,
        }

    sample_df = generate_sample_data(DEFAULT_SYMBOLS)
    return {
        "df": enrich_with_backend_analytics(sample_df),
        "mode": "Sample Data",
        "source_label": "Sample Data",
        "is_sample": True,
        "quality_report": None,
        "error": etl_error,
    }


def load_market_data() -> dict[str, Any]:
    nonce = int(st.session_state.get("mf_data_nonce", 0))
    run_online = bool(st.session_state.get("mf_run_online_etl", False))
    payload = _load_market_data_cached(nonce, run_online)
    if run_online:
        st.session_state["mf_run_online_etl"] = False
    return payload


def trigger_online_etl_refresh() -> None:
    st.session_state["mf_run_online_etl"] = True
    st.session_state["mf_data_nonce"] = int(st.session_state.get("mf_data_nonce", 0)) + 1
    _load_market_data_cached.clear()


def compute_asset_summary(df: pd.DataFrame, source_label: str) -> pd.DataFrame:
    norm = _to_datetime_frame(df)
    rows: list[dict[str, Any]] = []
    for sym, grp in norm.groupby("symbol", sort=True):
        if grp.empty:
            continue
        last_close = float(grp["close"].iloc[-1])
        first_close = float(grp["close"].iloc[0])
        prev_close = float(grp["close"].iloc[-2]) if len(grp) >= 2 else np.nan
        daily_ret = (last_close - prev_close) / prev_close if pd.notna(prev_close) and prev_close else np.nan
        cum_ret = (last_close - first_close) / first_close if first_close else np.nan
        delta_abs = last_close - prev_close if pd.notna(prev_close) else np.nan
        rows.append(
            {
                "Symbol": sym,
                "Latest Close": round(last_close, 2),
                "Daily Return": daily_ret,
                "Cumulative Return": cum_ret,
                "Volume": int(grp["volume"].iloc[-1]),
                "Source": source_label,
                "Last Date": grp["date"].iloc[-1].strftime("%b %d, %Y"),
                "Delta Abs": delta_abs,
            }
        )
    return pd.DataFrame(rows)


def compute_risk_metrics(df: pd.DataFrame, risk_free_rate: float = 0.043) -> pd.DataFrame:
    norm = _to_datetime_frame(df)
    if "daily_return" not in norm.columns:
        norm = calculate_daily_returns(norm)
    return calculate_risk_summary(norm, risk_free_rate=risk_free_rate)


def compute_correlation(df: pd.DataFrame) -> pd.DataFrame:
    norm = _to_datetime_frame(df)
    if "daily_return" not in norm.columns:
        norm = calculate_daily_returns(norm)
    return calculate_correlation_matrix(norm)


def compute_benchmark_curve(full_df: pd.DataFrame, symbol: str, benchmark: str = "SPY") -> pd.DataFrame:
    norm = _to_datetime_frame(full_df)
    asset = norm[norm["symbol"] == symbol][["date", "close"]].rename(columns={"close": "asset_close"})
    bench = norm[norm["symbol"] == benchmark][["date", "close"]].rename(columns={"close": "bench_close"})
    if asset.empty or bench.empty:
        return pd.DataFrame()
    merged = pd.merge(asset, bench, on="date", how="inner").sort_values("date")
    if merged.empty:
        return pd.DataFrame()
    merged["asset_cum_return"] = (merged["asset_close"] / float(merged["asset_close"].iloc[0])) - 1.0
    merged["benchmark_cum_return"] = (merged["bench_close"] / float(merged["bench_close"].iloc[0])) - 1.0
    return merged


def detect_anomalies_stub(
    full_df: pd.DataFrame,
    symbol: str,
    start_date: Any,
    end_date: Any,
    anomaly_type: str = "Return",
    window: int = 20,
    threshold: float = 3.0,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    norm = _to_datetime_frame(full_df)
    sub = norm[norm["symbol"] == symbol].sort_values("date").copy()
    if sub.empty:
        return pd.DataFrame(), pd.DataFrame()
    if "daily_return" not in sub.columns:
        sub = calculate_daily_returns(sub)

    series = sub["volume"].astype(float) if anomaly_type == "Volume" else sub["daily_return"].astype(float)
    roll_mean = series.rolling(int(window), min_periods=int(window)).mean().shift(1)
    roll_std = series.rolling(int(window), min_periods=int(window)).std(ddof=1).shift(1)
    sub["z_score"] = (series - roll_mean) / roll_std.replace(0, np.nan)
    sub["is_anomaly"] = sub["z_score"].abs() >= float(threshold)

    sliced = sub[(sub["date"].dt.date >= start_date) & (sub["date"].dt.date <= end_date)].copy()
    events = sliced[sliced["z_score"].notna() & sliced["is_anomaly"].fillna(False)].copy()
    if not events.empty:
        events["Event"] = (
            np.where(events["z_score"] > 0, "Unusually high volume", "Unusually low volume")
            if anomaly_type == "Volume"
            else np.where(events["z_score"] < 0, "Large negative return", "Large positive return")
        )
    return sliced, events


def get_postgres_status() -> str:
    if not os.environ.get("MARKETFLOW_DB_PASSWORD"):
        return "Not checked"
    try:
        engine = get_engine()
        with engine.connect():
            return "Connected"
    except Exception:
        return "Unavailable"
