"""Sandbox Page module for AgentCloud Streamlit Control Plane."""

import streamlit as st


def render_sandbox_page(client, backend_online: bool):
    """Render Sandbox architecture, container specs, active security controls, and available isolation tech."""
    st.markdown(
        """
        <div style="margin-bottom: 1rem;">
            <h2 style="font-size: 1.75rem; font-weight: 700; color: #F8FAFC; margin-bottom: 0.25rem;">
                🛡 Secure Docker Sandbox Environment
            </h2>
            <div style="font-size: 0.95rem; color: #94A3B8;">
                Isolated execution sandbox built on <code>services/docker-tester</code> with enforced resource limits, unprivileged container security, and workspace isolation.
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    sbx = client.sandbox_status()

    # Architecture Header Flow
    st.markdown(
        """
        <div class="stitch-panel">
            <div class="stitch-panel-title">
                <span>🏗</span> Sandbox Boundary Architecture
            </div>
            <div style="display: flex; justify-content: space-around; align-items: center; text-align: center; gap: 0.5rem; flex-wrap: wrap;">
                <div style="background: #0B0F17; border: 1px solid #334155; border-radius: 6px; padding: 0.6rem 1rem;">
                    <div style="font-weight: 700; color: #F8FAFC;">💻 Host System</div>
                    <div style="font-size: 0.7rem; color: #94A3B8;">OS Kernel & Docker Daemon</div>
                </div>
                <div style="font-size: 1.25rem; color: #6366F1;">➔</div>
                <div style="background: #0B0F17; border: 1px solid #334155; border-radius: 6px; padding: 0.6rem 1rem;">
                    <div style="font-weight: 700; color: #8B5CF6;">⚙ AgentCloud Backend</div>
                    <div style="font-size: 0.7rem; color: #94A3B8;">DockerSandboxProvider</div>
                </div>
                <div style="font-size: 1.25rem; color: #6366F1;">➔</div>
                <div style="background: #0B0F17; border: 2px solid #10B981; border-radius: 6px; padding: 0.6rem 1rem;">
                    <div style="font-weight: 700; color: #10B981;">🛡 Secure Sandbox Container</div>
                    <div style="font-size: 0.7rem; color: #94A3B8;">sbx-cnt-a91bc83f</div>
                </div>
                <div style="font-size: 1.25rem; color: #6366F1;">➔</div>
                <div style="background: #0B0F17; border: 1px solid #334155; border-radius: 6px; padding: 0.6rem 1rem;">
                    <div style="font-weight: 700; color: #38BDF8;">📂 /workspace Volume</div>
                    <div style="font-size: 0.7rem; color: #94A3B8;">Repo, Agent, Tests</div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    scol1, scol2 = st.columns([1, 1])

    with scol1:
        st.markdown(
            f"""
            <div class="stitch-panel">
                <div class="stitch-panel-title">
                    <span>📦</span> Active Container Specification
                </div>
                <table style="width: 100%; border-collapse: collapse; font-size: 0.85rem;">
                    <tr style="border-bottom: 1px solid #1E293B;">
                        <td style="padding: 0.45rem; color: #94A3B8;">Sandbox ID</td>
                        <td style="padding: 0.45rem; font-family: 'JetBrains Mono', monospace; color: #38BDF8;">{sbx.get('sandbox_id')}</td>
                    </tr>
                    <tr style="border-bottom: 1px solid #1E293B;">
                        <td style="padding: 0.45rem; color: #94A3B8;">Container ID</td>
                        <td style="padding: 0.45rem; font-family: 'JetBrains Mono', monospace;">{sbx.get('container_id')}</td>
                    </tr>
                    <tr style="border-bottom: 1px solid #1E293B;">
                        <td style="padding: 0.45rem; color: #94A3B8;">Base Image</td>
                        <td style="padding: 0.45rem; font-family: 'JetBrains Mono', monospace;">{sbx.get('image')}</td>
                    </tr>
                    <tr style="border-bottom: 1px solid #1E293B;">
                        <td style="padding: 0.45rem; color: #94A3B8;">CPU Limit</td>
                        <td style="padding: 0.45rem; font-family: 'JetBrains Mono', monospace;">{sbx.get('cpu_limit')}</td>
                    </tr>
                    <tr style="border-bottom: 1px solid #1E293B;">
                        <td style="padding: 0.45rem; color: #94A3B8;">Memory Limit</td>
                        <td style="padding: 0.45rem; font-family: 'JetBrains Mono', monospace;">{sbx.get('memory_limit')}</td>
                    </tr>
                    <tr style="border-bottom: 1px solid #1E293B;">
                        <td style="padding: 0.45rem; color: #94A3B8;">Network Policy</td>
                        <td style="padding: 0.45rem; font-family: 'JetBrains Mono', monospace; color: #F59E0B;">{sbx.get('network_policy')}</td>
                    </tr>
                    <tr style="border-bottom: 1px solid #1E293B;">
                        <td style="padding: 0.45rem; color: #94A3B8;">Execution Timeout</td>
                        <td style="padding: 0.45rem; font-family: 'JetBrains Mono', monospace;">{sbx.get('timeout')}</td>
                    </tr>
                    <tr style="border-bottom: 1px solid #1E293B;">
                        <td style="padding: 0.45rem; color: #94A3B8;">Container Status</td>
                        <td style="padding: 0.45rem; color: #10B981; font-weight: 700;">● {sbx.get('status')}</td>
                    </tr>
                    <tr>
                        <td style="padding: 0.45rem; color: #94A3B8;">Exit Code</td>
                        <td style="padding: 0.45rem; font-family: 'JetBrains Mono', monospace;">{sbx.get('exit_code')}</td>
                    </tr>
                </table>
            </div>
            """,
            unsafe_allow_html=True
        )

    with scol2:
        st.markdown(
            """
            <div class="stitch-panel">
                <div class="stitch-panel-title">
                    <span>🔒</span> Enforced Active Security Controls
                </div>
            """,
            unsafe_allow_html=True
        )

        sec_features = sbx.get("security_features", [])
        sec_items_html = []
        for feat in sec_features:
            name = feat.get("name")
            detail = feat.get("detail")
            sec_items_html.append(
                f"""
                <div style="display: flex; align-items: flex-start; gap: 0.5rem; margin-bottom: 0.6rem;">
                    <span style="color: #10B981; font-weight: 700;">✓</span>
                    <div>
                        <div style="font-weight: 600; color: #F8FAFC; font-size: 0.85rem;">{name}</div>
                        <div style="font-size: 0.75rem; color: #94A3B8;">{detail}</div>
                    </div>
                </div>
                """
            )

        st.markdown("".join(sec_items_html) + "</div>", unsafe_allow_html=True)

    # Available Isolation Tech Card (Not fake claims)
    st.markdown(
        """
        <div class="stitch-panel" style="margin-top: 1rem;">
            <div class="stitch-panel-title">
                <span>🔬</span> Available Isolation Technologies (Extensible Drivers)
            </div>
            <div style="font-size: 0.8rem; color: #94A3B8; margin-bottom: 0.75rem;">
                The AgentCloud Sandbox Architecture uses Docker Engine by default. The following microVM and kernel isolation runtimes are supported as plugin providers:
            </div>
            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1rem;">
                <div style="background: #06090E; border: 1px solid #1E293B; border-radius: 6px; padding: 0.75rem;">
                    <div style="font-weight: 600; color: #8B5CF6;">gVisor (runsc)</div>
                    <div style="font-size: 0.7rem; color: #64748B; margin-top: 0.2rem;">User-space kernel virtualization</div>
                </div>
                <div style="background: #06090E; border: 1px solid #1E293B; border-radius: 6px; padding: 0.75rem;">
                    <div style="font-weight: 600; color: #8B5CF6;">Firecracker MicroVM</div>
                    <div style="font-size: 0.7rem; color: #64748B; margin-top: 0.2rem;">Minimalist KVM hypervisor</div>
                </div>
                <div style="background: #06090E; border: 1px solid #1E293B; border-radius: 6px; padding: 0.75rem;">
                    <div style="font-weight: 600; color: #8B5CF6;">Kata Containers</div>
                    <div style="font-size: 0.7rem; color: #64748B; margin-top: 0.2rem;">Hardware-backed VM containers</div>
                </div>
                <div style="background: #06090E; border: 1px solid #1E293B; border-radius: 6px; padding: 0.75rem;">
                    <div style="font-weight: 600; color: #8B5CF6;">Wasmtime / WebAssembly</div>
                    <div style="font-size: 0.7rem; color: #64748B; margin-top: 0.2rem;">Lightweight binary sandbox</div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )
