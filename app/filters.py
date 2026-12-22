from __future__ import annotations

from datetime import date
import pandas as pd
import streamlit as st


def render_multi_asset_filters(
    df: pd.DataFrame,
    default_symbols: list[str],
    state_key: str = "mf_filters",
) -> tuple[list[str], date, date]:
    available_symbols = sorted(df["symbol"].unique().tolist())
    min_d = df["date"].min().date()
    max_d = df["date"].max().date()

    if state_key not in st.session_state:
        defaults = [s for s in default_symbols if s in available_symbols] or available_symbols[:4]
        st.session_state[state_key] = (defaults, min_d, max_d)

    cur_assets, cur_start, cur_end = st.session_state[state_key]
    cur_assets = [s for s in cur_assets if s in available_symbols] or available_symbols[:1]
    cur_start = max(min_d, min(cur_start, max_d))
    cur_end = max(cur_start, min(cur_end, max_d))

    c1, c2, c3 = st.columns([4.5, 3.2, 1.3])
    with c1:
        selected = st.multiselect("Asset(s)", options=available_symbols, default=cur_assets, key=f"{state_key}_assets")
    with c2:
        picked = st.date_input(
            "Date Range",
            value=(cur_start, cur_end),
            min_value=min_d,
            max_value=max_d,
            key=f"{state_key}_dates",
        )
    with c3:
        st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
        if st.button("Update", type="primary", use_container_width=True, key=f"{state_key}_btn"):
            if isinstance(picked, (list, tuple)) and len(picked) == 2:
                st.session_state[state_key] = (
                    selected or available_symbols[:1],
                    picked[0],
                    picked[1],
                )

    return st.session_state[state_key]


def render_anomaly_filters(
    df: pd.DataFrame,
    state_key: str = "mf_anomaly_cfg",
) -> tuple[str, date, date, str, float]:
    symbols = sorted(df["symbol"].unique().tolist())
    min_d = df["date"].min().date()
    max_d = df["date"].max().date()

    if state_key not in st.session_state:
        st.session_state[state_key] = (symbols[0], min_d, max_d, "Z-Score", 3.0)

    cur_sym, cur_start, cur_end, cur_method, cur_thresh = st.session_state[state_key]
    if cur_sym not in symbols:
        cur_sym = symbols[0]

    c1, c2, c3, c4, c5 = st.columns([2.0, 2.8, 2.0, 1.6, 1.6])
    with c1:
        sym = st.selectbox("Asset", options=symbols, index=symbols.index(cur_sym), key=f"{state_key}_sym")
    with c2:
        picked = st.date_input("Date Range", value=(cur_start, cur_end), min_value=min_d, max_value=max_d, key=f"{state_key}_dates")
    with c3:
        method = st.selectbox("Method", options=["Z-Score", "IQR"], index=0 if cur_method == "Z-Score" else 1, key=f"{state_key}_method")
    with c4:
        thresh = st.number_input("Threshold (|z| ≥)", min_value=1.0, max_value=6.0, step=0.5, value=float(cur_thresh), key=f"{state_key}_thresh")
    with c5:
        st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
        if st.button("Run Detection", type="primary", use_container_width=True, key=f"{state_key}_btn"):
            if isinstance(picked, (list, tuple)) and len(picked) == 2:
                st.session_state[state_key] = (sym, picked[0], picked[1], method, float(thresh))

    return st.session_state[state_key]
