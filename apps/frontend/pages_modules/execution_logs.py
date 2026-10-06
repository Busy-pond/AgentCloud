"""Execution Logs Page module for AgentCloud Streamlit Control Plane."""

import streamlit as st
from components.terminal import render_terminal


def render_execution_logs_page(client, backend_online: bool):
    """Render interactive dark terminal log viewer with level filtering and search query."""
    st.markdown(
        """
        <div style="margin-bottom: 1rem;">
            <h2 style="font-size: 1.75rem; font-weight: 700; color: #F8FAFC; margin-bottom: 0.25rem;">
                ▤ Structured Execution Logs
            </h2>
            <div style="font-size: 0.95rem; color: #94A3B8;">
                Real-time log events streamed across GitHub authentication, repository scanning, sandbox lifecycle, and agent tool execution.
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    all_logs = client.logs()

    # Filter Controls
    col1, col2 = st.columns([1, 2])

    with col1:
        level_filter = st.radio(
            "Filter Log Level:",
            options=["ALL", "INFO", "SUCCESS", "WARNING", "ERROR"],
            horizontal=True,
            index=0
        )

    with col2:
        search_query = st.text_input("Search Logs:", placeholder="e.g. JWT, sandbox, commit, pytest...")

    # Filter Logic
    filtered_logs = []
    for log in all_logs:
        lvl = log.get("level", "INFO").upper()
        msg = log.get("msg", "").lower()
        svc = log.get("service", "").lower()

        # Level match
        if level_filter != "ALL":
            if level_filter == "INFO" and lvl != "INFO":
                continue
            elif level_filter == "SUCCESS" and lvl not in ("SUCCESS", "PASS", "OK"):
                continue
            elif level_filter == "WARNING" and lvl not in ("WARN", "WARNING"):
                continue
            elif level_filter == "ERROR" and lvl not in ("ERROR", "FAIL", "CRITICAL"):
                continue

        # Search match
        if search_query:
            sq = search_query.lower()
            if sq not in msg and sq not in svc and sq not in lvl.lower():
                continue

        filtered_logs.append(log)

    st.markdown("<div style='margin-top: 1rem;'></div>", unsafe_allow_html=True)
    render_terminal(filtered_logs, height=520, title=f"Terminal Telemetry Log Stream ({len(filtered_logs)} matched)")
