"""Architecture visualization component for AgentCloud control plane."""

import streamlit as st

def render_architecture_diagram():
    """Render interactive HTML/SVG architecture flow diagram matching AgentCloud system."""
    st.markdown(
        """
        <div style="background-color: #06090E; border: 1px solid #1E293B; border-radius: 8px; padding: 1.5rem; text-align: center;">
            <div style="font-weight: 700; color: #6366F1; font-size: 1.1rem; margin-bottom: 1.25rem;">
                🏛 AgentCloud Security & Execution Flow Architecture
            </div>

            <div style="display: flex; flex-direction: column; align-items: center; gap: 1rem; max-width: 900px; margin: 0 auto;">
                
                <!-- Row 1: External User & Streamlit UI -->
                <div style="display: flex; gap: 1.5rem; width: 100%; justify-content: center;">
                    <div style="background: #111827; border: 1px solid #6366F1; border-radius: 6px; padding: 0.75rem 1.5rem; min-width: 200px;">
                        <div style="font-weight: 700; color: #F8FAFC;">👤 Developer / Admin</div>
                        <div style="font-size: 0.75rem; color: #94A3B8;">Control Plane User</div>
                    </div>
                    <div style="font-size: 1.5rem; color: #6366F1; align-self: center;">➔</div>
                    <div style="background: #1E293B; border: 1px solid #8B5CF6; border-radius: 6px; padding: 0.75rem 1.5rem; min-width: 250px;">
                        <div style="font-weight: 700; color: #F8FAFC;">🖥 Streamlit Control Plane</div>
                        <div style="font-size: 0.75rem; color: #8B5CF6;">Visual Telemetry Dashboard</div>
                    </div>
                </div>

                <div style="font-size: 1.25rem; color: #475569;">↓ REST API / HTTP</div>

                <!-- Row 2: FastAPI Backend Core -->
                <div style="background: #111827; border: 1px dashed #6366F1; border-radius: 8px; padding: 1rem; width: 100%;">
                    <div style="font-weight: 700; color: #6366F1; font-size: 0.85rem; text-transform: uppercase; margin-bottom: 0.75rem;">
                        FastAPI Core Control Plane Backend (apps/backend)
                    </div>
                    <div style="display: flex; justify-content: space-around; gap: 1rem; flex-wrap: wrap;">
                        <div style="background: #161F30; border: 1px solid #334155; border-radius: 6px; padding: 0.6rem 1rem; flex: 1; min-width: 160px;">
                            <div style="font-weight: 600; color: #10B981; font-size: 0.85rem;">🔑 GitHub Auth</div>
                            <div style="font-size: 0.7rem; color: #94A3B8;">JWT & Installation Tokens</div>
                        </div>
                        <div style="background: #161F30; border: 1px solid #334155; border-radius: 6px; padding: 0.6rem 1rem; flex: 1; min-width: 160px;">
                            <div style="font-weight: 600; color: #38BDF8; font-size: 0.85rem;">🔍 Repo Scanner</div>
                            <div style="font-size: 0.7rem; color: #94A3B8;">AST Analysis & Security</div>
                        </div>
                        <div style="background: #161F30; border: 1px solid #334155; border-radius: 6px; padding: 0.6rem 1rem; flex: 1; min-width: 160px;">
                            <div style="font-weight: 600; color: #F59E0B; font-size: 0.85rem;">🤖 Remediation Agent</div>
                            <div style="font-size: 0.7rem; color: #94A3B8;">Autonomous Orchestrator</div>
                        </div>
                    </div>
                </div>

                <div style="font-size: 1.25rem; color: #475569;">↓ Docker SDK & IPC</div>

                <!-- Row 3: Docker Sandbox Execution -->
                <div style="background: #0F172A; border: 2px solid #10B981; border-radius: 8px; padding: 1rem; width: 100%; box-shadow: 0 0 15px rgba(16, 185, 129, 0.1);">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.75rem;">
                        <span style="font-weight: 700; color: #10B981; font-size: 0.9rem;">🛡 SECURE DOCKER SANDBOX (services/docker-tester)</span>
                        <span class="badge badge-real">ISOLATED CONTAINER</span>
                    </div>
                    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 0.75rem;">
                        <div style="background: #1E293B; padding: 0.5rem; border-radius: 4px; font-size: 0.75rem; text-align: left;">
                            <strong style="color: #F8FAFC;">🔒 Network:</strong> Restricted Bridge (enable_icc=false)
                        </div>
                        <div style="background: #1E293B; padding: 0.5rem; border-radius: 4px; font-size: 0.75rem; text-align: left;">
                            <strong style="color: #F8FAFC;">⚡ Limits:</strong> nano_cpus, mem_limit, pids_limit
                        </div>
                        <div style="background: #1E293B; padding: 0.5rem; border-radius: 4px; font-size: 0.75rem; text-align: left;">
                            <strong style="color: #F8FAFC;">📂 Filesystem:</strong> Host mount mapped to /workspace
                        </div>
                        <div style="background: #1E293B; padding: 0.5rem; border-radius: 4px; font-size: 0.75rem; text-align: left;">
                            <strong style="color: #F8FAFC;">🛡 Security:</strong> non-root, no docker.sock mount
                        </div>
                    </div>
                </div>

                <div style="font-size: 1.25rem; color: #475569;">↓ Signed Git Operations</div>

                <!-- Row 4: GitHub Origin -->
                <div style="background: #111827; border: 1px solid #1E293B; border-radius: 6px; padding: 0.75rem 1.5rem; width: 60%;">
                    <div style="font-weight: 700; color: #F8FAFC;">🐙 GitHub Origin Repository</div>
                    <div style="font-size: 0.75rem; color: #10B981;">Signed Commit & Branch Push via App Installation Token</div>
                </div>

            </div>
        </div>
        """,
        unsafe_allow_html=True
    )
