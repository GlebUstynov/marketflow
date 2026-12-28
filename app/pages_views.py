from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

from app.charts import (
    anomaly_series_chart,
    benchmark_comparison_chart,
    correlation_heatmap_chart,
    drawdown_chart,
    moving_averages_chart,
    normalized_performance_chart,
    price_volume_chart,
    rolling_volatility_chart,
    zscore_chart,
)
from app.components import render_csv_export, render_kpi_row
from app.data_adapter import (
    DEFAULT_BENCHMARK,
    DEFAULT_RISK_FREE_RATE,
    DEFAULT_SYMBOLS,
    get_filtered_analytics,
    get_postgres_status,
    run_anomalies_from_backend,
)
from app.filters import render_anomaly_filters, render_multi_asset_filters
from app.styles import source_badge


def _fmt_pct(val: float) -> str:
    return "N/A" if pd.isna(val) else f"{val * 100:+.2f}%"


def _fmt_num(val: float, digits: int = 2) -> str:
    return "N/A" if pd.isna(val) else f"{val:.{digits}f}"


def render_dashboard(bundle: dict[str, Any]) -> None:
    df: pd.DataFrame = bundle["df"]
    source_label: str = bundle["source_label"]
    is_sample: bool = bundle["is_sample"]

    st.markdown(f"# Dashboard {source_badge(source_label, is_sample)}", unsafe_allow_html=True)
    assets, start_d, end_d = render_multi_asset_filters(df, DEFAULT_SYMBOLS, state_key="dash_filters")
    if not assets:
        st.warning("Select at least one asset.")
        return

    filtered = df[(df["symbol"].isin(assets)) & (df["date"].dt.date >= start_d) & (df["date"].dt.date <= end_d)]
    if filtered.empty:
        st.warning("No observations found for the selected filter.")
        return

    lead = assets[0]
    lead_df = filtered[filtered["symbol"] == lead].sort_values("date")
    if lead_df.empty:
        st.warning(f"No data for {lead}.")
        return

    last_close = float(lead_df["close"].iloc[-1])
    first_close = float(lead_df["close"].iloc[0])
    daily_ret = float(lead_df["daily_return"].iloc[-1]) if "daily_return" in lead_df.columns else float("nan")
    cum_ret = (last_close / first_close - 1.0) if first_close else float("nan")
    vol = int(lead_df["volume"].iloc[-1])

    render_kpi_row(
        [
            {"label": f"Latest Close ({lead})", "value": f"${last_close:,.2f}", "sub": lead_df["date"].iloc[-1].strftime("%b %d, %Y")},
            {"label": "Daily Return", "value": _fmt_pct(daily_ret), "tone": "positive" if pd.notna(daily_ret) and daily_ret > 0 else ("negative" if pd.notna(daily_ret) and daily_ret < 0 else "neutral")},
            {"label": "Cumulative Return", "value": _fmt_pct(cum_ret), "sub": "Selected period", "tone": "positive" if pd.notna(cum_ret) and cum_ret > 0 else ("negative" if pd.notna(cum_ret) and cum_ret < 0 else "neutral")},
            {"label": "Volume", "value": f"{vol:,}", "sub": f"({lead}, latest)"},
        ]
    )

    with st.container(border=True):
        h1, h2 = st.columns([6, 2])
        with h1:
            st.subheader(f"{lead} Price History")
        with h2:
            mode = st.radio("Chart mode", ["Candlestick", "Line"], horizontal=True, key="dash_mode", label_visibility="collapsed")
        st.plotly_chart(price_volume_chart(lead_df, lead, mode), use_container_width=True)

    lcol, rcol = st.columns([1.25, 1.0])
    with lcol:
        with st.container(border=True):
            st.subheader("Normalized Performance (Base = 100)")
            st.plotly_chart(normalized_performance_chart(filtered, assets), use_container_width=True)
    with rcol:
        with st.container(border=True):
            st.subheader("Asset Summary")
            rows = []
            for sym in assets:
                grp = filtered[filtered["symbol"] == sym].sort_values("date")
                if grp.empty:
                    continue
                lc = float(grp["close"].iloc[-1])
                fc = float(grp["close"].iloc[0])
                rows.append(
                    {
                        "Symbol": sym,
                        "Latest Close": round(lc, 2),
                        "Daily Return": float(grp["daily_return"].iloc[-1]) if "daily_return" in grp.columns else float("nan"),
                        "Cumulative Return": (lc / fc - 1.0) if fc else float("nan"),
                        "Volume": int(grp["volume"].iloc[-1]),
                        "Source": source_label,
                    }
                )
            summary = pd.DataFrame(rows)
            if not summary.empty:
                disp = summary.copy()
                disp["Daily Return"] = disp["Daily Return"].map(_fmt_pct)
                disp["Cumulative Return"] = disp["Cumulative Return"].map(_fmt_pct)
                disp["Volume"] = disp["Volume"].map(lambda v: f"{v:,}")
                st.dataframe(disp, use_container_width=True, hide_index=True)
                render_csv_export(summary, "marketflow_asset_summary.csv")


def render_analytics(bundle: dict[str, Any]) -> None:
    df: pd.DataFrame = bundle["df"]
    source_label: str = bundle["source_label"]
    is_sample: bool = bundle["is_sample"]

    st.markdown(f"# Financial & Risk Analytics {source_badge(source_label, is_sample)}", unsafe_allow_html=True)
    assets, start_d, end_d = render_multi_asset_filters(df, DEFAULT_SYMBOLS, state_key="analytics_filters")
    if not assets:
        st.warning("Select at least one asset.")
        return

    analytics = get_filtered_analytics(
        df,
        assets,
        start_d,
        end_d,
        benchmark=DEFAULT_BENCHMARK,
        risk_free_rate=DEFAULT_RISK_FREE_RATE,
    )
    if not analytics:
        st.warning("Insufficient observations for analytics in the selected range.")
        return

    calc_df: pd.DataFrame = analytics["market_data"]
    filtered = calc_df[calc_df["symbol"].isin(assets)]
    risk_df: pd.DataFrame = analytics.get("risk_summary", pd.DataFrame())
    corr_df: pd.DataFrame = analytics.get("correlation_matrix", pd.DataFrame())

    lead = assets[0]
    mrow = risk_df[risk_df["symbol"] == lead].iloc[0] if not risk_df.empty and (risk_df["symbol"] == lead).any() else None
    sharpe = float(mrow["sharpe_ratio"]) if mrow is not None and "sharpe_ratio" in mrow else float("nan")
    max_dd = float(mrow["max_drawdown"]) if mrow is not None and "max_drawdown" in mrow else float("nan")
    var_val = float(mrow["historical_var"]) if mrow is not None and "historical_var" in mrow else float("nan")

    render_kpi_row(
        [
            {"label": f"Sharpe Ratio ({lead})", "value": _fmt_num(sharpe), "tone": "positive" if pd.notna(sharpe) and sharpe > 0 else ("negative" if pd.notna(sharpe) and sharpe < 0 else "neutral")},
            {"label": f"Max Drawdown ({lead})", "value": "N/A" if pd.isna(max_dd) else f"{max_dd * 100:.2f}%", "tone": "negative" if pd.notna(max_dd) else "neutral"},
            {"label": f"Historical VaR ({lead})", "value": "N/A" if pd.isna(var_val) else f"{var_val * 100:.2f}%", "tone": "negative" if pd.notna(var_val) else "neutral"},
        ]
    )

    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            st.subheader(f"Moving Averages ({lead})")
            st.plotly_chart(moving_averages_chart(filtered, lead), use_container_width=True)
    with c2:
        with st.container(border=True):
            st.subheader(f"Annualized Rolling Volatility ({lead})")
            st.plotly_chart(rolling_volatility_chart(filtered, lead, annualized=True), use_container_width=True)

    c3, c4 = st.columns(2)
    with c3:
        with st.container(border=True):
            st.subheader("Correlation Matrix")
            if not corr_df.empty:
                st.plotly_chart(correlation_heatmap_chart(corr_df), use_container_width=True)
            else:
                st.info("Correlation matrix is unavailable.")
    with c4:
        with st.container(border=True):
            st.subheader(f"Benchmark Comparison ({lead} vs {DEFAULT_BENCHMARK})")
            st.plotly_chart(benchmark_comparison_chart(calc_df, lead, DEFAULT_BENCHMARK), use_container_width=True)

    c5, c6 = st.columns(2)
    with c5:
        with st.container(border=True):
            st.subheader(f"Drawdown ({lead})")
            st.plotly_chart(drawdown_chart(filtered, lead), use_container_width=True)
    with c6:
        with st.container(border=True):
            st.subheader("Risk Summary")
            if not risk_df.empty:
                disp = risk_df.copy()
                for col in ("max_drawdown", "historical_var"):
                    if col in disp.columns:
                        disp[col] = disp[col].map(lambda v: "N/A" if pd.isna(v) else f"{float(v) * 100:.2f}%")
                if "sharpe_ratio" in disp.columns:
                    disp["sharpe_ratio"] = disp["sharpe_ratio"].map(_fmt_num)
                st.dataframe(disp, use_container_width=True, hide_index=True)
                render_csv_export(risk_df, "marketflow_risk_summary.csv")


def render_anomalies(bundle: dict[str, Any]) -> None:
    df: pd.DataFrame = bundle["df"]
    source_label: str = bundle["source_label"]
    is_sample: bool = bundle["is_sample"]

    st.markdown(f"# Anomaly Detection {source_badge(source_label, is_sample)}", unsafe_allow_html=True)
    sym, start_d, end_d, anom_type, window, thresh = render_anomaly_filters(df)
    scored, events, summary_df = run_anomalies_from_backend(df, sym, start_d, end_d, anom_type, window, thresh)
    if scored.empty:
        st.warning("No observations for anomaly detection.")
        return

    valid_n = int(scored["active_zscore"].notna().sum())
    anom_n = int(len(events))
    rate = (anom_n / valid_n * 100.0) if valid_n else float("nan")

    render_kpi_row(
        [
            {"label": "Detected Anomalies", "value": str(anom_n), "tone": "negative" if anom_n else "neutral"},
            {"label": "Threshold", "value": f"|z| >= {thresh:.1f}", "sub": f"Window: {window}"},
            {"label": "Anomaly Rate", "value": "N/A" if pd.isna(rate) else f"{rate:.2f}%", "sub": f"{anom_n} / {valid_n}"},
            {"label": "Summary Rows", "value": str(len(summary_df)), "sub": "Backend summary"},
        ]
    )

    with st.container(border=True):
        st.subheader(f"{sym} {anom_type} Anomalies")
        st.plotly_chart(anomaly_series_chart(scored, sym, anom_type, thresh), use_container_width=True)

    lcol, rcol = st.columns([1.15, 1.0])
    with lcol:
        with st.container(border=True):
            st.subheader("Events")
            if events.empty:
                st.info("No anomalies detected.")
            else:
                cols = [c for c in ("date", "close", "volume", "active_zscore", "Event") if c in events.columns]
                st.dataframe(events[cols], use_container_width=True, hide_index=True)
                render_csv_export(events[cols], f"anomalies_{sym.lower()}.csv")
    with rcol:
        with st.container(border=True):
            st.subheader("Z-Score")
            st.plotly_chart(zscore_chart(scored, thresh), use_container_width=True)


def render_data_etl(bundle: dict[str, Any]) -> None:
    meta: dict[str, Any] = bundle.get("metadata", {})
    source_label: str = bundle["source_label"]
    is_sample: bool = bundle["is_sample"]

    st.markdown(f"# Data & ETL {source_badge(source_label, is_sample)}", unsafe_allow_html=True)
    if st.button("Run ETL Pipeline", type="primary"):
        st.session_state["mf_force_etl"] = True
        st.rerun()

    db_status = get_postgres_status()
    exec_time = meta.get("execution_time")
    exec_str = "N/A" if exec_time is None or pd.isna(exec_time) else f"{float(exec_time):.3f}s"

    render_kpi_row(
        [
            {"label": "Mode", "value": str(meta.get("mode", "N/A"))},
            {"label": "Data Source", "value": str(meta.get("source", "N/A"))},
            {"label": "PostgreSQL Status", "value": db_status},
            {"label": "Records Loaded", "value": f"{int(meta.get('records', 0)):,}"},
        ]
    )
    render_kpi_row(
        [
            {"label": "Execution Time", "value": exec_str},
            {"label": "Requested Period", "value": str(meta.get("period", "N/A"))},
            {"label": "Data Interval", "value": str(meta.get("interval", "N/A"))},
            {"label": "Available Assets", "value": str(len(meta.get("received_symbols", [])))},
        ]
    )

    st.write(
        {
            "Requested Assets": meta.get("requested_symbols", []),
            "Available Assets": meta.get("received_symbols", []),
            "Missing Assets": meta.get("missing_symbols", []),
        }
    )

    qr = meta.get("quality_report")
    if str(meta.get("mode", "")).lower() == "online" and isinstance(qr, dict) and qr:
        with st.container(border=True):
            st.subheader("Data Quality Report")
            render_kpi_row(
                [
                    {"label": "Total Records", "value": f"{int(qr.get('total_records', 0)):,}"},
                    {"label": "Valid Records", "value": f"{int(qr.get('valid_records', 0)):,}"},
                    {"label": "Rejected Records", "value": f"{int(qr.get('rejected_records', 0)):,}"},
                    {"label": "Quality Score", "value": f"{float(qr.get('quality_score', 0.0)):.2f}%"},
                ]
            )
            render_kpi_row(
                [
                    {"label": "Missing Values", "value": f"{int(qr.get('missing_values', 0)):,}"},
                    {"label": "Invalid OHLCV", "value": f"{int(qr.get('invalid_ohlcv', 0)):,}"},
                    {"label": "Duplicate Records", "value": f"{int(qr.get('duplicate_records', 0)):,}"},
                ]
            )
    else:
        st.info("Quality report is N/A outside Online ETL mode; no synthetic run history is displayed.")
