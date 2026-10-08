"""Agent Execution Page module for AgentCloud Streamlit Control Plane."""

import streamlit as st
from components.execution_timeline import render_execution_timeline
from components.terminal import render_terminal


def render_agent_execution_page(client, backend_online: bool):
    """Render agent execution details, execution timeline, and live log telemetry."""
    st.markdown(
        """
        <div style="margin-bottom: 1rem;">
            <h2 style="font-size: 1.75rem; font-weight: 700; color: #F8FAFC; margin-bottom: 0.25rem;">
                🤖 Autonomous Agent Execution
            </h2>
            <div style="font-size: 0.95rem; color: #94A3B8;">
                Monitor the Phase 3 Remediation Agent as it analyzes AST structures, executes tool calls, modifies code, and verifies unit tests inside the sandbox.
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    agent_data = client.execution()

    # Agent Metrics Bar
    ecol1, ecol2, ecol3, ecol4 = st.columns(4)
    with ecol1:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-label">Execution ID</div>
                <div style="font-size: 1.1rem; font-weight: 700; color: #8B5CF6; font-family: 'JetBrains Mono', monospace;">
                    {agent_data.get('execution_id')}
                </div>
                <div style="font-size: 0.75rem; color: #94A3B8; margin-top: 0.2rem;">Agent: {agent_data.get('agent_id')}</div>
            </div>
            """,
            unsafe_allow_html=True
        )
    with ecol2:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-label">Total Duration</div>
                <div style="font-size: 1.25rem; font-weight: 700; color: #F8FAFC; font-family: 'JetBrains Mono', monospace;">
                    {agent_data.get('duration')}
                </div>
                <div style="font-size: 0.75rem; color: #94A3B8; margin-top: 0.2rem;">Started: {agent_data.get('start_time')}</div>
            </div>
            """,
            unsafe_allow_html=True
        )
    with ecol3:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-label">Files Modified</div>
                <div style="font-size: 1.25rem; font-weight: 700; color: #10B981; font-family: 'JetBrains Mono', monospace;">
                    {agent_data.get('files_modified')} files
                </div>
                <div style="font-size: 0.75rem; color: #94A3B8; margin-top: 0.2rem;">Analyzed: {agent_data.get('files_analyzed')}</div>
            </div>
            """,
            unsafe_allow_html=True
        )
    with ecol4:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-label">Test Verification</div>
                <div style="font-size: 1.1rem; font-weight: 700; color: #10B981; font-family: 'JetBrains Mono', monospace;">
                    {agent_data.get('test_status')}
                </div>
                <div style="font-size: 0.75rem; color: #94A3B8; margin-top: 0.2rem;">Commands: {agent_data.get('commands_executed')} tool calls</div>
            </div>
            """,
            unsafe_allow_html=True
        )

    st.markdown("<div style='margin-top: 1.25rem;'></div>", unsafe_allow_html=True)

    gcol1, gcol2 = st.columns([1, 1])

    with gcol1:
        render_execution_timeline(agent_data.get("timeline", []))

    with gcol2:
        logs = client.logs()
        render_terminal(logs, height=410, title="Agent Tool Call & Execution Audit Log")
