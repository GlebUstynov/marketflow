from __future__ import annotations

from pathlib import Path
import sys

import streamlit as st

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.data_adapter import load_market_data
from app.pages_views import (
    render_analytics,
    render_anomalies,
    render_dashboard,
    render_data_etl,
)
from app.styles import apply_theme

st.set_page_config(
    page_title="MarketFlow — FinTech Analytics",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

apply_theme()

with st.sidebar:
    st.markdown('<div class="brand-title">MarketFlow</div>', unsafe_allow_html=True)
    st.markdown('<div class="brand-sub">Student FinTech Analytics</div>', unsafe_allow_html=True)
    nav_section = st.radio(
        "Navigation",
        ["Dashboard", "Analytics", "Anomalies", "Data & ETL"],
        index=0,
        key="sidebar_nav_radio",
        label_visibility="collapsed",
    )

try:
    payload = load_market_data()
except Exception as exc:
    st.error(f"Failed to load market data: {exc}")
    st.stop()

data_all = payload.get("df")
if data_all is None or data_all.empty:
    st.warning("Market dataset is empty. Check backend pipeline, PostgreSQL, or CSV storage.")
    st.stop()

if "symbol" not in data_all.columns or data_all["symbol"].dropna().empty:
    st.warning("No available assets found in the loaded dataset.")
    st.stop()

if payload.get("error"):
    st.warning(f"ETL fallback triggered: {payload['error']}")

if payload.get("is_sample"):
    st.info("Running in Sample Data mode because live ETL, PostgreSQL, and processed CSV are unavailable.")
elif payload.get("mode") == "Offline":
    st.caption(f"Offline Mode active — loaded from {payload.get('source_label')}.")

if nav_section == "Dashboard":
    render_dashboard(payload)
elif nav_section == "Analytics":
    render_analytics(payload)
elif nav_section == "Anomalies":
    render_anomalies(payload)
elif nav_section == "Data & ETL":
    render_data_etl(payload)
