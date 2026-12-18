from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

# ---------------------------------------------------------------------------
# 1. APP SETTINGS & PATHS
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="MarketFlow — Dashboard",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

APP_DIR = Path(__file__).resolve().parent
ROOT_DIR = APP_DIR.parent
DATA_PATH = APP_DIR / "data" / "processed_market_data.csv"
PROCESSED_CSV = ROOT_DIR / "data" / "processed" / "processed_market_data.csv"

REQUIRED_COLUMNS = ["date", "symbol", "open", "high", "low", "close", "volume"]
PRICE_COLUMNS = ["open", "high", "low", "close"]
DEFAULT_SYMBOLS = ["AAPL", "MSFT", "NVDA", "SPY"]

# 
# STYLES 

st.markdown(
    """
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
        .kpi-green {
            color: #3be37d;
        }
        .kpi-red {
            color: #ff6b6b;
        }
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
    """,
    unsafe_allow_html=True,
)



# 2. SAMPLE DATA

def generate_sample_data(symbols: list[str] | None = None, periods: int = 260) -> pd.DataFrame:
    """Create reproducible demonstration OHLCV data. This is not real market data."""
    target_symbols = symbols or DEFAULT_SYMBOLS
    rng = np.random.default_rng(42)
    dates = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=periods)

    starting_prices = {
        "AAPL": 190.0,
        "MSFT": 380.0,
        "NVDA": 125.0,
        "SPY": 480.0,
    }
    base_volumes = {
        "AAPL": 52_000_000,
        "MSFT": 22_000_000,
        "NVDA": 240_000_000,
        "SPY": 65_000_000,
    }

    frames: list[pd.DataFrame] = []
    for sym in target_symbols:
        start = starting_prices.get(sym, 150.0)
        rets = rng.normal(loc=0.0011, scale=0.014, size=periods)
        close = start * np.cumprod(1.0 + rets)
        open_p = np.roll(close, 1)
        open_p[0] = start
        spread = np.abs(rng.normal(0.008, 0.005, size=periods))
        high = np.maximum(open_p, close) * (1.0 + spread)
        low = np.minimum(open_p, close) * (1.0 - spread)
        volume = (
            base_volumes.get(sym, 30_000_000)
            * rng.uniform(0.55, 1.65, size=periods)
        ).astype(np.int64)

        frames.append(
            pd.DataFrame(
                {
                    "date": dates,
                    "symbol": sym,
                    "open": np.round(open_p, 2),
                    "high": np.round(high, 2),
                    "low": np.round(low, 2),
                    "close": np.round(close, 2),
                    "volume": volume,
                }
            )
        )

    return pd.concat(frames, ignore_index=True)



# 3. DATA LOADING & VALIDATION

@st.cache_data(show_spinner=False)
def load_market_data() -> tuple[pd.DataFrame, str, bool]:
    """Return (dataframe, source_label, is_sample_data)."""
    candidate = (
        PROCESSED_CSV
        if PROCESSED_CSV.exists() and PROCESSED_CSV.stat().st_size > 0
        else (DATA_PATH if DATA_PATH.exists() and DATA_PATH.stat().st_size > 0 else None)
    )
    if candidate is not None:
        df = pd.read_csv(candidate)
        missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
        if not missing and not df.empty:
            df["date"] = pd.to_datetime(df["date"])
            df["symbol"] = df["symbol"].astype(str).str.upper()
            for col in PRICE_COLUMNS:
                df[col] = pd.to_numeric(df[col], errors="coerce")
            df["volume"] = pd.to_numeric(df["volume"], errors="coerce").fillna(0).astype(np.int64)
            df = df.dropna(subset=["date", "symbol", "close"])
            df = df.sort_values(["symbol", "date"]).drop_duplicates(subset=["symbol", "date"])
            return df, f"CSV ({candidate.name})", False

    sample = generate_sample_data(DEFAULT_SYMBOLS)
    return sample, "Sample Data", True


def compute_summary(df: pd.DataFrame, is_sample: bool) -> pd.DataFrame:
    source_tag = "Sample Data" if is_sample else "Processed CSV"
    rows = []
    for sym, grp in df.groupby("symbol", sort=True):
        grp = grp.sort_values("date")
        if len(grp) < 2:
            continue
        last_close = float(grp["close"].iloc[-1])
        prev_close = float(grp["close"].iloc[-2])
        first_close = float(grp["close"].iloc[0])
        daily_ret = (last_close - prev_close) / prev_close if prev_close else 0.0
        cum_ret = (last_close - first_close) / first_close if first_close else 0.0
        vol = int(grp["volume"].iloc[-1])
        rows.append(
            {
                "Asset": sym,
                "Latest Close": round(last_close, 2),
                "Daily Return": daily_ret,
                "Cumulative Return": cum_ret,
                "Volume": vol,
                "Sample Data": source_tag,
                "Last Date": grp["date"].iloc[-1].strftime("%b %d, %Y"),
                "Delta Abs": last_close - prev_close,
            }
        )
    return pd.DataFrame(rows)



# 4. SIDEBAR NAVIGATION

with st.sidebar:
    st.markdown('<div class="brand-title">MarketFlow</div>', unsafe_allow_html=True)
    st.markdown('<div class="brand-sub">Student FinTech Analytics</div>', unsafe_allow_html=True)

    nav_section = st.radio(
        "Navigation",
        ["Dashboard", "Analytics", "Anomalies", "Data & ETL"],
        index=0,
        label_visibility="collapsed",
    )

data_all, source_label, is_sample_data = load_market_data()
available_symbols = sorted(data_all["symbol"].unique().tolist())

if nav_section != "Dashboard":
    st.title(nav_section)
    st.info(
        f"not yet available **{nav_section}**  "
        f"change to `backend/`."
    )
    st.stop()


# 5. HEADER & FILTERS

badge_html = (
    '<span class="badge-sample">Sample Data</span>'
    if is_sample_data
    else f'<span class="badge-csv">{source_label}</span>'
)
st.markdown(f"# Dashboard {badge_html}", unsafe_allow_html=True)
st.caption("Asset overview, performance, and key market metrics")

if "applied_filters" not in st.session_state:
    min_d = data_all["date"].min().date()
    max_d = data_all["date"].max().date()
    default_sel = [s for s in DEFAULT_SYMBOLS if s in available_symbols] or available_symbols[:4]
    st.session_state.applied_filters = (default_sel, min_d, max_d)

f_col1, f_col2, f_col3 = st.columns([4.5, 3.2, 1.3])
with f_col1:
    selected_assets = st.multiselect(
        "Asset(s)",
        options=available_symbols,
        default=st.session_state.applied_filters[0],
    )
with f_col2:
    min_date = data_all["date"].min().date()
    max_date = data_all["date"].max().date()
    date_range = st.date_input(
        "Date Range",
        value=(st.session_state.applied_filters[1], st.session_state.applied_filters[2]),
        min_value=min_date,
        max_value=max_date,
    )
with f_col3:
    st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
    if st.button("Update", type="primary", use_container_width=True):
        if isinstance(date_range, (list, tuple)) and len(date_range) == 2:
            st.session_state.applied_filters = (
                selected_assets or available_symbols[:1],
                date_range[0],
                date_range[1],
            )

active_assets, start_d, end_d = st.session_state.applied_filters
filtered = data_all[
    (data_all["symbol"].isin(active_assets))
    & (data_all["date"].dt.date >= start_d)
    & (data_all["date"].dt.date <= end_d)
].copy()

if filtered.empty:
    st.warning
    st.stop()

summary_df = compute_summary(filtered, is_sample_data)
lead_asset = active_assets[0]
lead_row = summary_df[summary_df["Asset"] == lead_asset].iloc[0]