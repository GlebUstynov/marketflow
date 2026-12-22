from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

BG = "#111a20"
GRID = "#1e2d36"
GREEN = "#3be37d"
RED = "#ff5c5c"
PALETTE = ["#3be37d", "#4da3ff", "#a78bfa", "#e2e8f0", "#f59e0b"]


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
    s = df.sort_values("date")
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.05, row_heights=[0.74, 0.26])

    if mode == "Candlestick":
        fig.add_trace(
            go.Candlestick(
                x=s["date"], open=s["open"], high=s["high"], low=s["low"], close=s["close"],
                name=symbol, increasing_line_color=GREEN, decreasing_line_color=RED,
            ),
            row=1, col=1,
        )
    else:
        fig.add_trace(
            go.Scatter(x=s["date"], y=s["close"], mode="lines", name=symbol, line=dict(color=GREEN, width=2)),
            row=1, col=1,
        )

    vol_colors = [GREEN if c >= o else RED for c, o in zip(s["close"], s["open"])]
    fig.add_trace(go.Bar(x=s["date"], y=s["volume"], name="Volume", marker_color=vol_colors, opacity=0.75), row=2, col=1)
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
        fig.add_trace(go.Scatter(x=s["date"], y=(s["close"] / base) * 100.0, mode="lines", name=sym, line=dict(color=PALETTE[i % len(PALETTE)], width=2)))
    return _style_fig(fig, height=250, legend=True)


def correlation_heatmap_chart(corr: pd.DataFrame) -> go.Figure:
    fig = go.Figure(
        go.Heatmap(
            z=corr.values,
            x=corr.columns.tolist(),
            y=corr.index.tolist(),
            colorscale=[[0.0, "#1d4ed8"], [0.5, "#0ea5e9"], [1.0, GREEN]],
            zmin=0.5, zmax=1.0,
            text=corr.round(2).values,
            texttemplate="%{text}",
        )
    )
    return _style_fig(fig, height=270, legend=False)


def cumulative_return_chart(df: pd.DataFrame, assets: list[str]) -> go.Figure:
    fig = go.Figure()
    for i, sym in enumerate(assets):
        s = df[df["symbol"] == sym].sort_values("date")
        if s.empty:
            continue
        base = float(s["close"].iloc[0]) or 1.0
        cum = (s["close"] / base - 1.0) * 100.0
        fig.add_trace(go.Scatter(x=s["date"], y=cum, mode="lines", name=sym, line=dict(color=PALETTE[i % len(PALETTE)], width=2)))
    fig.update_yaxes(ticksuffix="%")
    return _style_fig(fig, height=270, legend=True)


def drawdown_chart(df: pd.DataFrame, symbol: str) -> go.Figure:
    s = df[df["symbol"] == symbol].sort_values("date")
    dd = ((s["close"] / s["close"].cummax()) - 1.0) * 100.0
    fig = go.Figure(go.Scatter(x=s["date"], y=dd, mode="lines", fill="tozeroy", line=dict(color=RED, width=1.8), fillcolor="rgba(255, 92, 92, 0.28)"))
    fig.update_yaxes(ticksuffix="%")
    return _style_fig(fig, height=230, legend=False)


def anomaly_price_chart(scored_df: pd.DataFrame, symbol: str, threshold: float) -> go.Figure:
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(go.Scatter(x=scored_df["date"], y=scored_df["close"], name="Price (USD)", line=dict(color=GREEN, width=2)), secondary_y=False)
    fig.add_trace(go.Scatter(x=scored_df["date"], y=scored_df["daily_return"] * 100.0, name="Daily Return (RHS)", line=dict(color="#4da3ff", width=1), opacity=0.65), secondary_y=True)
    anom = scored_df[scored_df["is_anomaly"]]
    if not anom.empty:
        fig.add_trace(
            go.Scatter(
                x=anom["date"], y=anom["close"], mode="markers",
                name=f"Anomaly (|z| ≥ {threshold:.1f})",
                marker=dict(color=RED, size=9, line=dict(color="#ffffff", width=1)),
            ),
            secondary_y=False,
        )
    fig.update_yaxes(title_text="Price (USD)", secondary_y=False)
    fig.update_yaxes(title_text="Daily Return", ticksuffix="%", secondary_y=True)
    return _style_fig(fig, height=300, legend=True)


def zscore_chart(scored_df: pd.DataFrame, threshold: float) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=scored_df["date"], y=scored_df["score"], mode="lines", name="Z-Score", line=dict(color="#4da3ff", width=1.3)))
    anom = scored_df[scored_df["is_anomaly"]]
    if not anom.empty:
        fig.add_trace(go.Scatter(x=anom["date"], y=anom["score"], mode="markers", marker=dict(color=RED, size=8), name="Outlier"))
    fig.add_hline(y=threshold, line_dash="dash", line_color=RED)
    fig.add_hline(y=-threshold, line_dash="dash", line_color=RED)
    return _style_fig(fig, height=230, legend=False)


def quality_trend_chart(trend_df: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    for col, color in [("Missing Values", GREEN), ("Duplicate Rows", "#4da3ff"), ("Invalid Rows", "#a78bfa")]:
        fig.add_trace(go.Bar(x=trend_df["Date"], y=trend_df[col], name=col, marker_color=color))
    fig.update_layout(barmode="group")
    fig.update_yaxes(range=[0, 10], title_text="Row Count")
    return _style_fig(fig, height=240, legend=True)
