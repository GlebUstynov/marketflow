from __future__ import annotations

from datetime import date

import pandas as pd
import streamlit as st


def render_multi_asset_filters(
    df: pd.DataFrame,
    default_symbols: list[str],
    state_key: str = "mf_filters",
) -> tuple[list[str], date, date]:
    available = sorted(df["symbol"].dropna().unique().tolist())
    min_d = df["date"].min().date()
    max_d = df["date"].max().date()

    if not available:
        return [], min_d, max_d

    bounds_key = f"{state_key}_bounds"
    dates_key = f"{state_key}_dates"
    assets_key = f"{state_key}_assets"

    if state_key not in st.session_state or st.session_state.get(bounds_key) != (min_d, max_d):
        defaults = [s for s in default_symbols if s in available] or available[:3]
        st.session_state[state_key] = (defaults, min_d, max_d)
        st.session_state[bounds_key] = (min_d, max_d)
        st.session_state[dates_key] = (min_d, max_d)
        st.session_state[assets_key] = defaults

    cur_assets, cur_start, cur_end = st.session_state[state_key]
    cur_assets = [s for s in cur_assets if s in available]
    cur_start = max(min_d, min(cur_start, max_d))
    cur_end = max(cur_start, min(cur_end, max_d))

    c1, c2, c3 = st.columns([4.5, 3.2, 1.3])
    with c1:
        selected = st.multiselect(
            "Asset(s)",
            options=available,
            default=cur_assets,
            key=assets_key,
        )
    with c2:
        picked = st.date_input(
            "Date Range",
            value=(cur_start, cur_end),
            min_value=min_d,
            max_value=max_d,
            key=dates_key,
        )
    with c3:
        st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
        if st.button("Update", type="primary", use_container_width=True, key=f"{state_key}_btn"):
            if isinstance(picked, (list, tuple)) and len(picked) == 2:
                s_d, e_d = min(picked[0], picked[1]), max(picked[0], picked[1])
                s_d = max(min_d, min(s_d, max_d))
                e_d = max(s_d, min(e_d, max_d))
                st.session_state[state_key] = (selected, s_d, e_d)
            elif isinstance(picked, date):
                bounded = max(min_d, min(picked, max_d))
                st.session_state[state_key] = (selected, bounded, bounded)

    saved_assets, saved_start, saved_end = st.session_state[state_key]
    saved_assets = [s for s in saved_assets if s in available]
    saved_start = max(min_d, min(saved_start, max_d))
    saved_end = max(saved_start, min(saved_end, max_d))
    return saved_assets, saved_start, saved_end


def render_anomaly_filters(
    df: pd.DataFrame,
    state_key: str = "mf_anomaly_cfg",
) -> tuple[str, date, date, str, int, float]:
    symbols = sorted(df["symbol"].dropna().unique().tolist())
    min_d = df["date"].min().date()
    max_d = df["date"].max().date()

    bounds_key = f"{state_key}_bounds"
    dates_key = f"{state_key}_dates"
    if state_key not in st.session_state or st.session_state.get(bounds_key) != (min_d, max_d):
        st.session_state[state_key] = (symbols[0], min_d, max_d, "Return", 20, 3.0)
        st.session_state[bounds_key] = (min_d, max_d)
        st.session_state[dates_key] = (min_d, max_d)

    cur_sym, cur_start, cur_end, cur_type, cur_win, cur_thresh = st.session_state[state_key]
    if cur_sym not in symbols:
        cur_sym = symbols[0]
    cur_start = max(min_d, min(cur_start, max_d))
    cur_end = max(cur_start, min(cur_end, max_d))

    c1, c2, c3, c4, c5, c6 = st.columns([1.4, 2.3, 1.5, 1.3, 1.4, 1.6])
    with c1:
        sym = st.selectbox("Asset", options=symbols, index=symbols.index(cur_sym), key=f"{state_key}_sym")
    with c2:
        picked = st.date_input(
            "Date Range",
            value=(cur_start, cur_end),
            min_value=min_d,
            max_value=max_d,
            key=dates_key,
        )
    with c3:
        anom_type = st.selectbox(
            "Anomaly Type",
            options=["Return", "Volume"],
            index=0 if cur_type == "Return" else 1,
            key=f"{state_key}_type",
        )
    with c4:
        window = st.selectbox(
            "Window",
            options=[10, 20, 50],
            index=[10, 20, 50].index(cur_win) if cur_win in (10, 20, 50) else 1,
            key=f"{state_key}_window",
        )
    with c5:
        thresh = st.number_input(
            "Z-Score",
            min_value=1.0,
            max_value=6.0,
            step=0.5,
            value=float(cur_thresh),
            key=f"{state_key}_thresh",
        )
    with c6:
        st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
        if st.button("Run Detection", type="primary", use_container_width=True, key=f"{state_key}_btn"):
            if isinstance(picked, (list, tuple)) and len(picked) == 2:
                s_d, e_d = min(picked[0], picked[1]), max(picked[0], picked[1])
                s_d = max(min_d, min(s_d, max_d))
                e_d = max(s_d, min(e_d, max_d))
                st.session_state[state_key] = (sym, s_d, e_d, anom_type, int(window), float(thresh))

    return st.session_state[state_key]
