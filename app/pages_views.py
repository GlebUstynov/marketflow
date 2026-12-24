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
    DEFAULT_SYMBOLS,
    compute_asset_summary,
    compute_benchmark_curve,
    compute_correlation,
    compute_risk_metrics,
    detect_anomalies_stub,
    get_postgres_status,
    trigger_online_etl_refresh,
)
from app.filters import render_anomaly_filters, render_multi_asset_filters
from app.styles import source_badge


def _fmt_pct(val: float) -> str:
    return "N/A" if pd.isna(val) else f"{val * 100:+.2f}%"


def _fmt_num(val: float, digits: int = 2) -> str:
    return "N/A" if pd.isna(val) else f"{val:.{digits}f}"


def render_dashboard(payload: dict[str, Any]) -> None:
    df: pd.DataFrame = payload["df"]
    data_mode: str = payload["mode"]
    source_label: str = payload["source_label"]
    is_sample: bool = payload["is_sample"]

    st.markdown(f"# Dashboard {source_badge(source_label, is_sample)}", unsafe_allow_html=True)
    st.caption(f"Mode: {data_mode} | Asset overview, performance, and key market metrics")

    assets, start_d, end_d = render_multi_asset_filters(df, DEFAULT_SYMBOLS, state_key="dash_filters")
    if not assets:
        st.warning("Select at least one asset to display the dashboard.")
        return

    filtered = df[
        (df["symbol"].isin(assets))
        & (df["date"].dt.date >= start_d)
        & (df["date"].dt.date <= end_d)
    ]
    if filtered.empty:
        st.warning("No observations found for the selected assets and date range.")
        return

    summary = compute_asset_summary(filtered, source_label)
    lead = assets[0]
    matched = summary[summary["Symbol"] == lead]
    if matched.empty:
        st.warning(f"No summary metrics available for {lead}.")
        return
    row = matched.iloc[0]

    render_kpi_row(
        [
            {"label": f"Latest Close ({lead})", "value": f"${row['Latest Close']:,.2f}", "sub": row["Last Date"]},
            {
                "label": "Daily Return",
                "value": _fmt_pct(row["Daily Return"]),
                "sub": f"({_fmt_num(row['Delta Abs'])})" if pd.notna(row["Delta Abs"]) else "N/A",
                "tone": "positive" if pd.notna(row["Daily Return"]) and row["Daily Return"] > 0 else ("negative" if pd.notna(row["Daily Return"]) and row["Daily Return"] < 0 else "neutral"),
            },
            {
                "label": "Cumulative Return",
                "value": _fmt_pct(row["Cumulative Return"]),
                "sub": "(Selected period)",
                "tone": "positive" if pd.notna(row["Cumulative Return"]) and row["Cumulative Return"] > 0 else ("negative" if pd.notna(row["Cumulative Return"]) and row["Cumulative Return"] < 0 else "neutral"),
            },
            {"label": "Volume", "value": f"{row['Volume']:,}", "sub": f"({lead}, latest)"},
        ]
    )

    with st.container(border=True):
        h1, h2 = st.columns([6, 2])
        with h1:
            st.subheader(f"{lead} Price History")
        with h2:
            mode = st.radio(
                "Chart mode",
                ["Candlestick", "Line"],
                horizontal=True,
                key="dash_mode",
                label_visibility="collapsed",
            )
        st.plotly_chart(price_volume_chart(filtered[filtered["symbol"] == lead], lead, mode), use_container_width=True)

    lcol, rcol = st.columns([1.25, 1.0])
    with lcol:
        with st.container(border=True):
            st.subheader("Normalized Performance (Base = 100)")
            st.plotly_chart(normalized_performance_chart(filtered, assets), use_container_width=True)
    with rcol:
        with st.container(border=True):
            st.subheader("Asset Summary")
            disp = summary[["Symbol", "Latest Close", "Daily Return", "Cumulative Return", "Volume", "Source"]].copy()
            disp["Daily Return"] = disp["Daily Return"].map(_fmt_pct)
            disp["Cumulative Return"] = disp["Cumulative Return"].map(_fmt_pct)
            disp["Volume"] = disp["Volume"].map(lambda v: f"{v:,}")
            st.dataframe(disp, use_container_width=True, hide_index=True)
            render_csv_export(summary, "marketflow_asset_summary.csv")


def render_analytics(payload: dict[str, Any]) -> None:
    df: pd.DataFrame = payload["df"]
    data_mode: str = payload["mode"]
    source_label: str = payload["source_label"]
    is_sample: bool = payload["is_sample"]

    st.markdown(f"# Financial & Risk Analytics {source_badge(source_label, is_sample)}", unsafe_allow_html=True)
    st.caption(f"Mode: {data_mode} | Return, risk, correlation, and benchmark analysis")

    assets, start_d, end_d = render_multi_asset_filters(df, DEFAULT_SYMBOLS, state_key="analytics_filters")
    if not assets:
        st.warning("Select at least one asset to display analytics.")
        return

    date_slice = df[(df["date"].dt.date >= start_d) & (df["date"].dt.date <= end_d)]
    filtered = date_slice[date_slice["symbol"].isin(assets)]
    if filtered.empty:
        st.warning("No observations found for the selected assets and date range.")
        return

    lead = assets[0]
    risk_df = compute_risk_metrics(filtered, risk_free_rate=0.043)
    matched = risk_df[risk_df["symbol"] == lead] if not risk_df.empty else pd.DataFrame()
    if matched.empty:
        st.warning("Insufficient data to calculate risk metrics.")
        return
    mrow = matched.iloc[0]

    sharpe_val = mrow["sharpe_ratio"]
    sharpe_tone = "positive" if pd.notna(sharpe_val) and sharpe_val > 0 else ("negative" if pd.notna(sharpe_val) and sharpe_val < 0 else "neutral")

    render_kpi_row(
        [
            {"label": f"Sharpe Ratio ({lead})", "value": _fmt_num(sharpe_val), "sub": "Annualized (rf = 4.3%)", "tone": sharpe_tone},
            {
                "label": f"Max Drawdown ({lead})",
                "value": "N/A" if pd.isna(mrow["max_drawdown"]) else f"{mrow['max_drawdown']*100:.2f}%",
                "sub": "Selected period",
                "tone": "negative" if pd.notna(mrow["max_drawdown"]) else "neutral",
            },
            {
                "label": f"Historical VaR 95% ({lead})",
                "value": "N/A" if pd.isna(mrow["historical_var"]) else f"{mrow['historical_var']*100:.2f}%",
                "sub": "1-day loss magnitude",
                "tone": "negative" if pd.notna(mrow["historical_var"]) else "neutral",
            },
        ]
    )

    r1, r2 = st.columns(2)
    with r1:
        with st.container(border=True):
            st.subheader(f"Moving Averages ({lead})")
            st.plotly_chart(moving_averages_chart(filtered, lead), use_container_width=True)
    with r2:
        with st.container(border=True):
            st.subheader(f"Annualized Rolling Volatility ({lead})")
            st.plotly_chart(rolling_volatility_chart(filtered, lead, annualized=True), use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            st.subheader("Correlation Heatmap (Daily Returns)")
            corr = compute_correlation(filtered)
            if corr.empty:
                st.info("Not enough assets or rows for correlation matrix.")
            else:
                st.plotly_chart(correlation_heatmap_chart(corr), use_container_width=True)
    with c2:
        with st.container(border=True):
            st.subheader(f"Benchmark Comparison ({lead} vs SPY)")
            bench_df = compute_benchmark_curve(date_slice, lead, benchmark="SPY")
            if bench_df.empty:
                st.info("SPY benchmark data is not available for this period.")
            else:
                st.plotly_chart(benchmark_comparison_chart(bench_df, lead, "SPY"), use_container_width=True)

    d1, d2 = st.columns(2)
    with d1:
        with st.container(border=True):
            st.subheader(f"Drawdown ({lead})")
            st.plotly_chart(drawdown_chart(filtered, lead), use_container_width=True)
    with d2:
        with st.container(border=True):
            st.subheader("Risk Summary")
            disp = risk_df.copy()
            disp["sharpe_ratio"] = disp["sharpe_ratio"].map(_fmt_num)
            disp["max_drawdown"] = disp["max_drawdown"].map(lambda v: "N/A" if pd.isna(v) else f"{v*100:.2f}%")
            disp["historical_var"] = disp["historical_var"].map(lambda v: "N/A" if pd.isna(v) else f"{v*100:.2f}%")
            disp = disp.rename(
                columns={
                    "symbol": "Asset",
                    "sharpe_ratio": "Sharpe Ratio",
                    "max_drawdown": "Max Drawdown",
                    "historical_var": "Historical VaR",
                }
            )
            st.dataframe(disp, use_container_width=True, hide_index=True)
            render_csv_export(risk_df, "marketflow_risk_summary.csv")


def render_anomalies(payload: dict[str, Any]) -> None:
    df: pd.DataFrame = payload["df"]
    data_mode: str = payload["mode"]
    source_label: str = payload["source_label"]
    is_sample: bool = payload["is_sample"]

    st.markdown(f"# Anomaly Detection {source_badge(source_label, is_sample)}", unsafe_allow_html=True)
    st.caption(f"Mode: {data_mode} | Rolling Z-Score outlier detection (stub until G8)")

    sym, start_d, end_d, anom_type, window, thresh = render_anomaly_filters(df)
    scored, events = detect_anomalies_stub(
        full_df=df,
        symbol=sym,
        start_date=start_d,
        end_date=end_d,
        anomaly_type=anom_type,
        window=window,
        threshold=thresh,
    )
    if scored.empty:
        st.warning("No observations found for anomaly detection.")
        return

    valid_count = int(scored["z_score"].notna().sum())
    anom_count = int(len(events))
    rate = (anom_count / valid_count * 100.0) if valid_count > 0 else float("nan")
    latest_event = events["date"].iloc[-1].strftime("%b %d, %Y") if anom_count > 0 else "None"

    render_kpi_row(
        [
            {"label": "Detected Anomalies", "value": str(anom_count), "sub": f"({sym}, {anom_type})", "tone": "negative" if anom_count else "neutral"},
            {"label": "Threshold", "value": f"|z| >= {thresh:.1f}", "sub": f"Window: {window} days"},
            {"label": "Latest Event", "value": latest_event, "sub": f"Valid obs: {valid_count}"},
            {"label": "Anomaly Rate", "value": "N/A" if pd.isna(rate) else f"{rate:.2f}%", "sub": f"({anom_count} / {valid_count})"},
        ]
    )

    with st.container(border=True):
        st.subheader(f"{sym} {anom_type} Anomalies")
        st.plotly_chart(anomaly_series_chart(scored, sym, anom_type, thresh), use_container_width=True)

    lcol, rcol = st.columns([1.15, 1.0])
    with lcol:
        with st.container(border=True):
            st.subheader(f"Anomaly Events ({sym})")
            if events.empty:
                st.info("No anomalies detected for the selected parameters.")
            else:
                tbl = pd.DataFrame(
                    {
                        "Date": events["date"].dt.strftime("%b %d, %Y"),
                        "Close": events["close"].map(lambda v: f"{v:.2f}"),
                        "Volume": events["volume"].map(lambda v: f"{int(v):,}"),
                        "Z-Score": events["z_score"].map(lambda v: f"{v:+.2f}"),
                        "Event": events["Event"],
                    }
                )
                st.dataframe(tbl, use_container_width=True, hide_index=True)
                render_csv_export(events[["date", "close", "volume", "z_score", "Event"]], f"anomalies_{sym.lower()}.csv")
    with rcol:
        with st.container(border=True):
            st.subheader(f"{anom_type} Z-Score")
            st.plotly_chart(zscore_chart(scored, thresh), use_container_width=True)


def render_data_etl(payload: dict[str, Any]) -> None:
    df: pd.DataFrame = payload["df"]
    data_mode: str = payload["mode"]
    source_label: str = payload["source_label"]
    is_sample: bool = payload["is_sample"]
    quality_report: dict[str, Any] | None = payload.get("quality_report")

    st.markdown(f"# Data & ETL {source_badge(source_label, is_sample)}", unsafe_allow_html=True)
    st.caption("Pipeline execution, PostgreSQL status, and latest data quality report")

    if st.button("Run ETL Pipeline", type="primary"):
        trigger_online_etl_refresh()
        st.rerun()

    db_status = get_postgres_status()
    last_date = df["date"].max().strftime("%b %d, %Y") if not df.empty else "N/A"

    render_kpi_row(
        [
            {
                "label": "PostgreSQL Status",
                "value": db_status,
                "sub": "Connection check",
                "tone": "positive" if db_status == "Connected" else ("negative" if db_status == "Unavailable" else "neutral"),
            },
            {"label": "Active Mode", "value": data_mode, "sub": source_label},
            {"label": "Latest Trading Date", "value": last_date, "sub": "Active dataset"},
            {"label": "Total Rows", "value": f"{len(df):,}", "sub": "Active dataset"},
        ]
    )

    if data_mode == "Online" and isinstance(quality_report, dict) and quality_report:
        with st.container(border=True):
            st.subheader("Data Quality Report (Latest Run)")
            render_kpi_row(
                [
                    {"label": "Total Records", "value": f"{int(quality_report.get('total_records', 0)):,}"},
                    {"label": "Valid Records", "value": f"{int(quality_report.get('valid_records', 0)):,}", "tone": "positive"},
                    {"label": "Rejected Records", "value": f"{int(quality_report.get('rejected_records', 0)):,}", "tone": "negative" if quality_report.get("rejected_records", 0) else "neutral"},
                    {"label": "Quality Score", "value": f"{float(quality_report.get('quality_score', 0.0)):.2f}%"},
                ]
            )
            render_kpi_row(
                [
                    {"label": "Missing Values", "value": f"{int(quality_report.get('missing_values', 0)):,}"},
                    {"label": "Invalid OHLCV", "value": f"{int(quality_report.get('invalid_ohlcv', 0)):,}"},
                    {"label": "Duplicate Records", "value": f"{int(quality_report.get('duplicate_records', 0)):,}"},
                ]
            )
    else:
        st.info(
            "Run history is unavailable in backend. In Offline or Sample Data mode, no synthetic quality report is shown."
        )
