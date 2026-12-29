from __future__ import annotations

import pandas as pd
import streamlit as st


def render_kpi_row(cards: list[dict]) -> None:
    cols = st.columns(len(cards))
    for col, card in zip(cols, cards):
        tone = card.get("tone", "neutral")
        value_cls = "kpi-green" if tone == "positive" else ("kpi-red" if tone == "negative" else "")
        icon = card.get("icon", "")
        icon_html = f'<span class="kpi-icon {value_cls}">{icon}</span>' if icon else ""
        sub_html = f'<div class="kpi-sub">{card["sub"]}</div>' if card.get("sub") else ""
        with col:
            st.markdown(
                f"""
                <div class="kpi-card">
                    <div class="kpi-top">{icon_html}<span class="kpi-label">{card["label"]}</span></div>
                    <div class="kpi-value {value_cls}">{card["value"]}</div>
                    {sub_html}
                </div>
                """,
                unsafe_allow_html=True,
            )


def render_csv_export(df: pd.DataFrame, filename: str, label: str = "Export CSV") -> None:
    if df.empty:
        return
    csv_bytes = df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label=label,
        data=csv_bytes,
        file_name=filename,
        mime="text/csv",
        use_container_width=False,
    )
