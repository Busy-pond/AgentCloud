"""Terminal log viewer component with filtering and JetBrains Mono typography."""

import streamlit as st
from typing import Any

def render_terminal(logs: list[dict[str, Any]], height: int = 380, title: str = "Execution Log Telemetry"):
    """Render terminal log window with log level highlighting."""
    st.markdown(
        f"""
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.5rem;">
            <div style="font-weight: 600; color: #94A3B8; font-size: 0.85rem; font-family: 'JetBrains Mono', monospace;">
                🖥 {title}
            </div>
            <div style="font-size: 0.75rem; color: #64748B; font-family: 'JetBrains Mono', monospace;">
                {len(logs)} events logged
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    log_lines_html = []
    for entry in logs:
        tm = entry.get("time", "10:30:00")
        lvl = entry.get("level", "INFO").upper()
        svc = entry.get("service", "SYSTEM").upper()
        msg = entry.get("msg", "")

        lvl_cls = "log-info"
        if lvl in ("SUCCESS", "PASS", "OK"):
            lvl_cls = "log-success"
        elif lvl in ("WARN", "WARNING"):
            lvl_cls = "log-warn"
        elif lvl in ("ERROR", "FAIL", "CRITICAL"):
            lvl_cls = "log-error"

        line_html = f"""
        <div class="terminal-line">
            <span class="terminal-time">[{tm}]</span>
            <span class="{lvl_cls}" style="min-width: 70px;">{lvl}</span>
            <span style="color: #6366F1; min-width: 80px;">[{svc}]</span>
            <span style="color: #E2E8F0;">{msg}</span>
        </div>
        """
        log_lines_html.append(line_html)

    st.markdown(
        f"""
        <div class="terminal-window" style="max-height: {height}px;">
            {"".join(log_lines_html)}
        </div>
        """,
        unsafe_allow_html=True
    )
