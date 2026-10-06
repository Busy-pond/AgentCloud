"""Vertical execution timeline component for Agent Execution & Overview."""

import streamlit as st
from typing import Any

def render_execution_timeline(events: list[dict[str, Any]]):
    """Render vertical timestamped event timeline."""
    st.markdown(
        """
        <div class="stitch-panel-title">
            <span>⏱</span> Agent Step Execution Timeline
        </div>
        """,
        unsafe_allow_html=True
    )

    items_html = []
    for ev in events:
        tm = ev.get("time", "")
        step = ev.get("step", "")
        status = ev.get("status", "COMPLETED")

        color = "#10B981" if status == "COMPLETED" else ("#6366F1" if status == "RUNNING" else "#EF4444")
        icon = "✓" if status == "COMPLETED" else ("⟳" if status == "RUNNING" else "✗")

        item_html = f"""
        <div style="display: flex; align-items: center; justify-content: space-between; padding: 0.5rem 0; border-bottom: 1px solid #1E293B;">
            <div style="display: flex; align-items: center; gap: 0.75rem;">
                <span style="font-family: 'JetBrains Mono', monospace; font-size: 0.75rem; color: #64748B;">{tm}</span>
                <span style="font-size: 0.875rem; color: #F8FAFC; font-weight: 500;">{step}</span>
            </div>
            <span style="color: {color}; font-weight: 700; font-size: 0.85rem;">{icon}</span>
        </div>
        """
        items_html.append(item_html)

    st.markdown(
        f"""
        <div style="background-color: #0B0F17; border-radius: 6px; padding: 0.5rem 1rem;">
            {"".join(items_html)}
        </div>
        """,
        unsafe_allow_html=True
    )
