from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

BG = "#111a20"
GRID = "#233440"
TEXT = "#cbd5e1"
GREEN = "#3be37d"
RED = "#ff5c5c"
BLUE = "#4da3ff"
PURPLE = "#c084fc"
AMBER = "#f59e0b"
CYAN = "#22d3ee"
PALETTE = [GREEN, BLUE, PURPLE, AMBER, CYAN, "#f472b6"]


def _style_fig(fig: go.Figure, height: int, legend: bool = False) -> go.Figure:
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor=BG,
        plot_bgcolor=BG,
        font=dict(family="Inter, Segoe UI, sans-serif", size=12, color=TEXT),
        height=height,
        margin=dict(l=14, r=14, t=16, b=14),
        showlegend=legend,
        legend=dict(
            bgcolor="rgba(13, 21, 27, 0.85)",
            bordercolor=GRID,
            borderwidth=1,
            font=dict(size=11, color=TEXT),
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
        ),
        hovermode="x unified",
    )
    fig.update_xaxes(gridcolor=GRID, zerolinecolor=GRID, tickfont=dict(color=TEXT, size=11))
    fig.update_yaxes(gridcolor=GRID, zerolinecolor=GRID, tickfont=dict(color=TEXT, size=11))
    return fig


def price_volume_chart(df: pd.DataFrame, symbol: str, mode: str = "Candlestick") -> go.Figure:
    s = df[df["symbol"] == symbol].sort_values("date")
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.06,
        row_heights=[0.66, 0.34],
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
            go.Scatter(x=s["date"], y=s["close"], mode="lines", name=symbol, line=dict(color=GREEN, width=2.2)),
            row=1,
            col=1,
        )
    vol_colors = [GREEN if c >= o else RED for c, o in zip(s["close"], s["open"])]
    fig.add_trace(
        go.Bar(
            x=s["date"],
            y=s["volume"],
            name="Volume",
            marker=dict(color=vol_colors, line=dict(color=vol_colors, width=0.6)),
            opacity=0.92,
        ),
        row=2,
        col=1,
    )
    fig.update_xaxes(rangeslider_visible=False)
    fig.update_yaxes(title_text="Price (USD)", row=1, col=1)
    fig.update_yaxes(title_text="Volume", row=2, col=1)
    return _style_fig(fig, height=430, legend=True)


def normalized_performance_chart(df: pd.DataFrame, assets: list[str]) -> go.Figure:
    fig = go.Figure()
    dashes = ["solid", "solid", "dash", "dot", "dashdot", "longdash"]
    for i, sym in enumerate(assets):
        s = df[df["symbol"] == sym].sort_values("date")
        if s.empty:
            continue
        base = float(s["close"].iloc[0]) or 1.0
        color = PALETTE[i % len(PALETTE)]
        fig.add_trace(
            go.Scatter(
                x=s["date"],
                y=(s["close"] / base) * 100.0,
                mode="lines",
                name=sym,
                line=dict(color=color, width=2.4, dash=dashes[i % len(dashes)]),
            )
        )
    fig.update_yaxes(title_text="Index (Base = 100)")
    return _style_fig(fig, height=280, legend=True)


def moving_averages_chart(df: pd.DataFrame, symbol: str) -> go.Figure:
    s = df[df["symbol"] == symbol].sort_values("date")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=s["date"], y=s["close"], name="Close", line=dict(color="#f8fafc", width=1.8)))
    specs = [
        ("sma_20", "SMA 20", GREEN, 2.2, "solid"),
        ("sma_50", "SMA 50", AMBER, 2.4, "dash"),
        ("sma_200", "SMA 200", PURPLE, 2.8, "dot"),
    ]
    for col, label, color, width, dash in specs:
        if col in s.columns and s[col].notna().any():
            fig.add_trace(go.Scatter(x=s["date"], y=s[col], name=label, line=dict(color=color, width=width, dash=dash)))
    fig.update_yaxes(title_text="Price (USD)")
    return _style_fig(fig, height=290, legend=True)


def rolling_volatility_chart(df: pd.DataFrame, symbol: str, annualized: bool = True) -> go.Figure:
    s = df[df["symbol"] == symbol].sort_values("date")
    col = "annualized_volatility" if annualized else "rolling_volatility"
    fig = go.Figure()
    if col in s.columns and s[col].notna().any():
        fig.add_trace(
            go.Scatter(
                x=s["date"],
                y=s[col] * 100.0,
                name="Volatility",
                line=dict(color=CYAN, width=3.2),
            )
        )
    fig.update_yaxes(ticksuffix="%", title_text="Volatility")
    return _style_fig(fig, height=290, legend=False)


def correlation_heatmap_chart(corr: pd.DataFrame) -> go.Figure:
    fig = go.Figure(
        go.Heatmap(
            z=corr.values,
            x=corr.columns.tolist(),
            y=corr.index.tolist(),
            colorscale=[
                [0.0, RED],
                [0.25, "#7f1d1d"],
                [0.5, "#334155"],
                [0.75, "#14532d"],
                [1.0, GREEN],
            ],
            zmin=-1.0,
            zmid=0.0,
            zmax=1.0,
            text=corr.round(2).values,
            texttemplate="%{text}",
            hovertemplate="Assets: %{y} vs %{x}<br>Correlation: %{z:.2f}<extra></extra>",
            colorbar=dict(tickmode="array", tickvals=[-1.0, -0.5, 0.0, 0.5, 1.0]),
        )
    )
    return _style_fig(fig, height=300, legend=False)


def benchmark_comparison_chart(df: pd.DataFrame, symbol: str, benchmark: str = "SPY") -> go.Figure:
    s = df[df["symbol"] == symbol].sort_values("date")
    b = df[df["symbol"] == benchmark].sort_values("date")
    fig = go.Figure()
    if not s.empty and "cumulative_return" in s.columns:
        fig.add_trace(
            go.Scatter(
                x=s["date"],
                y=s["cumulative_return"] * 100.0,
                name=symbol,
                line=dict(color=GREEN, width=2.4, dash="solid"),
            )
        )
    if not b.empty and "cumulative_return" in b.columns:
        fig.add_trace(
            go.Scatter(
                x=b["date"],
                y=b["cumulative_return"] * 100.0,
                name=benchmark,
                line=dict(color=BLUE, width=2.2, dash="dash"),
            )
        )
    fig.update_yaxes(ticksuffix="%", title_text="Cumulative Return")
    return _style_fig(fig, height=280, legend=True)


def drawdown_chart(df: pd.DataFrame, symbol: str) -> go.Figure:
    s = df[df["symbol"] == symbol].sort_values("date")
    dd = ((s["close"] / s["close"].cummax()) - 1.0) * 100.0
    fig = go.Figure(
        go.Scatter(
            x=s["date"],
            y=dd,
            mode="lines",
            name="Drawdown",
            fill="tozeroy",
            line=dict(color=RED, width=2.0),
            fillcolor="rgba(255, 92, 92, 0.25)",
        )
    )
    fig.update_yaxes(ticksuffix="%", title_text="Drawdown")
    return _style_fig(fig, height=260, legend=False)


def anomaly_series_chart(scored_df: pd.DataFrame, symbol: str, anomaly_type: str, threshold: float) -> go.Figure:
    fig = go.Figure()
    y_col = "volume" if anomaly_type == "Volume" else "close"
    if anomaly_type == "Volume":
        fig.add_trace(
            go.Bar(
                x=scored_df["date"],
                y=scored_df[y_col],
                name="Volume",
                marker_color=BLUE,
                opacity=0.72,
                customdata=scored_df["active_zscore"],
                hovertemplate="Date: %{x|%Y-%m-%d}<br>Volume: %{y:,.0f}<br>Z-Score: %{customdata:+.2f}<extra></extra>",
            )
        )
    else:
        fig.add_trace(
            go.Scatter(
                x=scored_df["date"],
                y=scored_df[y_col],
                name=f"{symbol} Close",
                line=dict(color=CYAN, width=2.1),
                customdata=scored_df["active_zscore"],
                hovertemplate="Date: %{x|%Y-%m-%d}<br>Close: %{y:,.2f}<br>Z-Score: %{customdata:+.2f}<extra></extra>",
            )
        )

    anom = scored_df[scored_df["active_zscore"].notna() & scored_df["active_flag"]]
    if not anom.empty:
        pos = anom[anom["active_zscore"] >= 0]
        neg = anom[anom["active_zscore"] < 0]
        if not pos.empty:
            fig.add_trace(
                go.Scatter(
                    x=pos["date"],
                    y=pos[y_col],
                    mode="markers",
                    name=f"Positive (z >= +{threshold:.1f})",
                    marker=dict(color=GREEN, size=13, symbol="circle", line=dict(color="#07110c", width=1.5)),
                    customdata=pos["active_zscore"],
                    hovertemplate="Date: %{x|%Y-%m-%d}<br>Value: %{y:,.2f}<br>Z-Score: %{customdata:+.2f}<extra></extra>",
                )
            )
        if not neg.empty:
            fig.add_trace(
                go.Scatter(
                    x=neg["date"],
                    y=neg[y_col],
                    mode="markers",
                    name=f"Negative (z <= -{threshold:.1f})",
                    marker=dict(color=RED, size=13, symbol="diamond", line=dict(color="#ffffff", width=1.2)),
                    customdata=neg["active_zscore"],
                    hovertemplate="Date: %{x|%Y-%m-%d}<br>Value: %{y:,.2f}<br>Z-Score: %{customdata:+.2f}<extra></extra>",
                )
            )
    return _style_fig(fig, height=320, legend=True)


def zscore_chart(scored_df: pd.DataFrame, threshold: float) -> go.Figure:
    fig = go.Figure()
    dates = scored_df["date"]

    # Translucent band between -threshold and +threshold
    fig.add_trace(
        go.Scatter(
            x=dates,
            y=[threshold] * len(dates),
            mode="lines",
            line=dict(color=AMBER, width=2.0, dash="dash"),
            name=f"+{threshold:.1f} Threshold",
            hoverinfo="skip",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=dates,
            y=[-threshold] * len(dates),
            mode="lines",
            line=dict(color=AMBER, width=2.0, dash="dash"),
            fill="tonexty",
            fillcolor="rgba(148, 163, 184, 0.12)",
            name=f"-{threshold:.1f} Threshold",
            hoverinfo="skip",
        )
    )

    fig.add_trace(
        go.Scatter(
            x=dates,
            y=scored_df["active_zscore"],
            mode="lines",
            name="Z-Score",
            line=dict(color=BLUE, width=1.7),
            customdata=scored_df["close"] if "close" in scored_df.columns else scored_df["volume"],
            hovertemplate="Date: %{x|%Y-%m-%d}<br>Metric: %{customdata:,.2f}<br>Z-Score: %{y:+.2f}<extra></extra>",
        )
    )

    anom = scored_df[scored_df["active_zscore"].notna() & scored_df["active_flag"]]
    if not anom.empty:
        pos = anom[anom["active_zscore"] >= 0]
        neg = anom[anom["active_zscore"] < 0]
        if not pos.empty:
            fig.add_trace(
                go.Scatter(
                    x=pos["date"],
                    y=pos["active_zscore"],
                    mode="markers",
                    name="Positive Outlier",
                    marker=dict(color=GREEN, size=12, line=dict(color="#07110c", width=1.4)),
                    customdata=pos["close"] if "close" in pos.columns else pos["volume"],
                    hovertemplate="Date: %{x|%Y-%m-%d}<br>Metric: %{customdata:,.2f}<br>Z-Score: %{y:+.2f}<extra></extra>",
                )
            )
        if not neg.empty:
            fig.add_trace(
                go.Scatter(
                    x=neg["date"],
                    y=neg["active_zscore"],
                    mode="markers",
                    name="Negative Outlier",
                    marker=dict(color=RED, size=12, symbol="diamond", line=dict(color="#ffffff", width=1.1)),
                    customdata=neg["close"] if "close" in neg.columns else neg["volume"],
                    hovertemplate="Date: %{x|%Y-%m-%d}<br>Metric: %{customdata:,.2f}<br>Z-Score: %{y:+.2f}<extra></extra>",
                )
            )
    return _style_fig(fig, height=260, legend=True)
