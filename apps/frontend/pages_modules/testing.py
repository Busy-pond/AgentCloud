"""Testing Page module for AgentCloud Streamlit Control Plane."""

import streamlit as st
import pandas as pd

try:
    import plotly.graph_objects as go
    HAS_PLOTLY = True
except ImportError:
    HAS_PLOTLY = False

from services.test_runner import run_project_tests
from components.charts import create_test_results_chart, create_historical_success_rate_chart


def render_testing_page(client, backend_online: bool):
    """Render testing dashboard, test suite breakdown table, Plotly test charts, and interactive test runner."""
    st.markdown(
        """
        <div style="margin-bottom: 1rem;">
            <h2 style="font-size: 1.75rem; font-weight: 700; color: #F8FAFC; margin-bottom: 0.25rem;">
                🧪 Automated Test Suite Telemetry
            </h2>
            <div style="font-size: 0.95rem; color: #94A3B8;">
                Real-time validation via pytest and <code>scripts/run_all_tests.sh</code> across backend, repository scanner, and Docker sandbox modules.
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    if "test_data" not in st.session_state:
        st.session_state.test_data = client.tests()

    tdata = st.session_state.test_data

    # Top KPI Row
    tcol1, tcol2, tcol3, tcol4, tcol5 = st.columns(5)
    with tcol1:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-label">Total Tests</div>
                <div style="font-size: 1.5rem; font-weight: 700; color: #F8FAFC; font-family: 'JetBrains Mono', monospace;">
                    {tdata.get('total', 42)}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )
    with tcol2:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-label">Passed</div>
                <div style="font-size: 1.5rem; font-weight: 700; color: #10B981; font-family: 'JetBrains Mono', monospace;">
                    {tdata.get('passed', 39)}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )
    with tcol3:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-label">Failed</div>
                <div style="font-size: 1.5rem; font-weight: 700; color: #EF4444; font-family: 'JetBrains Mono', monospace;">
                    {tdata.get('failed', 2)}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )
    with tcol4:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-label">Skipped</div>
                <div style="font-size: 1.5rem; font-weight: 700; color: #F59E0B; font-family: 'JetBrains Mono', monospace;">
                    {tdata.get('skipped', 1)}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )
    with tcol5:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-label">Success Rate</div>
                <div style="font-size: 1.5rem; font-weight: 700; color: #10B981; font-family: 'JetBrains Mono', monospace;">
                    {tdata.get('pass_rate', 92.8)}%
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

    st.markdown("<div style='margin-top: 1.25rem;'></div>", unsafe_allow_html=True)

    # Interactive Test Runner Trigger Bar
    acol1, acol2 = st.columns([3, 1])
    with acol1:
        st.markdown(
            """
            <div style="font-size: 0.85rem; color: #94A3B8; align-self: center;">
                ▶ Execute the monorepo test suite live (runs <code>pytest</code> directly against active code).
            </div>
            """,
            unsafe_allow_html=True
        )
    with acol2:
        if st.button("🧪 RUN ALL TESTS", use_container_width=True):
            with st.spinner("Executing monorepo pytest test runner..."):
                real_results = run_project_tests()
                st.session_state.test_data = real_results
                tdata = real_results
                st.toast(f"Test suite completed: {real_results['passed']}/{real_results['total']} passed!", icon="🧪")

    st.markdown("<div style='margin-top: 1rem;'></div>", unsafe_allow_html=True)

    # Test Suite Breakdown Table & Plotly Donut Chart
    scol1, scol2 = st.columns([3, 2])

    with scol1:
        st.markdown(
            """
            <div class="stitch-panel">
                <div class="stitch-panel-title">
                    <span>📊</span> Test Suite Breakdown Table
                </div>
            """,
            unsafe_allow_html=True
        )

        suites = tdata.get("suites", [])
        if suites:
            df_suites = pd.DataFrame(suites)
            st.dataframe(df_suites, use_container_width=True, hide_index=True)
        else:
            st.info("No detailed suite table data available.")

        st.markdown("</div>", unsafe_allow_html=True)

    with scol2:
        if HAS_PLOTLY:
            fig_donut = go.Figure(data=[go.Pie(
                labels=['Passed', 'Failed', 'Skipped'],
                values=[tdata.get('passed', 39), tdata.get('failed', 2), tdata.get('skipped', 1)],
                hole=.55,
                marker_colors=['#10B981', '#EF4444', '#F59E0B']
            )])
            fig_donut.update_layout(
                paper_bgcolor='#111827',
                plot_bgcolor='#111827',
                font=dict(color='#F8FAFC'),
                margin=dict(l=20, r=20, t=30, b=20),
                title=dict(text="Test Distribution", font=dict(size=14, color='#F8FAFC')),
                legend=dict(orientation="h", yanchor="bottom", y=-0.1, xanchor="center", x=0.5)
            )
            st.plotly_chart(fig_donut, use_container_width=True)
        else:
            st.info(f"Test Pass Rate: {tdata.get('pass_rate', 92.8)}% ({tdata.get('passed', 39)} Passed, {tdata.get('failed', 2)} Failed)")

    # Plotly Suite Breakdown + Pass Rate Charts
    c1, c2 = st.columns(2)
    with c1:
        ch1 = create_test_results_chart()
        if ch1:
            st.plotly_chart(ch1, use_container_width=True)
    with c2:
        ch2 = create_historical_success_rate_chart()
        if ch2:
            st.plotly_chart(ch2, use_container_width=True)

    # Terminal Log Output Section
    st.markdown(
        """
        <div class="stitch-panel">
            <div class="stitch-panel-title">
                <span>🖥</span> Raw Test Runner Output (<code>scripts/run_all_tests.sh</code>)
            </div>
            <div style="font-family: 'JetBrains Mono', monospace; font-size: 0.8rem; background: #06090E; padding: 1rem; border-radius: 6px; color: #34D399; max-height: 300px; overflow-y: auto;">
        """,
        unsafe_allow_html=True
    )

    st.text(tdata.get("terminal_output", "No log output available."))
    st.markdown("</div></div>", unsafe_allow_html=True)
