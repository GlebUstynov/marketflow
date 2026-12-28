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
from app.components import render_csv_export
from app.data_adapter import (
    DEFAULT_BENCHMARK,
    DEFAULT_RISK_FREE_RATE,
    DEFAULT_SYMBOLS,
    format_mode_label,
    format_source_label,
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


def _fmt_var(val: float) -> str:
    return "N/A" if pd.isna(val) else f"{float(val) * 100:.2f}%"


def _render_page_header(title: str, subtitle: str, badge_html: str) -> None:
    st.markdown(
        f'<div class="page-header-row"><h1 class="page-title">{title}</h1>{badge_html}</div>'
        f'<div class="page-subtitle">{subtitle}</div>',
        unsafe_allow_html=True,
    )


def _render_kpi_card(
    label: str,
    value: str,
    sub: str = "",
    tone: str = "neutral",
    icon: str = "",
) -> None:
    tone_cls = {
        "ok": "kpi-card-ok",
        "warn": "kpi-card-warn",
        "err": "kpi-card-err",
    }.get(tone, "")
    val_cls = {
        "ok": "kpi-green",
        "warn": "kpi-amber",
        "err": "kpi-red",
    }.get(tone, "")
    icon_html = f'<span class="kpi-icon {val_cls}">{icon}</span>' if icon else ""
    sub_html = f'<div class="kpi-sub">{sub}</div>' if sub else ""
    st.markdown(
        f"""
        <div class="kpi-card {tone_cls}">
            <div class="kpi-top">{icon_html}<span class="kpi-label">{label}</span></div>
            <div class="kpi-value {val_cls}">{value}</div>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_dashboard(bundle: dict[str, Any]) -> None:
    df: pd.DataFrame = bundle["df"]
    source_label: str = bundle["source_label"]
    is_sample: bool = bundle["is_sample"]
    has_error = bool(bundle.get("error"))

    _render_page_header(
        "Dashboard",
        "Asset overview, performance, and key market metrics",
        source_badge(source_label, is_sample, is_error=has_error),
    )

    with st.container(border=True):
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

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        _render_kpi_card(
            f"Latest Close ({lead})",
            f"${last_close:,.2f}",
            lead_df["date"].iloc[-1].strftime("%b %d, %Y"),
            icon="PX",
        )
    with k2:
        tone = "ok" if pd.notna(daily_ret) and daily_ret > 0 else ("err" if pd.notna(daily_ret) and daily_ret < 0 else "neutral")
        _render_kpi_card("Daily Return", _fmt_pct(daily_ret), "Latest session", tone=tone, icon="DR")
    with k3:
        tone = "ok" if pd.notna(cum_ret) and cum_ret > 0 else ("err" if pd.notna(cum_ret) and cum_ret < 0 else "neutral")
        _render_kpi_card("Cumulative Return", _fmt_pct(cum_ret), "Selected period", tone=tone, icon="CR")
    with k4:
        _render_kpi_card("Volume", f"{vol:,}", f"({lead}, latest)", icon="VOL")

    with st.container(border=True):
        h1, h2 = st.columns([6.5, 1.5])
        with h1:
            st.subheader(f"{lead} Price History")
        with h2:
            st.markdown('<div class="chart-toggle">', unsafe_allow_html=True)
            mode = st.radio(
                "Chart mode",
                ["Candlestick", "Line"],
                horizontal=True,
                key="dash_mode",
                label_visibility="collapsed",
            )
            st.markdown("</div>", unsafe_allow_html=True)
        st.plotly_chart(price_volume_chart(lead_df, lead, mode), use_container_width=True)

    lcol, rcol = st.columns([1.2, 1.05])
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
                        "Asset": sym,
                        "Latest Close": round(lc, 2),
                        "Daily Return": float(grp["daily_return"].iloc[-1]) if "daily_return" in grp.columns else float("nan"),
                        "Cumulative Return": (lc / fc - 1.0) if fc else float("nan"),
                        "Volume": int(grp["volume"].iloc[-1]),
                    }
                )
            summary = pd.DataFrame(rows)
            if not summary.empty:
                disp = summary.copy()
                disp["Latest Close"] = disp["Latest Close"].map(lambda v: f"{v:,.2f}")
                disp["Daily Return"] = disp["Daily Return"].map(_fmt_pct)
                disp["Cumulative Return"] = disp["Cumulative Return"].map(_fmt_pct)
                disp["Volume"] = disp["Volume"].map(lambda v: f"{v:,}")
                st.dataframe(disp, use_container_width=True, hide_index=True)
                render_csv_export(summary, "marketflow_asset_summary.csv")


def render_analytics(bundle: dict[str, Any]) -> None:
    df: pd.DataFrame = bundle["df"]
    source_label: str = bundle["source_label"]
    is_sample: bool = bundle["is_sample"]
    has_error = bool(bundle.get("error"))

    _render_page_header(
        "Financial & Risk Analytics",
        "Return, risk, correlation, and drawdown analysis",
        source_badge(source_label, is_sample, is_error=has_error),
    )

    with st.container(border=True):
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
    lead_grp = filtered[filtered["symbol"] == lead].sort_values("date")
    ann_vol = (
        float(lead_grp["annualized_volatility"].dropna().iloc[-1])
        if "annualized_volatility" in lead_grp.columns and lead_grp["annualized_volatility"].notna().any()
        else float("nan")
    )

    mrow = risk_df[risk_df["symbol"] == lead].iloc[0] if not risk_df.empty and (risk_df["symbol"] == lead).any() else None
    sharpe = float(mrow["sharpe_ratio"]) if mrow is not None and "sharpe_ratio" in mrow else float("nan")
    max_dd = float(mrow["max_drawdown"]) if mrow is not None and "max_drawdown" in mrow else float("nan")
    var_val = float(mrow["historical_var"]) if mrow is not None and "historical_var" in mrow else float("nan")

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        _render_kpi_card(
            f"Annualized Volatility ({lead})",
            "N/A" if pd.isna(ann_vol) else f"{ann_vol * 100:.2f}%",
            "Rolling 252d",
            icon="VOL",
        )
    with k2:
        tone = "ok" if pd.notna(sharpe) and sharpe > 0 else ("err" if pd.notna(sharpe) and sharpe < 0 else "neutral")
        _render_kpi_card(
            f"Sharpe Ratio ({lead})",
            _fmt_num(sharpe),
            f"Rf = {DEFAULT_RISK_FREE_RATE:.1%}",
            tone=tone,
            icon="SR",
        )
    with k3:
        _render_kpi_card(
            f"Max Drawdown ({lead})",
            "N/A" if pd.isna(max_dd) else f"{max_dd * 100:.2f}%",
            "Peak-to-trough",
            tone="err" if pd.notna(max_dd) else "neutral",
            icon="DD",
        )
    with k4:
        _render_kpi_card(
            f"Historical VaR ({lead})",
            _fmt_var(var_val),
            "95% confidence",
            tone="err" if pd.notna(var_val) else "neutral",
            icon="VAR",
        )

    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            st.subheader("Correlation Matrix (Daily Returns)")
            if not corr_df.empty:
                st.plotly_chart(correlation_heatmap_chart(corr_df), use_container_width=True)
            else:
                st.info("Correlation matrix is unavailable.")
    with c2:
        with st.container(border=True):
            st.subheader(f"Cumulative Return Comparison ({lead} vs {DEFAULT_BENCHMARK})")
            st.plotly_chart(benchmark_comparison_chart(calc_df, lead, DEFAULT_BENCHMARK), use_container_width=True)

    c3, c4 = st.columns(2)
    with c3:
        with st.container(border=True):
            st.subheader(f"Drawdown ({lead})")
            st.plotly_chart(drawdown_chart(filtered, lead), use_container_width=True)
    with c4:
        with st.container(border=True):
            st.subheader("Risk Metrics Summary")
            if not risk_df.empty:
                disp = risk_df.copy()
                if "max_drawdown" in disp.columns:
                    disp["max_drawdown"] = disp["max_drawdown"].map(
                        lambda v: "N/A" if pd.isna(v) else f"{float(v) * 100:.2f}%"
                    )
                if "historical_var" in disp.columns:
                    disp["historical_var"] = disp["historical_var"].map(
                        lambda v: _fmt_var(float(v)) if pd.notna(v) else "N/A"
                    )
                if "sharpe_ratio" in disp.columns:
                    disp["sharpe_ratio"] = disp["sharpe_ratio"].map(_fmt_num)
                st.dataframe(disp, use_container_width=True, hide_index=True)
                render_csv_export(risk_df, "marketflow_risk_summary.csv")

    with st.container(border=True):
        st.subheader(f"Moving Averages & Volatility ({lead})")
        m1, m2 = st.columns(2)
        with m1:
            st.plotly_chart(moving_averages_chart(filtered, lead), use_container_width=True)
        with m2:
            st.plotly_chart(rolling_volatility_chart(filtered, lead, annualized=True), use_container_width=True)


def render_anomalies(bundle: dict[str, Any]) -> None:
    df: pd.DataFrame = bundle["df"]
    source_label: str = bundle["source_label"]
    is_sample: bool = bundle["is_sample"]
    has_error = bool(bundle.get("error"))

    _render_page_header(
        "Anomaly Detection",
        "Identify unusual price movements and outliers in market data",
        source_badge(source_label, is_sample, is_error=has_error),
    )

    with st.container(border=True):
        sym, start_d, end_d, anom_type, window, thresh = render_anomaly_filters(df)

    scored, events, summary_df = run_anomalies_from_backend(df, sym, start_d, end_d, anom_type, window, thresh)
    if scored.empty:
        st.warning("No observations for anomaly detection.")
        return

    valid_n = int(scored["active_zscore"].notna().sum())
    anom_n = int(len(events))
    rate = (anom_n / valid_n * 100.0) if valid_n else float("nan")
    latest_event_str = events["date"].iloc[-1].strftime("%b %d, %Y") if not events.empty else "None"

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        _render_kpi_card("Anomaly Count", str(anom_n), f"{sym}, selected period", tone="err" if anom_n else "neutral", icon="CNT")
    with k2:
        _render_kpi_card("Threshold", f"|z| >= {thresh:.1f}", f"Window: {window}", icon="THR")
    with k3:
        _render_kpi_card("Latest Event", latest_event_str, f"{anom_type} outlier" if not events.empty else "No outliers", icon="LST")
    with k4:
        _render_kpi_card("Anomaly Rate", "N/A" if pd.isna(rate) else f"{rate:.2f}%", f"{anom_n} / {valid_n} obs", tone="ok" if not anom_n else "warn", icon="PCT")

    with st.container(border=True):
        st.subheader(f"{sym} {anom_type} Anomalies")
        st.plotly_chart(anomaly_series_chart(scored, sym, anom_type, thresh), use_container_width=True)

    lcol, rcol = st.columns([1.15, 1.0])
    with lcol:
        with st.container(border=True):
            st.subheader(f"Anomaly Events ({sym})")
            if events.empty:
                st.info("No anomalies detected.")
            else:
                cols = [c for c in ("date", "close", "volume", "active_zscore", "Event") if c in events.columns]
                disp_ev = events[cols].copy()
                if "date" in disp_ev.columns:
                    disp_ev["date"] = pd.to_datetime(disp_ev["date"]).dt.strftime("%Y-%m-%d")
                if "close" in disp_ev.columns:
                    disp_ev["close"] = disp_ev["close"].map(lambda v: f"{float(v):,.2f}")
                if "volume" in disp_ev.columns:
                    disp_ev["volume"] = disp_ev["volume"].map(lambda v: f"{int(v):,}")
                if "active_zscore" in disp_ev.columns:
                    disp_ev["active_zscore"] = disp_ev["active_zscore"].map(lambda v: f"{float(v):+.2f}")
                st.dataframe(disp_ev, use_container_width=True, hide_index=True)
                render_csv_export(events[cols], f"anomalies_{sym.lower()}.csv")
    with rcol:
        with st.container(border=True):
            st.subheader("Z-Score Series")
            st.plotly_chart(zscore_chart(scored, thresh), use_container_width=True)


def render_data_etl(bundle: dict[str, Any]) -> None:
    meta: dict[str, Any] = bundle.get("metadata", {})
    source_label: str = bundle["source_label"]
    is_sample: bool = bundle["is_sample"]
    has_error = bool(bundle.get("error"))

    _render_page_header(
        "Data & ETL",
        "Data ingestion, processing pipeline, and data quality monitoring",
        source_badge(source_label, is_sample, is_error=has_error),
    )

    if st.button("Run ETL Pipeline", type="primary"):
        st.session_state["mf_force_etl"] = True
        st.rerun()

    mode_disp = format_mode_label(meta.get("mode"))
    source_disp = format_source_label(meta.get("source"))
    db_status, db_tone = get_postgres_status()

    requested = [str(s).strip().upper() for s in (meta.get("requested_symbols") or [])]
    available = [str(s).strip().upper() for s in (meta.get("received_symbols") or [])]
    missing = [str(s).strip().upper() for s in (meta.get("missing_symbols") or [])]

    req_set = set(requested)
    avail_set = set(available)
    coverage_pct = (len(req_set & avail_set) / len(req_set) * 100.0) if req_set else 0.0
    coverage_tone = "err" if has_error else ("ok" if not missing and req_set else "warn")

    exec_time = meta.get("execution_time")
    exec_str = "N/A" if exec_time is None or pd.isna(exec_time) else f"{float(exec_time):.3f}s"

    r1 = st.columns(4)
    with r1[0]:
        _render_kpi_card("Mode", mode_disp, tone="err" if has_error else ("warn" if is_sample else "ok"), icon="MOD")
    with r1[1]:
        _render_kpi_card("Data Source", source_disp, tone="warn" if is_sample else "ok", icon="SRC")
    with r1[2]:
        _render_kpi_card("PostgreSQL Status", db_status, tone=db_tone, icon="DB")
    with r1[3]:
        _render_kpi_card("Total Rows", f"{int(meta.get('records', 0)):,}", "Loaded dataset", icon="ROW")

    r2 = st.columns(4)
    with r2[0]:
        _render_kpi_card(
            "Asset Coverage",
            f"{coverage_pct:.1f}%",
            f"{len(req_set & avail_set)} / {len(req_set)} assets",
            tone=coverage_tone,
            icon="COV",
        )
    with r2[1]:
        _render_kpi_card("Execution Time", exec_str, "Pipeline run", icon="RUN")
    with r2[2]:
        _render_kpi_card("Requested Period", str(meta.get("period", "N/A")), "Lookback window", icon="PRD")
    with r2[3]:
        _render_kpi_card("Data Interval", str(meta.get("interval", "N/A")), "Bar granularity", icon="INT")

    all_assets = sorted(req_set | avail_set | set(missing))
    coverage_rows = []
    for sym in all_assets:
        is_req = sym in req_set
        is_avail = sym in avail_set
        if has_error and not is_avail:
            status = "Error"
        elif is_avail:
            status = "Loaded"
        else:
            status = "Missing"
        coverage_rows.append(
            {
                "Asset": sym,
                "Requested": "Yes" if is_req else "No",
                "Available": "Yes" if is_avail else "No",
                "Status": status,
            }
        )

    def _style_status(val: str) -> str:
        if val == "Loaded":
            return "color: #3be37d; font-weight: 700;"
        if val == "Missing":
            return "color: #fbbf24; font-weight: 700;"
        if val == "Error":
            return "color: #ff5c5c; font-weight: 700;"
        return ""

    with st.container(border=True):
        st.subheader("Asset Coverage")
        if coverage_rows:
            cov_df = pd.DataFrame(coverage_rows)
            st.dataframe(cov_df.style.map(_style_status, subset=["Status"]), use_container_width=True, hide_index=True)
        else:
            st.info("No asset metadata available.")

    qr = meta.get("quality_report")
    if str(meta.get("mode", "")).lower() == "online" and isinstance(qr, dict) and qr:
        total_rec = int(qr.get("total_records", 0))
        valid_rec = int(qr.get("valid_records", 0))
        rejected_rec = int(qr.get("rejected_records", 0))
        quality_score = float(qr.get("quality_score", 0.0))
        missing_vals = int(qr.get("missing_values", 0))
        invalid_ohlcv = int(qr.get("invalid_ohlcv", 0))
        dup_recs = int(qr.get("duplicate_records", 0))

        with st.container(border=True):
            st.subheader("Data Quality (Latest Ingestion)")
            q1 = st.columns(4)
            with q1[0]:
                _render_kpi_card("Total Records", f"{total_rec:,}", icon="TOT")
            with q1[1]:
                _render_kpi_card("Valid Records", f"{valid_rec:,}", tone="ok", icon="VAL")
            with q1[2]:
                _render_kpi_card("Rejected Records", f"{rejected_rec:,}", tone="err" if rejected_rec > 0 else "ok", icon="REJ")
            with q1[3]:
                _render_kpi_card("Quality Score", f"{quality_score:.2f}%", tone="ok" if quality_score >= 99.0 else "warn", icon="QRY")

            q2 = st.columns(3)
            with q2[0]:
                _render_kpi_card("Missing Values", f"{missing_vals:,}", tone="warn" if missing_vals > 0 else "ok", icon="MIS")
            with q2[1]:
                _render_kpi_card("Invalid OHLCV", f"{invalid_ohlcv:,}", tone="err" if invalid_ohlcv > 0 else "ok", icon="INV")
            with q2[2]:
                _render_kpi_card("Duplicate Records", f"{dup_recs:,}", tone="warn" if dup_recs > 0 else "ok", icon="DUP")
    else:
        st.info("Quality report is N/A outside Online ETL mode; no synthetic run history is displayed.")

    with st.expander("Debug Metadata", expanded=False):
        st.json(meta)
