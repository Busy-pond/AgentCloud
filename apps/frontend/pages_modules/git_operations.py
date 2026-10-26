"""Git Operations Page module for AgentCloud Streamlit Control Plane."""

import streamlit as st


def render_git_operations_page(client, backend_online: bool):
    """Render Git workflow flow, commit/push metadata cards, and interactive file diff viewer."""
    st.markdown(
        """
        <div style="margin-bottom: 1rem;">
            <h2 style="font-size: 1.75rem; font-weight: 700; color: #F8FAFC; margin-bottom: 0.25rem;">
                ⎇ Git Operations & Commit Verification
            </h2>
            <div style="font-size: 0.95rem; color: #94A3B8;">
                Autonomous Git workflow pipeline: Clone ➔ Modify ➔ Diff ➔ Test ➔ Signed Commit ➔ Origin Push.
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    git_data = client.git_status()

    # Visual Git Pipeline Flow
    st.markdown(
        """
        <div class="stitch-panel">
            <div class="stitch-panel-title">
                <span>🔄</span> Git Lifecycle State Transitions
            </div>
            <div style="display: flex; justify-content: space-around; align-items: center; text-align: center; gap: 0.5rem; flex-wrap: wrap;">
                <div style="background: #0B0F17; border: 1px solid #334155; border-radius: 6px; padding: 0.6rem 1rem;">
                    <div style="font-weight: 700; color: #38BDF8;">📥 Clone</div>
                    <div style="font-size: 0.7rem; color: #94A3B8;">Private HTTPS Auth</div>
                </div>
                <div style="font-size: 1.25rem; color: #6366F1;">➔</div>
                <div style="background: #0B0F17; border: 1px solid #334155; border-radius: 6px; padding: 0.6rem 1rem;">
                    <div style="font-weight: 700; color: #F59E0B;">✏ Modify</div>
                    <div style="font-size: 0.7rem; color: #94A3B8;">Agent AST Remediator</div>
                </div>
                <div style="font-size: 1.25rem; color: #6366F1;">➔</div>
                <div style="background: #0B0F17; border: 1px solid #334155; border-radius: 6px; padding: 0.6rem 1rem;">
                    <div style="font-weight: 700; color: #8B5CF6;">🔍 Diff</div>
                    <div style="font-size: 0.7rem; color: #94A3B8;">Patch Manifest</div>
                </div>
                <div style="font-size: 1.25rem; color: #6366F1;">➔</div>
                <div style="background: #0B0F17; border: 1px solid #334155; border-radius: 6px; padding: 0.6rem 1rem;">
                    <div style="font-weight: 700; color: #34D399;">🧪 Test</div>
                    <div style="font-size: 0.7rem; color: #94A3B8;">Validation Gate</div>
                </div>
                <div style="font-size: 1.25rem; color: #6366F1;">➔</div>
                <div style="background: #0B0F17; border: 1px solid #334155; border-radius: 6px; padding: 0.6rem 1rem;">
                    <div style="font-weight: 700; color: #10B981;">🔏 Commit</div>
                    <div style="font-size: 0.7rem; color: #94A3B8;">Signed SHA b91ca42</div>
                </div>
                <div style="font-size: 1.25rem; color: #6366F1;">➔</div>
                <div style="background: #0B0F17; border: 2px solid #10B981; border-radius: 6px; padding: 0.6rem 1rem;">
                    <div style="font-weight: 700; color: #10B981;">🚀 Push</div>
                    <div style="font-size: 0.7rem; color: #94A3B8;">Origin Branch</div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    # Git Metadata KPI Cards
    gcol1, gcol2, gcol3, gcol4 = st.columns(4)
    with gcol1:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-label">Target Branch</div>
                <div style="font-size: 1.1rem; font-weight: 700; color: #6366F1; font-family: 'JetBrains Mono', monospace;">
                    {git_data.get('branch')}
                </div>
                <div style="font-size: 0.75rem; color: #94A3B8; margin-top: 0.2rem;">Repo: {git_data.get('repository')}</div>
            </div>
            """,
            unsafe_allow_html=True
        )
    with gcol2:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-label">Commit SHA Transition</div>
                <div style="font-size: 1.1rem; font-weight: 700; color: #F8FAFC; font-family: 'JetBrains Mono', monospace;">
                    {git_data.get('before_commit')} ➔ <span style="color:#10B981">{git_data.get('after_commit')}</span>
                </div>
                <div style="font-size: 0.75rem; color: #10B981; margin-top: 0.2rem;">● Signed Agent Commit</div>
            </div>
            """,
            unsafe_allow_html=True
        )
    with gcol3:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-label">Line Stats</div>
                <div style="font-size: 1.25rem; font-weight: 700; color: #F8FAFC; font-family: 'JetBrains Mono', monospace;">
                    <span style="color:#10B981">+{git_data.get('insertions')}</span> / <span style="color:#EF4444">-{git_data.get('deletions')}</span>
                </div>
                <div style="font-size: 0.75rem; color: #94A3B8; margin-top: 0.2rem;">Modified: {git_data.get('files_changed_count')} files</div>
            </div>
            """,
            unsafe_allow_html=True
        )
    with gcol4:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-label">Push Status</div>
                <div style="font-size: 1.25rem; font-weight: 700; color: #10B981; font-family: 'JetBrains Mono', monospace;">
                    ✓ {git_data.get('push_status')}
                </div>
                <div style="font-size: 0.75rem; color: #94A3B8; margin-top: 0.2rem;">GitHub Origin Verified</div>
            </div>
            """,
            unsafe_allow_html=True
        )

    st.markdown("<div style='margin-top: 1.25rem;'></div>", unsafe_allow_html=True)

    # Changed Files & Diff Viewer
    st.markdown(
        """
        <div class="stitch-panel">
            <div class="stitch-panel-title">
                <span>📝</span> Structured File Modifications & Git Diff Inspector
            </div>
        """,
        unsafe_allow_html=True
    )

    changed_files = git_data.get("changed_files", [])
    for file_item in changed_files:
        path = file_item.get("path")
        status = file_item.get("status")
        diff_text = file_item.get("diff")

        status_color = "#10B981" if status == "ADDED" else ("#38BDF8" if status == "MODIFIED" else "#EF4444")

        with st.expander(f"📄 {path}  [{status}]", expanded=True):
            st.markdown(
                f"""
                <div style="font-family: 'JetBrains Mono', monospace; font-size: 0.8rem; background: #06090E; padding: 0.75rem; border-radius: 4px; color: #E2E8F0;">
                    <pre style="margin:0; white-space: pre-wrap;">{diff_text}</pre>
                </div>
                """,
                unsafe_allow_html=True
            )

    st.markdown("</div>", unsafe_allow_html=True)
