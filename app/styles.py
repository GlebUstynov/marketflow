from __future__ import annotations

import streamlit as st


def apply_theme() -> None:
    st.markdown(
        """
        <style>
            /* Streamlit header */
            header[data-testid="stHeader"] {
                background: transparent !important;
                background-image: none !important;
                border: none !important;
                box-shadow: none !important;
                backdrop-filter: none !important;
                height: 2.6rem !important;
                pointer-events: none !important;
            }

            [data-testid="stToolbar"] {
                background: transparent !important;
                border: none !important;
                box-shadow: none !important;
            }

            .stAppDeployButton,
            [data-testid="stAppDeployButton"],
            [data-testid="stDecoration"],
            [data-testid="stStatusWidget"],
            [data-testid="stMainMenu"],
            #MainMenu,
            footer {
                display: none !important;
            }

            /* Sidebar controls */
            [data-testid="stSidebarCollapsedControl"],
            [data-testid="stSidebarCollapseButton"],
            [data-testid="stSidebarCollapsedControl"] button,
            [data-testid="stSidebarCollapseButton"] button {
                visibility: visible !important;
                opacity: 1 !important;
                pointer-events: auto !important;
                color: #3be37d !important;
            }

            header[data-testid="stHeader"] button {
                pointer-events: auto !important;
                color: #3be37d !important;
                background-color: #111a20 !important;
                border: 1px solid #1e2d36 !important;
                border-radius: 8px !important;
            }

            /* Main layout */
            .block-container,
            [data-testid="stMainBlockContainer"] {
                padding-top: 2.75rem !important;
                padding-bottom: 1.75rem !important;
                padding-left: 1.25rem !important;
                padding-right: 1.25rem !important;
                max-width: 100% !important;
                width: 100% !important;
            }

            .stApp {
                background-color: #0b1217;
                color: #e6edf3;
                font-family: Inter, -apple-system,
                    BlinkMacSystemFont, "Segoe UI", sans-serif;
            }

            /* Sidebar */
            section[data-testid="stSidebar"] {
                background-color: #0d151b;
                border-right: 1px solid #1e2d36;
                padding-top: 0.9rem;
            }

            section[data-testid="stSidebar"] > div:first-child {
                padding-top: 0.25rem;
            }

            .brand-title {
                font-size: 1.75rem;
                font-weight: 800;
                color: #3be37d;
                line-height: 1.15;
                letter-spacing: -0.02em;
                margin-bottom: 1.15rem;
            }

            /* Navigation buttons */
            section[data-testid="stSidebar"] .stButton > button {
                justify-content: flex-start !important;
                text-align: left !important;
                border-radius: 8px !important;
                padding: 0.62rem 0.88rem !important;
                font-size: 0.94rem !important;
                font-weight: 600 !important;
                margin-bottom: 0.2rem !important;
                transition: background-color 0.15s ease,
                    border-color 0.15s ease;
            }

            section[data-testid="stSidebar"] button[kind="secondary"] {
                background-color: #111a20 !important;
                color: #cbd5e1 !important;
                border: 1px solid #1e2d36 !important;
            }

            section[data-testid="stSidebar"] button[kind="secondary"]:hover {
                background-color: #16222b !important;
                color: #f8fafc !important;
                border-color: #2c404d !important;
            }

            section[data-testid="stSidebar"] button[kind="primary"] {
                background-color: #3be37d !important;
                color: #07110c !important;
                border: 1px solid #3be37d !important;
                font-weight: 700 !important;
            }

            /* Action buttons */
            button[kind="primary"],
            .main button[kind="primary"],
            div[data-testid="stButton"] > button[kind="primary"] {
                background-color: #3be37d !important;
                color: #07110c !important;
                border: 1px solid #3be37d !important;
                border-radius: 8px !important;
                font-weight: 700 !important;
            }

            button[kind="primary"]:hover,
            .main button[kind="primary"]:hover,
            div[data-testid="stButton"] > button[kind="primary"]:hover {
                background-color: #2fd16f !important;
                border-color: #2fd16f !important;
                color: #07110c !important;
            }

            /* Asset selection */
            span[data-baseweb="tag"] {
                background-color: rgba(59, 227, 125, 0.14) !important;
                color: #b7f7cf !important;
                border: 1px solid rgba(59, 227, 125, 0.36) !important;
                border-radius: 6px !important;
            }

            span[data-baseweb="tag"] svg {
                fill: #86efac !important;
            }

            /* Page headings */
            .page-header-row {
                display: flex;
                align-items: baseline;
                gap: 10px;
                flex-wrap: wrap;
                margin-bottom: 0.15rem;
            }

            .page-title {
                font-size: 1.85rem;
                font-weight: 800;
                color: #f8fafc;
                letter-spacing: -0.02em;
                margin: 0;
                line-height: 1.15;
            }

            .page-subtitle {
                font-size: 0.86rem;
                color: #8b9eb0;
                margin-bottom: 0.9rem;
            }

            /* KPI cards */
            .kpi-card {
                background: #111a20;
                border: 1px solid #1e2d36;
                border-radius: 10px;
                padding: 13px 15px;
                margin-bottom: 0.35rem;
                min-height: 94px;
                width: 100%;
                box-sizing: border-box;
            }

            .kpi-card-ok {
                border-color: rgba(59, 227, 125, 0.42);
            }

            .kpi-card-warn {
                border-color: rgba(245, 158, 11, 0.52);
            }

            .kpi-card-err {
                border-color: rgba(255, 92, 92, 0.52);
            }

            .kpi-top {
                display: flex;
                align-items: center;
                gap: 6px;
                font-size: 0.79rem;
                color: #94a3b8;
                font-weight: 600;
            }

            .kpi-icon {
                font-size: 0.74rem;
                line-height: 1;
                letter-spacing: 0.04em;
                color: #8b9eb0;
            }

            .kpi-label {
                font-size: 0.80rem;
                color: #94a3b8;
                font-weight: 600;
            }

            .kpi-value {
                font-size: 1.46rem;
                font-weight: 800;
                margin-top: 5px;
                color: #f8fafc;
                letter-spacing: -0.01em;
            }

            .kpi-sub {
                font-size: 0.73rem;
                color: #768a9c;
                margin-top: 2px;
            }

            .kpi-green {
                color: #3be37d;
            }

            .kpi-red {
                color: #ff5c5c;
            }

            .kpi-amber {
                color: #fbbf24;
            }

            /* Containers, tables and charts */
            div[data-testid="stVerticalBlockBorderWrapper"] {
                background-color: #111a20;
                border: 1px solid #1e2d36 !important;
                border-radius: 10px;
                padding: 0.45rem 0.65rem;
                width: 100%;
            }

            div[data-testid="stDataFrame"],
            div[data-testid="stPlotlyChart"] {
                width: 100% !important;
            }

            /* Source badges */
            .badge-sample,
            .badge-live,
            .badge-err {
                display: inline-block;
                border-radius: 999px;
                padding: 2px 10px;
                font-size: 0.74rem;
                font-weight: 600;
                vertical-align: middle;
            }

            .badge-sample {
                background: rgba(245, 158, 11, 0.14);
                color: #fbbf24;
                border: 1px solid rgba(245, 158, 11, 0.45);
            }

            .badge-live {
                background: rgba(59, 227, 125, 0.14);
                color: #3be37d;
                border: 1px solid rgba(59, 227, 125, 0.45);
            }

            .badge-err {
                background: rgba(255, 92, 92, 0.14);
                color: #ff5c5c;
                border: 1px solid rgba(255, 92, 92, 0.45);
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def source_badge(
    label: str,
    is_sample: bool,
    is_error: bool = False,
) -> str:
    if is_error:
        cls = "badge-err"
    elif is_sample:
        cls = "badge-sample"
    else:
        cls = "badge-live"

    return f'<span class="{cls}">{label}</span>'