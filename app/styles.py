from __future__ import annotations

import streamlit as st

THEME_CSS = """
<style>
    .stApp {
        background-color: #0b1115;
        color: #e6edf3;
    }
    [data-testid="stSidebar"] {
        background-color: #080d10;
        border-right: 1px solid #1b2830;
    }
    .brand-title {
        font-size: 1.65rem;
        font-weight: 800;
        color: #3be37d;
        line-height: 1.1;
        margin-bottom: 0.15rem;
    }
    .brand-sub {
        font-size: 0.8rem;
        color: #8b9bb0;
        margin-bottom: 1.4rem;
    }
    .kpi-card {
        background: #111a20;
        border: 1px solid #1f2f38;
        border-radius: 12px;
        padding: 14px 16px;
    }
    .kpi-label {
        font-size: 0.82rem;
        color: #9fb0c2;
        margin-bottom: 4px;
    }
    .kpi-value {
        font-size: 1.55rem;
        font-weight: 700;
        color: #f3f7fa;
    }
    .kpi-green { color: #3be37d; }
    .kpi-red { color: #ff6b6b; }
    .kpi-sub {
        font-size: 0.78rem;
        color: #7d8fa3;
        margin-top: 2px;
    }
    .panel-card {
        background: #111a20;
        border: 1px solid #1f2f38;
        border-radius: 12px;
        padding: 14px 16px;
        margin-top: 10px;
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
        margin-left: 8px;
        vertical-align: middle;
    }
    .badge-csv {
        display: inline-block;
        background: rgba(59, 227, 125, 0.14);
        color: #3be37d;
        border: 1px solid rgba(59, 227, 125, 0.4);
        border-radius: 999px;
        padding: 2px 10px;
        font-size: 0.78rem;
        font-weight: 600;
        margin-left: 8px;
        vertical-align: middle;
    }
    div.stButton > button[kind="primary"] {
        background-color: #3be37d;
        color: #07120b;
        font-weight: 700;
        border: none;
        border-radius: 8px;
    }
    div.stButton > button[kind="primary"]:hover {
        background-color: #2ec96b;
        color: #07120b;
    }
</style>
"""


def apply_theme() -> None:
    st.markdown(THEME_CSS, unsafe_allow_html=True)


def source_badge(label: str, is_sample: bool) -> str:
    css_class = "badge-sample" if is_sample else "badge-csv"
    return f'<span class="{css_class}">{label}</span>'
