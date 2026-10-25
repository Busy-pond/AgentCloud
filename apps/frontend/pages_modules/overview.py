"""Overview Page module for AgentCloud Streamlit Control Plane."""

import streamlit as st
import time

from components.metric_card import render_metric_card
from components.workflow_pipeline import render_workflow_pipeline
from components.execution_timeline import render_execution_timeline
from components.terminal import render_terminal
from components.metric_card import render_metric_card
from components.workflow_pipeline import render_workflow_pipeline
from components.execution_timeline import render_execution_timeline
from components.terminal import render_terminal


def render_overview_page(client, backend_online: bool):
    """Render the Overview page with description, hero pipeline, KPI cards, and demo workflow trigger."""
    st.markdown(
        """
        <div style="margin-bottom: 1rem;">
            <h2 style="font-size: 1.75rem; font-weight: 700; color: #F8FAFC; margin-bottom: 0.25rem;">
                AgentCloud Overview
            </h2>
            <div style="font-size: 0.95rem; color: #94A3B8; line-height: 1.5;">
                AgentCloud authenticates with GitHub using a GitHub App, securely accesses repositories,
                executes AI-generated code inside an isolated sandbox, validates changes through automated tests,
                and pushes approved changes back to GitHub.
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown("<hr style='border: 0; border-top: 1px solid #1E293B; margin: 1.5rem 0;'>", unsafe_allow_html=True)

    # KPI Cards Section
    kpis = client.metrics()

    kcol1, kcol2, kcol3, kcol4 = st.columns(4)
    with kcol1:
        render_metric_card("Total Execution Time", kpis.get("execution_time", "N/A"), kpis.get("execution_time_trend", ""), is_up_good=False)
    with kcol2:
        render_metric_card("Tests Passed", kpis.get("test_pass_rate", "N/A"), kpis.get("test_pass_trend", ""), is_up_good=True)
    with kcol3:
        render_metric_card("Files Modified", str(kpis.get("files_modified", 0)), kpis.get("files_modified_trend", ""), is_up_good=True)
    with kcol4:
        render_metric_card("Git Push Status", kpis.get("git_push_status", "N/A"), "SUCCESS", is_up_good=True)

    st.markdown("<div style='margin-top: 1.5rem;'></div>", unsafe_allow_html=True)

    # Lower Grid: Timeline + Live Logs
    lcol1, lcol2 = st.columns([1, 1])

    with lcol1:
        agent_exec = client.execution()
        render_execution_timeline(agent_exec.get("timeline", []))

    with lcol2:
        logs = client.logs()
        render_terminal(logs, height=340, title="Live Execution Logs")
