"""Top header component for AgentCloud control plane."""

import streamlit as st


def render_header(backend_online: bool = False):
    """Render top header bar with title, data mode indicator, presentation mode toggle, and system status."""
    col1, col2 = st.columns([3, 2])

    with col1:
        st.markdown(
            """
            <div style="font-size: 1.25rem; font-weight: 700; color: #F8FAFC; display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.5rem;">
                <span style="color: #6366F1;">◉</span> AgentCloud Telemetry & Control Plane
            </div>
            """,
            unsafe_allow_html=True
        )

    with col2:
        hcol1, hcol2 = st.columns([1, 1])

        with hcol1:
            # Data Mode Indicator Badge
            if backend_online:
                st.markdown(
                    '<div style="text-align: right;"><span class="badge badge-real">🟢 LIVE BACKEND DATA</span></div>',
                    unsafe_allow_html=True
                )
            else:
                st.markdown(
                    '<div style="text-align: right;"><span class="badge badge-demo">🟡 DEMO DATA MODE</span></div>',
                    unsafe_allow_html=True
                )

        with hcol2:
            # Presentation Mode Toggle
            if "presentation_mode" not in st.session_state:
                st.session_state.presentation_mode = False

            presentation = st.toggle("Presentation Mode", key="toggle_presentation")
            st.session_state.presentation_mode = presentation

    st.markdown("<hr style='border: 0; border-top: 1px solid #1E293B; margin: 0.5rem 0 1.25rem 0;'>", unsafe_allow_html=True)
