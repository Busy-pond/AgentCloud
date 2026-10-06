"""Overview Page module for AgentCloud Streamlit Control Plane."""

import streamlit as st
import time

from components.metric_card import render_metric_card
from components.workflow_pipeline import render_workflow_pipeline
from components.execution_timeline import render_execution_timeline
from components.terminal import render_terminal
from data.mock_data import (
    get_demo_pipeline_stages,
    get_demo_kpis,
    get_demo_agent_execution,
    get_demo_logs,
)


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

    # State initialization for pipeline demo
    if "pipeline_stages" not in st.session_state:
        st.session_state.pipeline_stages = get_demo_pipeline_stages()

    if "is_demo_running" not in st.session_state:
        st.session_state.is_demo_running = False

    # Top Hero Pipeline
    render_workflow_pipeline(st.session_state.pipeline_stages)

    # Demo Workflow Trigger Banner & Action
    st.markdown("<div style='margin-top: 1rem;'></div>", unsafe_allow_html=True)
    bcol1, bcol2 = st.columns([3, 1])

    with bcol1:
        st.markdown(
            """
            <div style="font-size: 0.85rem; color: #94A3B8; align-self: center;">
                💡 Click below to trigger the 10-stage autonomous development execution pipeline live.
            </div>
            """,
            unsafe_allow_html=True
        )

    with bcol2:
        if st.button("▶ RUN DEMO WORKFLOW", use_container_width=True):
            st.session_state.is_demo_running = True
            stages = get_demo_pipeline_stages()

            # Progress simulation loop
            progress_bar = st.progress(0, text="Initializing workflow...")
            for idx, stage in enumerate(stages):
                # Set previous as success
                if idx > 0:
                    stages[idx-1]["status"] = "SUCCESS"
                stages[idx]["status"] = "RUNNING"
                st.session_state.pipeline_stages = stages
                progress_bar.progress(int((idx + 1) * 10), text=f"Executing stage {stage['id']}: {stage['name']}...")
                time.sleep(0.4)

            # Mark all success
            for stage in stages:
                stage["status"] = "SUCCESS"
            st.session_state.pipeline_stages = stages
            st.session_state.is_demo_running = False
            st.toast("✅ Autonomous Workflow Completed Successfully!", icon="🚀")

    st.markdown("<hr style='border: 0; border-top: 1px solid #1E293B; margin: 1.5rem 0;'>", unsafe_allow_html=True)

    # KPI Cards Section
    kpis = client.metrics()

    kcol1, kcol2, kcol3, kcol4 = st.columns(4)
    with kcol1:
        render_metric_card("Total Execution Time", kpis["execution_time"], kpis["execution_time_trend"], is_up_good=False)
    with kcol2:
        render_metric_card("Tests Passed", kpis["test_pass_rate"], kpis["test_pass_trend"], is_up_good=True)
    with kcol3:
        render_metric_card("Files Modified", str(kpis["files_modified"]), kpis["files_modified_trend"], is_up_good=True)
    with kcol4:
        render_metric_card("Git Push Status", kpis["git_push_status"], "SUCCESS", is_up_good=True)

    st.markdown("<div style='margin-top: 1.5rem;'></div>", unsafe_allow_html=True)

    # Lower Grid: Timeline + Live Logs
    lcol1, lcol2 = st.columns([1, 1])

    with lcol1:
        agent_exec = client.execution()
        render_execution_timeline(agent_exec.get("timeline", []))

    with lcol2:
        logs = client.logs()
        render_terminal(logs, height=340, title="Live Execution Logs")
