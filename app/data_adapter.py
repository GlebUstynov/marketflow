from __future__ import annotations

import os
from typing import Any

import numpy as np
import pandas as pd
import streamlit as st
from sqlalchemy import text

from backend.analytics.anomalies import (
    calculate_anomaly_summary,
    detect_return_anomalies,
    detect_volume_anomalies,
)
from backend.database.connection import get_engine
from backend.pipeline import run_pipeline_with_metadata
from backend.service import build_analytics

DEFAULT_SYMBOLS = ["AAPL", "AMD", "MSFT", "NVDA", "SPY", "TSLA"]
DEFAULT_BENCHMARK = "SPY"
DEFAULT_RISK_FREE_RATE = 0.0
DEFAULT_TRADING_DAYS = 252
DEFAULT_CONFIDENCE_LEVEL = 0.95
REQUIRED_CORE_COLUMNS = {"date", "symbol", "open", "high", "low", "close", "volume"}

BUNDLE_KEY = "mf_pipeline_bundle"
ANALYTICS_KEY = "mf_analytics_bundle"

MODE_LABELS = {
    "online": "Online",
    "offline": "Offline",
    "sample": "Sample",
    "unknown": "Unknown",
}

SOURCE_LABELS = {
    "yahoo_finance": "Yahoo Finance",
    "postgresql": "PostgreSQL",
    "csv": "CSV",
    "sample_data": "Sample Data",
    "none": "None",
    "unknown": "Unknown",
}


def format_mode_label(mode: Any) -> str:
    key = str(mode or "unknown").strip().lower()
    return MODE_LABELS.get(key, str(mode or "N/A"))


def format_source_label(source: Any) -> str:
    key = str(source or "unknown").strip().lower()
    return SOURCE_LABELS.get(key, str(source or "N/A"))


def normalize_market_frame(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame()
    out = df.copy()
    if "date" in out.columns:
        out["date"] = pd.to_datetime(out["date"], errors="coerce").dt.tz_localize(None).dt.normalize()
    if "symbol" in out.columns:
        out["symbol"] = out["symbol"].astype(str).str.strip().str.upper()
    subset = [c for c in ("date", "symbol") if c in out.columns]
    if subset:
        out = out.dropna(subset=subset)
    if {"symbol", "date"}.issubset(out.columns):
        out = out.drop_duplicates(subset=["symbol", "date"], keep="last").sort_values(["symbol", "date"])
    return out.reset_index(drop=True)


def _generate_sample_data(symbols: list[str], periods: int = 260) -> pd.DataFrame:
    periods = max(int(periods), 2)
    rng = np.random.default_rng(42)
    dates = pd.bdate_range(end=pd.Timestamp("2026-12-23"), periods=periods)
    bases = {
        "AAPL": 190.0,
        "AMD": 150.0,
        "MSFT": 420.0,
        "NVDA": 125.0,
        "SPY": 520.0,
        "TSLA": 240.0,
    }
    spike_pairs = [(48, -0.052), (82, 0.056), (145, -0.061), (210, 0.049), (244, -0.055)]

    frames: list[pd.DataFrame] = []
    for sym in symbols:
        start = bases.get(sym, 150.0)
        rets = rng.normal(0.0008, 0.016, size=periods)
        for idx, val in spike_pairs:
            if idx < periods:
                rets[idx] = val
        close = start * np.cumprod(1.0 + rets)
        open_p = np.roll(close, 1)
        open_p[0] = start
        spread = np.abs(rng.normal(0.008, 0.005, size=periods))
        high = np.maximum(open_p, close) * (1.0 + spread)
        low = np.minimum(open_p, close) * (1.0 - spread)
        volume = (35_000_000 * rng.uniform(0.6, 1.6, size=periods)).astype(np.int64)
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
    return normalize_market_frame(pd.concat(frames, ignore_index=True))


def _build_analytics_safe(
    data: pd.DataFrame,
    benchmark: str = DEFAULT_BENCHMARK,
    risk_free_rate: float = DEFAULT_RISK_FREE_RATE,
    anomaly_window: int = 20,
    anomaly_threshold: float = 3.0,
) -> dict[str, Any]:
    norm = normalize_market_frame(data)
    if norm.empty or not REQUIRED_CORE_COLUMNS.issubset(norm.columns):
        return {}
    try:
        result = build_analytics(
            norm,
            benchmark=benchmark,
            risk_free_rate=risk_free_rate,
            trading_days=DEFAULT_TRADING_DAYS,
            confidence_level=DEFAULT_CONFIDENCE_LEVEL,
            anomaly_window=anomaly_window,
            anomaly_threshold=anomaly_threshold,
        )
    except KeyError:
        return {}
    result["market_data"] = normalize_market_frame(result.get("market_data", norm))
    return result


def load_pipeline_session(
    symbols: list[str] | None = None,
    period: str = "5y",
    interval: str = "1d",
    force_etl: bool = False,
) -> dict[str, Any]:
    if not force_etl and BUNDLE_KEY in st.session_state:
        return st.session_state[BUNDLE_KEY]

    target = [s.strip().upper() for s in (symbols or DEFAULT_SYMBOLS)]
    error_msg: str | None = None
    is_sample = False
    metadata: dict[str, Any] = {
        "mode": "offline",
        "source": "none",
        "requested_symbols": target,
        "received_symbols": [],
        "missing_symbols": target,
        "records": 0,
        "period": period,
        "interval": interval,
        "quality_report": None,
        "execution_time": None,
    }

    try:
        raw_df, raw_meta = run_pipeline_with_metadata(
            symbols=target,
            period=period,
            interval=interval,
        )
        if isinstance(raw_meta, dict):
            metadata.update(raw_meta)
        market_df = normalize_market_frame(raw_df)
    except Exception as exc:
        error_msg = str(exc)
        market_df = pd.DataFrame()

    if market_df.empty or not REQUIRED_CORE_COLUMNS.issubset(market_df.columns):
        is_sample = True
        market_df = _generate_sample_data(target)
        metadata["mode"] = "sample"
        metadata["source"] = "sample_data"
        metadata["received_symbols"] = sorted(market_df["symbol"].unique().tolist())
        metadata["missing_symbols"] = []
        metadata["records"] = int(len(market_df))
        metadata["quality_report"] = None

    analytics = _build_analytics_safe(
        market_df,
        benchmark=DEFAULT_BENCHMARK,
        risk_free_rate=DEFAULT_RISK_FREE_RATE,
    )
    enriched_df = analytics.get("market_data", market_df)
    mode_disp = format_mode_label(metadata.get("mode"))
    source_disp = format_source_label(metadata.get("source"))
    source_label = f"{mode_disp}: {source_disp}"

    bundle = {
        "df": enriched_df,
        "analytics": analytics,
        "metadata": metadata,
        "source_label": source_label,
        "is_sample": is_sample,
        "error": error_msg,
    }
    st.session_state[BUNDLE_KEY] = bundle
    st.session_state.pop(ANALYTICS_KEY, None)
    return bundle


def get_filtered_analytics(
    full_df: pd.DataFrame,
    assets: list[str],
    start_date: Any,
    end_date: Any,
    benchmark: str = DEFAULT_BENCHMARK,
    risk_free_rate: float = DEFAULT_RISK_FREE_RATE,
) -> dict[str, Any]:
    cache_sig = (
        tuple(assets),
        str(start_date),
        str(end_date),
        benchmark,
        float(risk_free_rate),
        int(len(full_df)),
    )
    cached = st.session_state.get(ANALYTICS_KEY)
    if isinstance(cached, dict) and cached.get("sig") == cache_sig:
        return cached.get("data", {})

    norm = normalize_market_frame(full_df)
    if norm.empty or not REQUIRED_CORE_COLUMNS.issubset(norm.columns):
        return {}

    date_slice = norm[(norm["date"].dt.date >= start_date) & (norm["date"].dt.date <= end_date)]
    if date_slice.empty:
        return {}

    slice_symbols = set(date_slice["symbol"].unique())
    calc_symbols = sorted(set(assets) | ({benchmark} if benchmark in slice_symbols else set()))
    calc_df = date_slice[date_slice["symbol"].isin(calc_symbols)]
    if calc_df.empty:
        return {}

    if benchmark in slice_symbols:
        result = _build_analytics_safe(calc_df, benchmark=benchmark, risk_free_rate=risk_free_rate)
        if result:
            st.session_state[ANALYTICS_KEY] = {"sig": cache_sig, "data": result}
            return result

    enriched = calc_df.copy()
    if "daily_return" not in enriched.columns:
        enriched["daily_return"] = enriched.groupby("symbol")["close"].pct_change(fill_method=None)
    if "cumulative_return" not in enriched.columns:
        enriched["cumulative_return"] = (
            enriched.groupby("symbol")["close"].transform(
                lambda s: s / float(s.iloc[0]) - 1.0 if float(s.iloc[0]) else np.nan
            )
        )

    asset_only = enriched[enriched["symbol"].isin(assets)]
    pivot_ret = asset_only.pivot(index="date", columns="symbol", values="daily_return")
    corr_matrix = pivot_ret.corr() if pivot_ret.shape[1] >= 2 else pd.DataFrame()

    risk_rows: list[dict[str, Any]] = []
    for sym, grp in asset_only.groupby("symbol", sort=True):
        rets = grp["daily_return"].dropna()
        peak = grp["close"].cummax()
        dd = ((grp["close"] - peak) / peak.replace(0, np.nan)).min()
        std_val = float(rets.std(ddof=1)) if len(rets) > 1 else np.nan
        mean_val = float(rets.mean()) if not rets.empty else np.nan
        rf_daily = risk_free_rate / DEFAULT_TRADING_DAYS
        sharpe = (
            ((mean_val - rf_daily) / std_val) * np.sqrt(DEFAULT_TRADING_DAYS)
            if pd.notna(std_val) and std_val > 0
            else np.nan
        )
        var_val = float(-np.quantile(rets, 1.0 - DEFAULT_CONFIDENCE_LEVEL)) if not rets.empty else np.nan
        risk_rows.append(
            {
                "symbol": sym,
                "sharpe_ratio": sharpe,
                "max_drawdown": float(dd) if pd.notna(dd) else np.nan,
                "historical_var": var_val,
            }
        )

    result = {
        "market_data": enriched,
        "risk_summary": pd.DataFrame(risk_rows),
        "correlation_matrix": corr_matrix,
        "anomaly_summary": pd.DataFrame(),
        "benchmark_fallback": True,
    }
    st.session_state[ANALYTICS_KEY] = {"sig": cache_sig, "data": result}
    return result


def run_anomalies_from_backend(
    full_df: pd.DataFrame,
    symbol: str,
    start_date: Any,
    end_date: Any,
    anomaly_type: str,
    window: int,
    threshold: float,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    norm = normalize_market_frame(full_df)
    sub = norm[norm["symbol"] == symbol].copy()
    if sub.empty:
        return pd.DataFrame(), pd.DataFrame(), pd.DataFrame()

    if anomaly_type == "Volume":
        scored = detect_volume_anomalies(sub, window=int(window), threshold=float(threshold))
        z_col, flag_col = "volume_zscore", "is_volume_anomaly"
        pos_label, neg_label = "High volume spike", "Low volume drop"
    else:
        scored = detect_return_anomalies(sub, window=int(window), threshold=float(threshold))
        z_col, flag_col = "return_zscore", "is_return_anomaly"
        pos_label, neg_label = "Positive return outlier", "Negative return outlier"

    scored = normalize_market_frame(scored)
    summary_df = calculate_anomaly_summary(scored)

    sliced = scored[(scored["date"].dt.date >= start_date) & (scored["date"].dt.date <= end_date)].copy()
    sliced["active_zscore"] = scored.loc[sliced.index, z_col] if z_col in scored.columns else np.nan
    sliced["active_flag"] = scored.loc[sliced.index, flag_col].fillna(False) if flag_col in scored.columns else False

    events = sliced[sliced["active_zscore"].notna() & sliced["active_flag"]].copy()
    if not events.empty:
        events["Event"] = np.where(events["active_zscore"] > 0, pos_label, neg_label)
    return sliced, events, summary_df


def get_postgres_status() -> tuple[str, str]:
    if not os.environ.get("MARKETFLOW_DB_PASSWORD"):
        return "Missing Password", "warn"
    try:
        engine = get_engine()
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return "Connected", "ok"
    except Exception:
        return "Unavailable", "err"
