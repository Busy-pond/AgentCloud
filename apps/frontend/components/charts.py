"""Plotly dark-themed charts for AgentCloud control plane with fallback."""

import streamlit as st

try:
    import plotly.graph_objects as go
    HAS_PLOTLY = True
except ImportError:
    HAS_PLOTLY = False


# Dark Stitch layout defaults
STITCH_LAYOUT = dict(
    paper_bgcolor='#111827',
    plot_bgcolor='#0B0F17',
    font=dict(color='#F8FAFC', family='Inter, sans-serif'),
    margin=dict(l=40, r=30, t=40, b=40),
    xaxis=dict(gridcolor='#1E293B', zerolinecolor='#1E293B'),
    yaxis=dict(gridcolor='#1E293B', zerolinecolor='#1E293B'),
)


def create_execution_time_chart():
    """Line chart showing execution time over recent runs."""
    if not HAS_PLOTLY:
        return None
    runs = [f"Run #{i}" for i in range(1, 11)]
    times = [48.2, 45.1, 41.0, 39.5, 42.1, 38.0, 36.4, 37.8, 35.2, 37.2]

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=runs, y=times,
        mode='lines+markers',
        line=dict(color='#6366F1', width=3),
        marker=dict(size=8, color='#8B5CF6'),
        name='Duration (sec)'
    ))

    fig.update_layout(
        **STITCH_LAYOUT,
        title=dict(text="Total Execution Time per Run (sec)", font=dict(size=14, color='#F8FAFC')),
    )
    return fig


def create_sandbox_startup_chart():
    """Bar chart showing sandbox creation latency across runs."""
    if not HAS_PLOTLY:
        return None
    runs = [f"Run #{i}" for i in range(1, 11)]
    latencies = [1200, 950, 840, 790, 710, 690, 720, 650, 640, 680]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=runs, y=latencies,
        marker_color='#10B981',
        name='Startup Time (ms)'
    ))

    fig.update_layout(
        **STITCH_LAYOUT,
        title=dict(text="Sandbox Container Provisioning Latency (ms)", font=dict(size=14, color='#F8FAFC')),
    )
    return fig


def create_test_results_chart():
    """Stacked bar chart showing test pass/fail counts."""
    if not HAS_PLOTLY:
        return None
    runs = [f"Run #{i}" for i in range(1, 7)]
    passed = [35, 36, 38, 38, 39, 39]
    failed = [7, 6, 4, 4, 3, 2]
    skipped = [0, 0, 0, 0, 0, 1]

    fig = go.Figure()
    fig.add_trace(go.Bar(name='Passed', x=runs, y=passed, marker_color='#10B981'))
    fig.add_trace(go.Bar(name='Failed', x=runs, y=failed, marker_color='#EF4444'))
    fig.add_trace(go.Bar(name='Skipped', x=runs, y=skipped, marker_color='#F59E0B'))

    fig.update_layout(
        **STITCH_LAYOUT,
        barmode='stack',
        title=dict(text="Test Suite Results (Passed vs Failed)", font=dict(size=14, color='#F8FAFC')),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    return fig


def create_component_execution_chart():
    """Horizontal bar chart showing component breakdown duration."""
    if not HAS_PLOTLY:
        return None
    components = ['Auth & JWT', 'Token Gen', 'Repo Clone', 'Sandbox Setup', 'Agent AST', 'Pytest Suite', 'Git Commit/Push']
    durations = [0.18, 0.04, 1.40, 0.68, 12.80, 18.40, 1.01]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        y=components, x=durations,
        orientation='h',
        marker=dict(
            color=durations,
            colorscale=[[0, '#6366F1'], [1, '#8B5CF6']],
        )
    ))

    fig.update_layout(
        **STITCH_LAYOUT,
        title=dict(text="Latency Breakdown by Pipeline Component (sec)", font=dict(size=14, color='#F8FAFC')),
    )
    return fig


def create_resource_usage_chart():
    """Multi-series line chart for CPU, Memory inside Sandbox."""
    if not HAS_PLOTLY:
        return None
    time_series = [f"{i*2}s" for i in range(15)]
    cpu = [5, 12, 45, 88, 92, 75, 40, 35, 90, 85, 60, 20, 10, 5, 2]
    mem = [150, 180, 250, 380, 420, 450, 480, 510, 530, 540, 520, 480, 450, 440, 430]

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=time_series, y=cpu, mode='lines', name='CPU %', line=dict(color='#38BDF8', width=2)))
    fig.add_trace(go.Scatter(x=time_series, y=mem, mode='lines', name='Memory (MB)', line=dict(color='#8B5CF6', width=2), yaxis='y2'))

    layout = dict(STITCH_LAYOUT)
    layout['yaxis2'] = dict(gridcolor='#1E293B', overlaying='y', side='right', title='Memory (MB)')
    layout['title'] = dict(text="Real-Time Sandbox Resource Telemetry (CPU % vs Memory MB)", font=dict(size=14, color='#F8FAFC'))
    layout['legend'] = dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    
    fig.update_layout(**layout)
    return fig


def create_historical_success_rate_chart():
    """Line chart showing historical run success rate percentage."""
    if not HAS_PLOTLY:
        return None
    runs = [f"Day {i}" for i in range(1, 15)]
    success_rate = [82, 85, 84, 88, 90, 89, 91, 93, 92, 95, 94, 96, 95, 98]

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=runs, y=success_rate,
        mode='lines+markers',
        line=dict(color='#10B981', width=3),
        marker=dict(size=7, color='#34D399'),
        name='Success Rate %'
    ))

    fig.update_layout(
        **STITCH_LAYOUT,
        title=dict(text="Historical Workflow Pass Rate (%)", font=dict(size=14, color='#F8FAFC')),
        yaxis=dict(range=[70, 100], gridcolor='#1E293B')
    )
    return fig
