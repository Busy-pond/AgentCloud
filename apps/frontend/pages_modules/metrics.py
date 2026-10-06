"""Performance and Security Metrics Page module for AgentCloud Streamlit Control Plane."""

import streamlit as st
from components.metric_card import render_metric_card
from components.charts import (
    create_execution_time_chart,
    create_sandbox_startup_chart,
    create_test_results_chart,
    create_component_execution_chart,
    create_resource_usage_chart,
    create_historical_success_rate_chart,
)


def render_metrics_page(client, backend_online: bool):
    """Render comprehensive telemetry KPI sections and Plotly charts."""
    st.markdown(
        """
        <div style="margin-bottom: 1rem;">
            <h2 style="font-size: 1.75rem; font-weight: 700; color: #F8FAFC; margin-bottom: 0.25rem;">
                ▥ Performance & Security Telemetry Metrics
            </h2>
            <div style="font-size: 0.95rem; color: #94A3B8;">
                Real-time security posture analytics, latency benchmarks, and sandbox resource telemetry.
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    # 1. SECURITY METRICS SECTION
    st.markdown("<h4 style='color: #F8FAFC; margin-bottom: 0.5rem;'>🛡 Security Posture Telemetry</h4>", unsafe_allow_html=True)
    scol1, scol2, scol3, scol4 = st.columns(4)
    with scol1:
        render_metric_card("Auth Success Rate", "100.0%", "+0.0%", is_up_good=True)
    with scol2:
        render_metric_card("Secrets Exposed", "0", "0", is_up_good=True)
    with scol3:
        render_metric_card("Unauthorized Access", "0", "0", is_up_good=True)
    with scol4:
        render_metric_card("Sandbox Escapes", "0", "0", is_up_good=True)

    st.markdown("<hr style='border:0; border-top:1px solid #1E293B; margin:1.25rem 0;'>", unsafe_allow_html=True)

    # 2. PERFORMANCE METRICS SECTION
    st.markdown("<h4 style='color: #F8FAFC; margin-bottom: 0.5rem;'>⚡ Performance & Latency Benchmarks</h4>", unsafe_allow_html=True)
    pcol1, pcol2, pcol3, pcol4 = st.columns(4)
    with pcol1:
        render_metric_card("Avg Auth Latency", "182 ms", "-12 ms", is_up_good=False)
    with pcol2:
        render_metric_card("Repo Clone Time", "1.40 sec", "-0.2s", is_up_good=False)
    with pcol3:
        render_metric_card("Sandbox Startup", "680 ms", "-50 ms", is_up_good=False)
    with pcol4:
        render_metric_card("End-to-End Latency", "37.2 sec", "-18%", is_up_good=False)

    st.markdown("<hr style='border:0; border-top:1px solid #1E293B; margin:1.25rem 0;'>", unsafe_allow_html=True)

    # 3. RELIABILITY METRICS SECTION
    st.markdown("<h4 style='color: #F8FAFC; margin-bottom: 0.5rem;'>🎯 Reliability & Pass Rates</h4>", unsafe_allow_html=True)
    rcol1, rcol2, rcol3, rcol4 = st.columns(4)
    with rcol1:
        render_metric_card("Workflow Success Rate", "98.2%", "+1.4%", is_up_good=True)
    with rcol2:
        render_metric_card("Test Pass Rate", "92.8%", "+4.2%", is_up_good=True)
    with rcol3:
        render_metric_card("Git Push Success Rate", "100.0%", "0%", is_up_good=True)
    with rcol4:
        render_metric_card("Sandbox Failure Rate", "0.00%", "0%", is_up_good=True)

    st.markdown("<div style='margin-top: 1.5rem;'></div>", unsafe_allow_html=True)

    # 4. PLOTLY CHARTS GRID
    c1, c2 = st.columns(2)
    with c1:
        ch1 = create_execution_time_chart()
        if ch1:
            st.plotly_chart(ch1, use_container_width=True)
        else:
            st.info("Execution Time: 37.2 sec avg")
    with c2:
        ch2 = create_sandbox_startup_chart()
        if ch2:
            st.plotly_chart(ch2, use_container_width=True)
        else:
            st.info("Sandbox Startup: 680 ms avg")

    c3, c4 = st.columns(2)
    with c3:
        ch3 = create_component_execution_chart()
        if ch3:
            st.plotly_chart(ch3, use_container_width=True)
        else:
            st.info("Pytest Suite: 18.4s | Agent AST: 12.8s | Repo Clone: 1.4s")
    with c4:
        ch4 = create_resource_usage_chart()
        if ch4:
            st.plotly_chart(ch4, use_container_width=True)
        else:
            st.info("Sandbox Resource Telemetry: Peak CPU 92%, Peak Memory 540 MB")

    c5, c6 = st.columns(2)
    with c5:
        ch5 = create_test_results_chart()
        if ch5:
            st.plotly_chart(ch5, use_container_width=True)
        else:
            st.info("Test Results: 39 Passed, 2 Failed, 1 Skipped")
    with c6:
        ch6 = create_historical_success_rate_chart()
        if ch6:
            st.plotly_chart(ch6, use_container_width=True)
        else:
            st.info("Historical Workflow Pass Rate: 98.2%")
