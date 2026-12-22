from __future__ import annotations
import streamlit as st
from pathlib import Path
import sys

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

# ---------------------------------------------------------------------------
# 1. APP SETTINGS & THEME
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="MarketFlow — FinTech Analytics",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

apply_theme()

# ---------------------------------------------------------------------------
# 2. SIDEBAR NAVIGATION 
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown('<div class="brand-title">MarketFlow</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="brand-sub">Student FinTech Analytics</div>',
        unsafe_allow_html=True,
    )
    nav_section = st.radio(
        "Navigation",
        ["Dashboard", "Analytics", "Anomalies", "Data & ETL"],
        index=0,
        key="sidebar_nav_radio",
        label_visibility="collapsed",
    )

# ---------------------------------------------------------------------------
# 3. DATA LOADING & PAGE ROUTING
# ---------------------------------------------------------------------------
try:
    data_all, source_label, is_sample_data = load_market_data()
except Exception as exc:
    st.error(f"Error loading market data: {exc}")
    st.stop()

if nav_section == "Dashboard":
    render_dashboard(data_all, source_label, is_sample_data)
elif nav_section == "Analytics":
    render_analytics(data_all, source_label, is_sample_data)
elif nav_section == "Anomalies":
    render_anomalies(data_all, source_label, is_sample_data)
elif nav_section == "Data & ETL":
    render_data_etl(data_all, source_label, is_sample_data)
