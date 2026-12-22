from __future__ import annotations

import pandas as pd
import streamlit as st

from app.charts import (
    anomaly_price_chart,
    correlation_heatmap_chart,
    cumulative_return_chart,
    drawdown_chart,
    normalized_performance_chart,
    price_volume_chart,
    quality_trend_chart,
    zscore_chart,
)
from app.components import render_csv_export, render_kpi_row
from app.data_adapter import (
    DEFAULT_SYMBOLS,
    compute_asset_summary,
    compute_correlation_matrix,
    compute_risk_metrics,
    detect_anomalies,
    get_etl_telemetry,
)
from app.filters import render_anomaly_filters, render_multi_asset_filters
from app.styles import source_badge


def render_dashboard(df: pd.DataFrame, source_label: str, is_sample: bool) -> None:
    st.markdown(f"# Dashboard {source_badge(source_label, is_sample)}", unsafe_allow_html=True)
    st.caption("Asset overview, performance, and key market metrics")

    assets, start_d, end_d = render_multi_asset_filters(df, DEFAULT_SYMBOLS, state_key="dash_filters")
    filtered = df[(df["symbol"].isin(assets)) & (df["date"].dt.date >= start_d) & (df["date"].dt.date <= end_d)]
    if filtered.empty:
        st.warning("No data available for the selected filters.")
        return

    summary = compute_asset_summary(filtered, is_sample)
    lead = assets[0]
    row = summary[summary["Asset"] == lead].iloc[0]

    render_kpi_row(
        [
            {"label": f"Latest Close ({lead})", "value": f"{row['Latest Close']:,.2f}", "sub": row["Last Date"]},
            {"label": "Daily Return", "value": f"{row['Daily Return']*100:+.2f}%", "sub": f"({row['Delta Abs']:+.2f})", "tone": "positive" if row["Daily Return"] >= 0 else "negative"},
            {"label": "Cumulative Return", "value": f"{row['Cumulative Return']*100:+.2f}%", "sub": "(Selected period)", "tone": "positive" if row["Cumulative Return"] >= 0 else "negative"},
            {"label": "Volume", "value": f"{row['Volume']:,}", "sub": f"({lead}, latest)"},
        ]
    )

    st.markdown('<div class="panel-card">', unsafe_allow_html=True)
    h1, h2 = st.columns([6, 2])
    with h1:
        st.subheader(f"{lead} Price History")
    with h2:
        mode = st.radio("Chart mode", ["Candlestick", "Line"], horizontal=True, key="dash_mode", label_visibility="collapsed")
    st.plotly_chart(price_volume_chart(filtered[filtered["symbol"] == lead], lead, mode), use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)

    lcol, rcol = st.columns([1.25, 1.0])
    with lcol:
        st.markdown('<div class="panel-card">', unsafe_allow_html=True)
        st.subheader("Normalized Performance (Base = 100)")
        st.plotly_chart(normalized_performance_chart(filtered, assets), use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)
    with rcol:
        st.markdown('<div class="panel-card">', unsafe_allow_html=True)
        st.subheader("Asset Summary")
        disp = summary[["Asset", "Latest Close", "Daily Return", "Cumulative Return", "Volume", "Sample Data"]].copy()
        disp["Daily Return"] = disp["Daily Return"].map(lambda v: f"{v*100:+.2f}%")
        disp["Cumulative Return"] = disp["Cumulative Return"].map(lambda v: f"{v*100:+.2f}%")
        disp["Volume"] = disp["Volume"].map(lambda v: f"{v:,}")
        st.dataframe(disp, use_container_width=True, hide_index=True)
        render_csv_export(summary, "marketflow_asset_summary.csv")
        st.markdown("</div>", unsafe_allow_html=True)


def render_analytics(df: pd.DataFrame, source_label: str, is_sample: bool) -> None:
    st.markdown(f"# Financial & Risk Analytics {source_badge(source_label, is_sample)}", unsafe_allow_html=True)
    st.caption("Return, risk, correlation, and drawdown analysis")

    assets, start_d, end_d = render_multi_asset_filters(df, DEFAULT_SYMBOLS, state_key="analytics_filters")
    filtered = df[(df["symbol"].isin(assets)) & (df["date"].dt.date >= start_d) & (df["date"].dt.date <= end_d)]
    metrics = compute_risk_metrics(filtered)
    if metrics.empty:
        st.warning("Not enough data points available for risk metric calculation.")
        return

    lead = assets[0]
    mrow = metrics[metrics["Asset"] == lead].iloc[0]
    render_kpi_row(
        [
            {"label": "Annualized Volatility", "value": f"{mrow['Volatility']*100:.2f}%", "sub": f"({lead})"},
            {"label": "Sharpe Ratio", "value": f"{mrow['Sharpe Ratio']:.2f}", "sub": f"({lead}, rf = 4.3%)", "tone": "positive"},
            {"label": "Max Drawdown", "value": f"{mrow['Max Drawdown']*100:.2f}%", "sub": f"({lead})", "tone": "negative"},
            {"label": "Historical VaR (95%)", "value": f"{mrow['VaR (95%)']*100:.2f}%", "sub": f"(1-day, {lead})", "tone": "negative"},
        ]
    )

    c1, c2 = st.columns(2)
    with c1:
        st.markdown('<div class="panel-card">', unsafe_allow_html=True)
        st.subheader("Correlation Heatmap (Daily Returns)")
        st.plotly_chart(correlation_heatmap_chart(compute_correlation_matrix(filtered)), use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)
    with c2:
        st.markdown('<div class="panel-card">', unsafe_allow_html=True)
        st.subheader("Cumulative Return Comparison")
        st.plotly_chart(cumulative_return_chart(filtered, assets), use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

    d1, d2 = st.columns(2)
    with d1:
        st.markdown('<div class="panel-card">', unsafe_allow_html=True)
        st.subheader(f"Drawdown ({lead})")
        st.plotly_chart(drawdown_chart(filtered, lead), use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)
    with d2:
        st.markdown('<div class="panel-card">', unsafe_allow_html=True)
        st.subheader("Risk Metrics (Annualized)")
        disp = metrics.copy()
        disp["Volatility"] = disp["Volatility"].map(lambda v: f"{v*100:.2f}%")
        disp["Sharpe Ratio"] = disp["Sharpe Ratio"].map(lambda v: f"{v:.2f}")
        disp["Max Drawdown"] = disp["Max Drawdown"].map(lambda v: f"{v*100:.2f}%")
        disp["VaR (95%)"] = disp["VaR (95%)"].map(lambda v: f"{v*100:.2f}%")
        st.dataframe(disp, use_container_width=True, hide_index=True)
        render_csv_export(metrics, "marketflow_risk_metrics.csv")
        st.markdown("</div>", unsafe_allow_html=True)


def render_anomalies(df: pd.DataFrame, source_label: str, is_sample: bool) -> None:
    st.markdown(f"# Anomaly Detection {source_badge(source_label, is_sample)}", unsafe_allow_html=True)
    st.caption("Identify unusual price movements and outliers in market data")

    sym, start_d, end_d, method, thresh = render_anomaly_filters(df)
    filtered = df[(df["symbol"] == sym) & (df["date"].dt.date >= start_d) & (df["date"].dt.date <= end_d)]
    scored, events = detect_anomalies(filtered, sym, method=method, threshold=thresh)
    if scored.empty:
        st.warning("No data available for anomaly analysis.")
        return

    total_days = max(len(scored) - 1, 1)
    count = int(len(events))
    rate = (count / total_days) * 100.0
    latest_text = events["date"].iloc[-1].strftime("%b %d, %Y") if count else "None"
    latest_sub = f"z = {events['score'].iloc[-1]:.2f} ({events['Event'].iloc[-1].lower()})" if count else "No outliers"

    render_kpi_row(
        [
            {"label": "Anomaly Count", "value": str(count), "sub": f"({sym}, selected period)", "tone": "negative" if count else "neutral"},
            {"label": "Threshold", "value": f"|z| ≥ {thresh:.1f}", "sub": method},
            {"label": "Latest Event", "value": latest_text, "sub": latest_sub},
            {"label": "Anomaly Rate", "value": f"{rate:.2f}%", "sub": f"({count} / {total_days} trading days)"},
        ]
    )

    st.markdown('<div class="panel-card">', unsafe_allow_html=True)
    st.subheader(f"{sym} Price & Returns with Anomalies")
    st.plotly_chart(anomaly_price_chart(scored, sym, thresh), use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)

    lcol, rcol = st.columns([1.15, 1.0])
    with lcol:
        st.markdown('<div class="panel-card">', unsafe_allow_html=True)
        st.subheader(f"Anomaly Events ({sym})")
        if events.empty:
            st.info("No anomalies detected for the selected asset and period.")
        else:
            tbl = pd.DataFrame(
                {
                    "Date": events["date"].dt.strftime("%b %d, %Y"),
                    "Close (USD)": events["close"].map(lambda v: f"{v:.2f}"),
                    "Daily Return": events["daily_return"].map(lambda v: f"{v*100:+.2f}%"),
                    "Z-Score": events["score"].map(lambda v: f"{v:+.2f}"),
                    "Event": events["Event"],
                }
            )
            st.dataframe(tbl, use_container_width=True, hide_index=True)
            render_csv_export(events[["date", "close", "daily_return", "score", "Event"]], f"anomalies_{sym.lower()}.csv")
        st.markdown("</div>", unsafe_allow_html=True)
    with rcol:
        st.markdown('<div class="panel-card">', unsafe_allow_html=True)
        st.subheader("Z-Score of Daily Returns")
        st.plotly_chart(zscore_chart(scored, thresh), use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)


def render_data_etl(df: pd.DataFrame, source_label: str, is_sample: bool) -> None:
    st.markdown(f"# Data & ETL {source_badge(source_label, is_sample)}", unsafe_allow_html=True)
    st.caption("Data ingestion, processing pipeline, and data quality monitoring")

    info = get_etl_telemetry(df, is_sample)
    render_kpi_row(
        [
            {"label": "PostgreSQL Connection", "value": info["db_status"], "sub": info["db_uri"], "tone": "positive" if not is_sample else "neutral"},
            {"label": "Data Source", "value": "Yahoo Finance", "sub": "Daily OHLCV (Equities, ETFs)"},
            {"label": "Last Ingestion Time", "value": "Dec 31, 2024", "sub": "21:17:03 (UTC)"},
            {"label": "Total Rows", "value": f"{info['total_rows']:,}", "sub": "(all assets)"},
        ]
    )

    st.subheader("Data Quality (Latest Ingestion)")
    render_kpi_row(
        [
            {"label": "Missing Values", "value": str(info["missing"]), "sub": "(0.00%)"},
            {"label": "Duplicate Rows", "value": str(info["duplicates"]), "sub": "(0.00%)"},
            {"label": "Invalid Rows", "value": str(info["invalid"]), "sub": "(0.00%)"},
        ]
    )

    lcol, rcol = st.columns([1.15, 1.0])
    with lcol:
        st.markdown('<div class="panel-card">', unsafe_allow_html=True)
        st.subheader("Pipeline History")
        hist = info["history"].copy()
        hist["Rows Processed"] = hist["Rows Processed"].map(lambda v: f"{v:,}")
        st.dataframe(hist, use_container_width=True, hide_index=True)
        render_csv_export(info["history"], "etl_pipeline_history.csv")
        st.markdown("</div>", unsafe_allow_html=True)
    with rcol:
        st.markdown('<div class="panel-card">', unsafe_allow_html=True)
        st.subheader("Data Quality Trend (Last 10 Ingestions)")
        st.plotly_chart(quality_trend_chart(info["quality_trend"]), use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)
