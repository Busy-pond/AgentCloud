"""Sidebar navigation component matching Stitch design system."""

import streamlit as st


PAGES = [
    ("overview", "⌂", "Overview"),
    ("github_auth", "◈", "GitHub Authentication"),
    ("repository", "▣", "Repository"),
    ("deployments", "🚀", "Deployments"),
    ("sandbox", "🛡", "Sandbox"),
    ("agent_execution", "🤖", "Agent Execution"),
    ("testing", "🧪", "Testing"),
    ("git_ops", "⎇", "Git Operations"),
    ("metrics", "▥", "Metrics"),
    ("execution_logs", "▤", "Execution Logs"),
    ("architecture", "⌘", "Architecture"),
]


def render_sidebar(backend_online: bool = False, sandbox_active: bool = True, github_connected: bool = False):
    """Render the Stitch sidebar with brand header, navigation radio, and system status."""
    with st.sidebar:
        # Brand Header
        st.markdown(
            """
            <div style="padding-bottom: 1.25rem; border-bottom: 1px solid #1E293B; margin-bottom: 1rem;">
                <div style="font-size: 1.25rem; font-weight: 700; color: #F8FAFC; display: flex; align-items: center; gap: 0.5rem;">
                    <span style="color: #6366F1;">◉</span> AgentCloud
                </div>
                <div style="font-size: 0.75rem; color: #94A3B8; font-weight: 500; margin-top: 0.2rem;">
                    Secure GitHub Agent Platform
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

        # Navigation
        if "current_page" not in st.session_state:
            st.session_state.current_page = "overview"

        # Determine visible pages based on progressive disclosure
        visible_pages = [PAGES[0], PAGES[1]] # Overview, GitHub Auth
        
        if github_connected:
            visible_pages.append(PAGES[2]) # Repository
            
        if st.session_state.get("current_repository"):
            visible_pages.extend(PAGES[3:]) # Operational pages

        page_keys = [p[0] for p in visible_pages]
        page_labels = [f"{p[1]}  {p[2]}" for p in visible_pages]

        try:
            default_index = page_keys.index(st.session_state.current_page)
        except ValueError:
            default_index = 0

        selected_label = st.radio(
            "NAVIGATION",
            options=page_labels,
            index=default_index,
            key="nav_radio",
            label_visibility="visible"
        )

        selected_key = page_keys[page_labels.index(selected_label)]
        st.session_state.current_page = selected_key

        # System Status Box at Bottom — all states driven by real connection checks
        github_dot  = "dot-green"  if github_connected  else "dot-amber"
        github_text = "Connected"  if github_connected  else "Not Connected"

        backend_dot  = "dot-green" if backend_online  else "dot-amber"
        backend_text = "Running"   if backend_online  else "Demo Mode"

        sandbox_dot  = "dot-green" if sandbox_active  else "dot-amber"
        sandbox_text = "Ready"     if sandbox_active  else "Standby"

        # Overall health: all three must be green
        all_ok       = github_connected and backend_online
        overall_dot  = "dot-green" if all_ok else ("dot-amber" if (github_connected or backend_online) else "dot-red")
        overall_text = "Healthy"   if all_ok else ("Partial"   if (github_connected or backend_online) else "Degraded")

        st.markdown(
            f"""
            <div class="sidebar-status-box">
                <div style="font-weight: 700; color: #94A3B8; margin-bottom: 0.6rem; letter-spacing: 0.05em;">SYSTEM STATUS</div>
                <div class="sidebar-status-item">
                    <span style="color: #CBD5E1;">GitHub App</span>
                    <span><span class="status-dot {github_dot}"></span> {github_text}</span>
                </div>
                <div class="sidebar-status-item">
                    <span style="color: #CBD5E1;">Backend API</span>
                    <span><span class="status-dot {backend_dot}"></span> {backend_text}</span>
                </div>
                <div class="sidebar-status-item">
                    <span style="color: #CBD5E1;">Sandbox</span>
                    <span><span class="status-dot {sandbox_dot}"></span> {sandbox_text}</span>
                </div>
                <div style="border-top: 1px solid #1E293B; margin-top: 0.5rem; padding-top: 0.5rem;" class="sidebar-status-item">
                    <span style="font-weight: 600; color: #F8FAFC;">Overall Status</span>
                    <span style="font-weight: 600;"><span class="status-dot {overall_dot}"></span> {overall_text}</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )
