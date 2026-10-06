"""KPI metric card component matching Stitch design."""

import streamlit as st

def render_metric_card(label: str, value: str, trend: str | None = None, is_up_good: bool = True):
    """Render a single styled metric card."""
    trend_html = ""
    if trend:
        if (is_up_good and trend.startswith("+")) or (not is_up_good and trend.startswith("-")):
            cls = "trend-up"
            icon = "↑" if trend.startswith("+") else "↓"
        else:
            cls = "trend-warn"
            icon = "↓" if trend.startswith("-") else "↑"
        
        trend_html = f'<div class="metric-trend {cls}">{icon} {trend.lstrip("+-")}</div>'

    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
            {trend_html}
        </div>
        """,
        unsafe_allow_html=True
    )
