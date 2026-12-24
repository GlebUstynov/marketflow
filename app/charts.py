from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

BG = "#111a20"
GRID = "#1e2d36"
GREEN = "#3be37d"
RED = "#ff5c5c"
BLUE = "#4da3ff"
PURPLE = "#a78bfa"
AMBER = "#f59e0b"
PALETTE = [GREEN, BLUE, PURPLE, "#e2e8f0", AMBER]


def _style_fig(fig: go.Figure, height: int, legend: bool = False) -> go.Figure:
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor=BG,
        plot_bgcolor=BG,
        height=height,
        margin=dict(l=10, r=10, t=10, b=10),
        showlegend=legend,
    )
    fig.update_xaxes(gridcolor=GRID)
    fig.update_yaxes(gridcolor=GRID)
    return fig


def price_volume_chart(df: pd.DataFrame, symbol: str, mode: str = "Candlestick") -> go.Figure:
    s = df[df["symbol"] == symbol].sort_values("date")
    fig = make_subplots(
        rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.05, row_heights=[0.74, 0.26]
    )
    if mode == "Candlestick":
        fig.add_trace(
            go.Candlestick(
                x=s["date"],
                open=s["open"],
                high=s["high"],
                low=s["low"],
                close=s["close"],
                name=symbol,
                increasing_line_color=GREEN,
                decreasing_line_color=RED,
            ),
            row=1,
            col=1,
        )
    else:
        fig.add_trace(
            go.Scatter(x=s["date"], y=s["close"], mode="lines", name=symbol, line=dict(color=GREEN, width=2)),
            row=1,
            col=1,
        )

    vol_colors = [GREEN if c >= o else RED for c, o in zip(s["close"], s["open"])]
    fig.add_trace(
        go.Bar(x=s["date"], y=s["volume"], name="Volume", marker_color=vol_colors, opacity=0.75),
        row=2,
        col=1,
    )
    fig.update_xaxes(rangeslider_visible=False)
    fig.update_yaxes(title_text="Price (USD)", row=1, col=1)
    fig.update_yaxes(title_text="Volume", row=2, col=1)
    return _style_fig(fig, height=370, legend=False)


def normalized_performance_chart(df: pd.DataFrame, assets: list[str]) -> go.Figure:
    fig = go.Figure()
    for i, sym in enumerate(assets):
        s = df[df["symbol"] == sym].sort_values("date")
        if s.empty:
            continue
        base = float(s["close"].iloc[0]) or 1.0
        fig.add_trace(
            go.Scatter(
                x=s["date"],
                y=(s["close"] / base) * 100.0,
                mode="lines",
                name=sym,
                line=dict(color=PALETTE[i % len(PALETTE)], width=2),
            )
        )
    return _style_fig(fig, height=250, legend=True)


def moving_averages_chart(df: pd.DataFrame, symbol: str) -> go.Figure:
    s = df[df["symbol"] == symbol].sort_values("date")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=s["date"], y=s["close"], name="Close", line=dict(color=GREEN, width=2)))
    for col, label, color in [
        ("sma_20", "SMA 20", BLUE),
        ("sma_50", "SMA 50", AMBER),
        ("sma_200", "SMA 200", PURPLE),
    ]:
        if col in s.columns and s[col].notna().any():
            fig.add_trace(go.Scatter(x=s["date"], y=s[col], name=label, line=dict(color=color, width=1.6)))
    fig.update_yaxes(title_text="Price (USD)")
    return _style_fig(fig, height=270, legend=True)


def rolling_volatility_chart(df: pd.DataFrame, symbol: str, annualized: bool = True) -> go.Figure:
    s = df[df["symbol"] == symbol].sort_values("date")
    col = "annualized_volatility" if annualized else "rolling_volatility"
    label = "Annualized Rolling Volatility" if annualized else "Rolling Volatility"
    fig = go.Figure()
    if col in s.columns and s[col].notna().any():
        fig.add_trace(go.Scatter(x=s["date"], y=s[col] * 100.0, name=label, line=dict(color=BLUE, width=2)))
    fig.update_yaxes(ticksuffix="%")
    return _style_fig(fig, height=250, legend=False)


def correlation_heatmap_chart(corr: pd.DataFrame) -> go.Figure:
    fig = go.Figure(
        go.Heatmap(
            z=corr.values,
            x=corr.columns.tolist(),
            y=corr.index.tolist(),
            colorscale=[[0.0, RED], [0.5, "#1e293b"], [1.0, GREEN]],
            zmin=-1.0,
            zmax=1.0,
            text=corr.round(2).values,
            texttemplate="%{text}",
        )
    )
    return _style_fig(fig, height=270, legend=False)


def benchmark_comparison_chart(bench_df: pd.DataFrame, symbol: str, benchmark: str = "SPY") -> go.Figure:
    fig = go.Figure()
    if not bench_df.empty:
        fig.add_trace(
            go.Scatter(
                x=bench_df["date"],
                y=bench_df["asset_cum_return"] * 100.0,
                name=symbol,
                line=dict(color=GREEN, width=2),
            )
        )
        fig.add_trace(
            go.Scatter(
                x=bench_df["date"],
                y=bench_df["benchmark_cum_return"] * 100.0,
                name=benchmark,
                line=dict(color=BLUE, width=2, dash="dash"),
            )
        )
    fig.update_yaxes(ticksuffix="%")
    return _style_fig(fig, height=250, legend=True)


def drawdown_chart(df: pd.DataFrame, symbol: str) -> go.Figure:
    s = df[df["symbol"] == symbol].sort_values("date")
    dd = ((s["close"] / s["close"].cummax()) - 1.0) * 100.0
    fig = go.Figure(
        go.Scatter(
            x=s["date"],
            y=dd,
            mode="lines",
            fill="tozeroy",
            line=dict(color=RED, width=1.8),
            fillcolor="rgba(255, 92, 92, 0.28)",
        )
    )
    fig.update_yaxes(ticksuffix="%")
    return _style_fig(fig, height=230, legend=False)


def anomaly_series_chart(
    scored_df: pd.DataFrame,
    symbol: str,
    anomaly_type: str,
    threshold: float,
) -> go.Figure:
    fig = go.Figure()
    y_col = "volume" if anomaly_type == "Volume" else "close"
    y_label = "Volume" if anomaly_type == "Volume" else "Price (USD)"

    if anomaly_type == "Volume":
        fig.add_trace(
            go.Bar(x=scored_df["date"], y=scored_df[y_col], name=y_label, marker_color=BLUE, opacity=0.65)
        )
    else:
        fig.add_trace(
            go.Scatter(x=scored_df["date"], y=scored_df[y_col], name=f"{symbol} {y_label}", line=dict(color=GREEN, width=2))
        )

    anom = scored_df[scored_df["z_score"].notna() & scored_df["is_anomaly"].fillna(False)]
    if not anom.empty:
        fig.add_trace(
            go.Scatter(
                x=anom["date"],
                y=anom[y_col],
                mode="markers",
                name=f"Anomaly (|z| >= {threshold:.1f})",
                marker=dict(color=RED, size=9, line=dict(color="#ffffff", width=1)),
            )
        )
    fig.update_yaxes(title_text=y_label)
    return _style_fig(fig, height=300, legend=True)


def zscore_chart(scored_df: pd.DataFrame, threshold: float) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(x=scored_df["date"], y=scored_df["z_score"], mode="lines", name="Z-Score", line=dict(color=BLUE, width=1.4))
    )
    anom = scored_df[scored_df["z_score"].notna() & scored_df["is_anomaly"].fillna(False)]
    if not anom.empty:
        fig.add_trace(
            go.Scatter(x=anom["date"], y=anom["z_score"], mode="markers", name="Outlier", marker=dict(color=RED, size=8))
        )
    fig.add_hline(y=threshold, line_dash="dash", line_color=RED)
    fig.add_hline(y=-threshold, line_dash="dash", line_color=RED)
    return _style_fig(fig, height=230, legend=False)
