"""Deployments: the user's list, and a live detail view for one deployment."""

import html
from datetime import datetime

import streamlit as st

from services.backend_client import BackendClient, BackendError

PIPELINE = [
    "REPOSITORIES_UPLOADED", "CLONING", "SCANNING", "CONFIGURATION_READY", "REMEDIATING",
    "AWAITING_APPROVAL", "AWAITING_SECRETS", "BUILDING", "TESTING", "PASSED", "DEPLOYING", "RUNNING",
]
IN_FLIGHT = {"REPOSITORIES_UPLOADED", "CLONING", "SCANNING", "CONFIGURATION_READY", "REMEDIATING", "BUILDING", "TESTING", "PASSED", "DEPLOYING"}
STATE_COLORS = {
    "RUNNING": "#10B981", "PASSED": "#10B981",
    "FAILED": "#EF4444", "ERROR": "#EF4444",
    "AWAITING_APPROVAL": "#F59E0B", "AWAITING_SECRETS": "#F59E0B",
    "STOPPED": "#94A3B8",
}


def state_badge(state: str) -> str:
    color = STATE_COLORS.get(state, "#38BDF8")
    label = html.escape(state.replace("_", " ").title())
    return (
        f"<span style='background:{color}22;border:1px solid {color};color:{color};border-radius:999px;"
        f"padding:0.1rem 0.6rem;font-size:0.75rem;font-weight:600;'>{label}</span>"
    )


def _fmt_time(value) -> str:
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00")).strftime("%Y-%m-%d %H:%M:%S")
    except ValueError:
        return str(value)


def _require_session(client: BackendClient) -> bool:
    if not client.token:
        st.warning("Connect GitHub first (Repository page) to see and create deployments.")
        return False
    return True


# ---------------------------------------------------------------------------
# Page entry
# ---------------------------------------------------------------------------

def render_deployments_page(client: BackendClient, backend_online: bool):
    st.markdown(
        """
        <div style="margin-bottom:1rem;">
            <h2 style="font-size:1.75rem;font-weight:700;color:#F8FAFC;margin-bottom:0.25rem;">🚀 Deployments</h2>
            <div style="font-size:0.95rem;color:#94A3B8;">
                Clone → analyze → AI remediation (with your approval) → build → test → live URL.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if not backend_online:
        st.error("Backend is offline.")
        return
    if not _require_session(client):
        return

    current = st.session_state.get("current_deployment_id")
    if current:
        if st.button("← All deployments"):
            st.session_state.current_deployment_id = None
            st.rerun()
        _render_detail(client, current)
    else:
        _render_list(client)


# ---------------------------------------------------------------------------
# List
# ---------------------------------------------------------------------------

def _render_list(client: BackendClient):
    try:
        deployments = client.list_deployments()
    except BackendError as exc:
        st.error(f"Could not load deployments: {exc}")
        return
    if not deployments:
        st.info("No deployments yet. Pick a repository on the Repository page and press **Deploy**.")
        return

    for d in deployments:
        repo = html.escape(d["repository"].get("full_name") or "")
        url = d.get("url")
        c1, c2, c3, c4 = st.columns([3, 2, 3, 1])
        with c1:
            st.markdown(f"**{repo}**  \n<span style='color:#94A3B8;font-size:0.8rem;'>{html.escape(d['slug'])}</span>", unsafe_allow_html=True)
        with c2:
            st.markdown(state_badge(d["state"]), unsafe_allow_html=True)
        with c3:
            if url and d["state"] == "RUNNING":
                st.markdown(f"[{url}]({url})")
            else:
                st.caption(f"Updated {_fmt_time(d['updated_at'])}")
        with c4:
            if st.button("Open", key=f"open-{d['id']}"):
                st.session_state.current_deployment_id = d["id"]
                st.rerun()
        st.divider()


# ---------------------------------------------------------------------------
# Detail
# ---------------------------------------------------------------------------

def _render_detail(client: BackendClient, deployment_id: str):
    try:
        d = client.get_deployment(deployment_id)
    except BackendError as exc:
        st.error(f"Could not load deployment: {exc}")
        if exc.status_code == 404:
            st.session_state.current_deployment_id = None
        return

    _header(d)
    if d["state"] in IN_FLIGHT:
        _live_timeline(client, deployment_id)
    else:
        _timeline(d)

    state = d["state"]
    if state == "AWAITING_APPROVAL":
        _approval(client, d)
    if state == "AWAITING_SECRETS":
        _secrets_form(client, d)

    _readiness(d)
    _logs(client, d)
    _actions(client, d)


def _header(d: dict):
    repo = html.escape(d["repository"].get("full_name") or "")
    url = d.get("url")
    link = f"<a href='{html.escape(url)}' target='_blank' style='color:#38BDF8;'>{html.escape(url)}</a>" if url and d["state"] == "RUNNING" else ""
    st.markdown(
        f"""
        <div class="stitch-panel">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:1rem;flex-wrap:wrap;">
                <div>
                    <div style="font-size:1.2rem;font-weight:700;color:#F8FAFC;">{repo}</div>
                    <div style="font-size:0.8rem;color:#94A3B8;">{html.escape(d['slug'])} · commit {html.escape((d.get('commit_sha') or '—')[:12])}</div>
                </div>
                <div>{state_badge(d['state'])}</div>
            </div>
            <div style="margin-top:0.5rem;">{link}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if d.get("error"):
        st.error(d["error"])


def _timeline(d: dict):
    reached = [e["state"] for e in d.get("events", [])]
    cols = st.columns(len(PIPELINE))
    for col, step in zip(cols, PIPELINE):
        done = step in reached
        current = reached and reached[-1] == step
        color = STATE_COLORS.get(step, "#38BDF8") if current else ("#10B981" if done else "#334155")
        col.markdown(
            f"<div style='text-align:center;font-size:0.6rem;color:{color};'>●<br>{step.replace('_', ' ').title()}</div>",
            unsafe_allow_html=True,
        )
    with st.expander("Event log"):
        for e in d.get("events", []):
            st.markdown(f"`{_fmt_time(e['at'])}` {state_badge(e['state'])} {html.escape(e.get('error') or '')}", unsafe_allow_html=True)


def _live_timeline(client: BackendClient, deployment_id: str):
    @st.fragment(run_every=2)
    def poll():
        try:
            d = client.get_deployment(deployment_id)
        except BackendError:
            return
        _timeline(d)
        if d["state"] not in IN_FLIGHT:
            st.rerun()  # pipeline paused or finished: re-render the whole page with its actions

    poll()


def _readiness(d: dict):
    issues = ((d.get("analysis") or {}).get("readiness") or {}).get("issues") or []
    target = d.get("primary_component") or {}
    with st.expander(f"Readiness issues ({len(issues)})", expanded=d["state"] == "AWAITING_APPROVAL"):
        if target:
            st.caption(
                f"Build target: `{target.get('context')}/{target.get('dockerfile')}` · "
                f"{target.get('component_type') or 'component'} · port {target.get('port') or 'auto'}"
            )
        if not issues:
            st.success("No readiness issues.")
        for issue in issues:
            icon = "⛔" if issue.get("deployment_blocking") else "⚠️"
            fixer = "agent can fix" if (issue.get("resolution") or {}).get("agent_allowed") else "needs you"
            st.markdown(f"{icon} **{html.escape(issue['id'])}** — {html.escape(issue.get('message', ''))} _({fixer})_")


def _approval(client: BackendClient, d: dict):
    st.subheader("Review the agent's changes")
    try:
        changes = client.remediation_changes(d["id"])
    except BackendError as exc:
        st.warning(f"No change set available: {exc}")
        changes = None

    if changes:
        s = changes["summary"]
        st.caption(
            f"{s['files_added']} added · {s['files_modified']} modified · {s['files_deleted']} deleted · "
            f"+{s['total_insertions']} / -{s['total_deletions']}"
        )
        for change in changes["changes"]:
            with st.expander(f"{change['change_type'].upper()}  {change['file_path']}  (+{change['insertions']} / -{change['deletions']})"):
                st.code(change["diff"] or "(no textual diff)", language="diff")
        for action in changes.get("user_actions", []):
            st.info(f"**{action['issue_id']}** needs you: {action['message']}")

    c1, c2, c3 = st.columns(3)
    if c1.button("✅ Approve and continue", type="primary", use_container_width=True):
        _act(client, d["id"], "approve", "Approved — building now.")
    if c2.button("❌ Reject", use_container_width=True):
        _act(client, d["id"], "reject", "Rejected.")
    if c3.button("Open a pull request instead", use_container_width=True):
        try:
            pr = client.deployment_action(d["id"], "open-pr")
            st.success(f"Pull request opened: {pr['html_url']}")
        except BackendError as exc:
            st.error(str(exc))


def _secrets_form(client: BackendClient, d: dict):
    st.subheader("Secrets required")
    try:
        info = client.secret_keys(d["id"])
    except BackendError as exc:
        st.error(str(exc))
        return
    missing = info.get("missing", [])
    st.caption("Values are encrypted at rest and injected only into your app's container. They are never shown again.")
    with st.form(f"secrets-{d['id']}"):
        values = {key: st.text_input(key, type="password", key=f"secret-{d['id']}-{key}") for key in missing}
        if st.form_submit_button("Save secrets and continue", type="primary"):
            filled = {k: v for k, v in values.items() if v}
            if not filled:
                st.warning("Enter at least one value.")
            else:
                try:
                    result = client.submit_secrets(d["id"], filled)
                    st.success(f"Saved {', '.join(result['keys'])}.")
                    st.rerun()
                except BackendError as exc:
                    st.error(str(exc))


def _logs(client: BackendClient, d: dict):
    build = d.get("build_result") or {}
    test = d.get("test_result") or {}
    if build:
        with st.expander("Build logs", expanded=d["state"] == "FAILED" and not test):
            if build.get("failure_reason"):
                st.error(build["failure_reason"])
            st.code(build.get("logs") or "(no output)", language="text")
    if test:
        with st.expander("Test logs", expanded=d["state"] == "FAILED"):
            if test.get("failure_reason"):
                st.error(test["failure_reason"])
            st.code(test.get("logs") or "(no output)", language="text")
            if test.get("test_output"):
                st.code(test["test_output"], language="text")
    if d["state"] in {"RUNNING", "STOPPED"}:
        with st.expander("App logs"):
            if st.button("Fetch latest logs", key=f"logs-{d['id']}"):
                try:
                    st.code(client.app_logs(d["id"], tail=300) or "(empty)", language="text")
                except BackendError as exc:
                    st.error(str(exc))


def _actions(client: BackendClient, d: dict):
    state = d["state"]
    cols = st.columns(4)
    if state == "RUNNING" and cols[0].button("⏹ Stop", use_container_width=True):
        _act(client, d["id"], "stop", "Stopped.")
    if state == "STOPPED" and cols[0].button("▶ Start", use_container_width=True):
        _act(client, d["id"], "start", "Started.")
    if state in {"RUNNING", "STOPPED", "FAILED", "ERROR"}:
        if cols[1].button("🔄 Redeploy latest commit", use_container_width=True):
            _act(client, d["id"], "redeploy", "Redeploy queued.")
        if cols[2].button("🗑 Delete", use_container_width=True):
            st.session_state[f"confirm-delete-{d['id']}"] = True
    if st.session_state.get(f"confirm-delete-{d['id']}"):
        st.warning("Delete this deployment, its container, image and secrets?")
        if st.button("Yes, delete permanently", type="primary"):
            try:
                client.delete_deployment(d["id"])
                st.session_state.current_deployment_id = None
                st.session_state.pop(f"confirm-delete-{d['id']}", None)
                st.rerun()
            except BackendError as exc:
                st.error(str(exc))


def _act(client: BackendClient, deployment_id: str, action: str, message: str):
    try:
        client.deployment_action(deployment_id, action)
        st.toast(message)
        st.rerun()
    except BackendError as exc:
        st.error(str(exc))
