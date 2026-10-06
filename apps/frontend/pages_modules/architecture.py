"""Architecture Page module for AgentCloud Streamlit Control Plane."""

import streamlit as st
from components.architecture_diagram import render_architecture_diagram


def render_architecture_page(client, backend_online: bool):
    """Render system architecture visualizer and detailed component descriptions."""
    st.markdown(
        """
        <div style="margin-bottom: 1rem;">
            <h2 style="font-size: 1.75rem; font-weight: 700; color: #F8FAFC; margin-bottom: 0.25rem;">
                ⌘ AgentCloud System Architecture & Security Boundary
            </h2>
            <div style="font-size: 0.95rem; color: #94A3B8;">
                End-to-end breakdown of the AgentCloud monorepo architecture, microservices, and security boundaries.
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    # Architectural Flow Diagram Component
    render_architecture_diagram()

    st.markdown("<div style='margin-top: 1.5rem;'></div>", unsafe_allow_html=True)
    st.markdown("<h3 style='color: #F8FAFC; margin-bottom: 0.75rem;'>System Components & Service Responsibilities</h3>", unsafe_allow_html=True)

    # Component Detail Cards Grid
    ccol1, ccol2 = st.columns(2)

    with ccol1:
        st.markdown(
            """
            <div class="stitch-panel">
                <div class="stitch-panel-title">
                    <span style="color: #6366F1;">🖥</span> Streamlit Telemetry Control Plane (<code>apps/frontend</code>)
                </div>
                <div style="font-size: 0.85rem; color: #CBD5E1; line-height: 1.6;">
                    Serves as the visual command center and telemetry monitoring UI.
                    Communicates with the FastAPI backend via REST API endpoints while maintaining a fallback demo mode for presentation resilience.
                </div>
            </div>

            <div class="stitch-panel">
                <div class="stitch-panel-title">
                    <span style="color: #10B981;">🔑</span> GitHub App Auth & JWT Engine (<code>apps/backend/github_auth.py</code>)
                </div>
                <div style="font-size: 0.85rem; color: #CBD5E1; line-height: 1.6;">
                    Generates cryptographically signed RS256 JWT tokens using the GitHub App RSA Private Key. Exchanges JWTs for short-lived 60-minute installation access tokens.
                </div>
            </div>

            <div class="stitch-panel">
                <div class="stitch-panel-title">
                    <span style="color: #38BDF8;">🔍</span> Repo Scanner & AST Analyzer (<code>services/repo-scanner</code>)
                </div>
                <div style="font-size: 0.85rem; color: #CBD5E1; line-height: 1.6;">
                    Parses target Python codebases into AST syntax trees, identifies web frameworks (FastAPI/Flask/Django), detects entrypoints, and generates readiness reports for remediation.
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

    with ccol2:
        st.markdown(
            """
            <div class="stitch-panel">
                <div class="stitch-panel-title">
                    <span style="color: #F59E0B;">⚙</span> FastAPI Orchestration Core (<code>apps/backend/main.py</code>)
                </div>
                <div style="font-size: 0.85rem; color: #CBD5E1; line-height: 1.6;">
                    Central REST API control service. Manages GitHub sessions, triggers asynchronous deployment tasks, exposes sandbox snapshot REST/SSE routes, and handles remediation jobs.
                </div>
            </div>

            <div class="stitch-panel">
                <div class="stitch-panel-title">
                    <span style="color: #8B5CF6;">🛡</span> Docker Sandbox Provider (<code>services/docker-tester</code>)
                </div>
                <div style="font-size: 0.85rem; color: #CBD5E1; line-height: 1.6;">
                    Concrete Docker-based sandbox provider enforcing non-root container execution, restricted bridge networking (ICC disabled), nano_cpus, memory & pids limits, and process timeouts.
                </div>
            </div>

            <div class="stitch-panel">
                <div class="stitch-panel-title">
                    <span style="color: #34D399;">⎇</span> Signed Git Committer & Origin Pusher
                </div>
                <div style="font-size: 0.85rem; color: #CBD5E1; line-height: 1.6;">
                    Creates signed git commits inside the validated workspace and pushes approved fixes directly back to GitHub origin branches using the GitHub App Installation Token.
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )
