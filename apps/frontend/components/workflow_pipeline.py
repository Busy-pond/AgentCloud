"""Horizontal 10-node hero pipeline component matching Stitch design."""

import streamlit as st
from typing import Any

def render_workflow_pipeline(stages: list[dict[str, Any]]):
    """Render the 10-stage horizontal pipeline with status colors and step durations."""
    st.markdown(
        """
        <div style="margin-bottom: 0.5rem; display: flex; justify-content: space-between; align-items: center;">
            <div style="font-weight: 700; color: #F8FAFC; font-size: 0.95rem; text-transform: uppercase; letter-spacing: 0.05em;">
                ⚡ End-to-End Autonomous Execution Pipeline
            </div>
            <div style="font-size: 0.75rem; color: #94A3B8;">
                GitHub App ➔ Secure Sandbox ➔ Testing ➔ Git Commit & Push
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    # Render horizontal scrollable container or columns
    node_html_items = []
    for stage in stages:
        num = stage.get("id", "00")
        name = stage.get("name", "Stage")
        subtitle = stage.get("subtitle", "")
        status = stage.get("status", "PENDING").upper()
        duration = stage.get("duration", "")
        detail = stage.get("detail", "")

        status_cls = f"status-{status.lower()}"
        
        status_symbol = "✓" if status == "SUCCESS" else ("⟳" if status == "RUNNING" else ("!" if status == "WARNING" else ("✗" if status == "FAILED" else "○")))
        status_color = "#10B981" if status == "SUCCESS" else ("#6366F1" if status == "RUNNING" else ("#F59E0B" if status == "WARNING" else ("#EF4444" if status == "FAILED" else "#64748B")))

        node_html = f"""
        <div class="pipeline-node {status_cls}" title="{detail}">
            <div class="pipeline-step-num">{num} {subtitle.upper()}</div>
            <div class="pipeline-step-title">{name}</div>
            <div class="pipeline-step-status" style="color: {status_color}; margin-top: 0.3rem;">
                {status_symbol} {status}
            </div>
            <div class="pipeline-step-time">{duration}</div>
        </div>
        """
        node_html_items.append(node_html)

    pipeline_inner_html = "".join(node_html_items)

    st.markdown(
        f"""
        <div class="pipeline-container">
            {pipeline_inner_html}
        </div>
        """,
        unsafe_allow_html=True
    )
