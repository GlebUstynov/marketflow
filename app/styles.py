from __future__ import annotations

import streamlit as st


def apply_theme() -> None:
    st.markdown(
        """
        <style>
            .stApp {
                background-color: #0b1217;
                color: #e6edf3;
            }
            section[data-testid="stSidebar"] {
                background-color: #0e161c;
                border-right: 1px solid #1e2d36;
            }
            .brand-title {
                font-size: 1.65rem;
                font-weight: 700;
                color: #3be37d;
                line-height: 1.15;
            }
            .brand-sub {
                font-size: 0.85rem;
                color: #9fb0bd;
                margin-bottom: 1rem;
            }
            .kpi-card {
                background: #111a20;
                border: 1px solid #1e2d36;
                border-radius: 12px;
                padding: 14px 16px;
            }
            .kpi-label {
                font-size: 0.82rem;
                color: #9fb0bd;
            }
            .kpi-value {
                font-size: 1.55rem;
                font-weight: 700;
                margin-top: 4px;
            }
            .kpi-sub {
                font-size: 0.78rem;
                color: #7d8f9c;
                margin-top: 2px;
            }
            .kpi-green { color: #3be37d; }
            .kpi-red { color: #ff5c5c; }
            div[data-testid="stVerticalBlockBorderWrapper"] {
                background-color: #111a20;
                border-color: #1e2d36 !important;
                border-radius: 12px;
            }
            .badge-sample {
                display: inline-block;
                background: rgba(245, 158, 11, 0.16);
                color: #fbbf24;
                border: 1px solid rgba(245, 158, 11, 0.45);
                border-radius: 999px;
                padding: 2px 10px;
                font-size: 0.78rem;
                font-weight: 600;
                vertical-align: middle;
                margin-left: 8px;
            }
            .badge-live {
                display: inline-block;
                background: rgba(59, 227, 125, 0.16);
                color: #3be37d;
                border: 1px solid rgba(59, 227, 125, 0.45);
                border-radius: 999px;
                padding: 2px 10px;
                font-size: 0.78rem;
                font-weight: 600;
                vertical-align: middle;
                margin-left: 8px;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def source_badge(label: str, is_sample: bool) -> str:
    cls = "badge-sample" if is_sample else "badge-live"
    return f'<span class="{cls}">{label}</span>'
