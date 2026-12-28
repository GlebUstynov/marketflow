from __future__ import annotations

from pathlib import Path
import sys

import streamlit as st

ROOT_DIR = str(Path(__file__).resolve().parent.parent)

if ROOT_DIR in sys.path:
    sys.path.remove(ROOT_DIR)

sys.path.insert(0, ROOT_DIR)

from app.data_adapter import DEFAULT_SYMBOLS, load_pipeline_session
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
    nav_section = st.radio(
        "Navigation",
        ["Dashboard", "Analytics", "Anomalies", "Data & ETL"],
        index=0,
        key="sidebar_nav_radio",
        label_visibility="collapsed",
    )

force_etl = bool(st.session_state.pop("mf_force_etl", False))
bundle = load_pipeline_session(symbols=DEFAULT_SYMBOLS, period="5y", interval="1d", force_etl=force_etl)

df = bundle.get("df")
if df is None or df.empty:
    st.warning("Market dataset is empty. Trigger ETL in Data & ETL or verify storage.")
    st.stop()

if "symbol" not in df.columns or df["symbol"].dropna().empty:
    st.warning("No symbols available in the loaded dataset.")
    st.stop()

if bundle.get("error"):
    st.warning(f"Backend pipeline warning: {bundle['error']}")

if bundle.get("is_sample"):
    st.info("Demonstration mode: Sample Data is active and is not persisted to storage.")
elif str(bundle.get("metadata", {}).get("mode", "")).lower() == "offline":
    st.caption(f"Offline Mode — {bundle.get('source_label')}")

if nav_section == "Dashboard":
    render_dashboard(bundle)
elif nav_section == "Analytics":
    render_analytics(bundle)
elif nav_section == "Anomalies":
    render_anomalies(bundle)
elif nav_section == "Data & ETL":
    render_data_etl(bundle)
