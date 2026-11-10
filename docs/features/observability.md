# Observability & Monitoring

How AgentCloud lets you watch a deployed project and the platform itself. Last updated 2026-11-11.

## Two audiences

| Audience | Where | What they see |
| --- | --- | --- |
| **Project owner** | `/projects/[id]` (when the project is `RUNNING`/`LIVE`) | Metrics for that one project: CPU, memory, PIDs, processes, HTTP health probe, isolation controls, logs. |
| **Platform admin** | `/admin` and `/metrics` | Host CPU/RAM/disk/load and every platform and app container. |

> **Security status:** the `/metrics` admin gate is currently a **client-side UI check only**. The
> backend routes `/observability/*` do not yet require a token or an admin role. See
> [Known gaps](#known-gaps).

## Project view

`/projects/[id]` now depends on deployment state:

- **Not deployed** (`QUEUED`, `SCANNING`, `AWAITING_SECRETS`, `TESTING`, `FAILED`, ...): the setup
  flow (`RepositoryScannerView`).
- **Deployed** (`RUNNING`, `LIVE`): observability first.
  - `SandboxTesterView`: HTTP health probe (status and latency), socket binding, CPU / memory /
    PID charts, 6-point isolation shield, process bubbles, container log terminal. It polls every
    3.5 s.
  - `FinalDeploymentView`: live URL, container ID, CPU and memory cards, runtime log stream.
  - The 7-stage pipeline rail and latency waterfall are collapsed behind
    **View Deployment Pipeline (7 Stages)**.
  - The AST scan is collapsed behind **View AST Scan & Build Manifest**.

After secrets are saved, `/projects/[id]/settings` routes to `/projects/[id]/live`, a
confirmation page with the public link, a copy button and the live probe result.

Stack cards on the project view are built from the repo scanner's `scan_report.raw_analysis`
(components, database, environment). Nothing about the framework or database is hardcoded.

## Data sources

```mermaid
flowchart LR
    UI[Next.js project view] --> SB["/sandboxes/{id}/*"]
    UI --> DEP["/deployments/{id}"]
    SB --> LCI[live_container_inspector.py]
    DEP --> LCI
    LCI -->|docker stats, top, inspect| Docker[(Docker socket)]
    LCI -->|HTTP probe| Traefik[Traefik :8080]
    Admin[/admin, /metrics/] --> OBS["/observability/*"]
    OBS -->|bearer token| DT[docker-tester]
    DT --> SO[ServerObservabilityStore: 20 s samples, 120 retained]
```

### `apps/backend/live_container_inspector.py`

Finds the running container for a deployment (by deployment ID or repository name) and returns real data:

| Function | Returns |
| --- | --- |
| `find_live_container` | The Docker container object, or `None` |
| `inspect_live_deployment` | State, `sandbox_id` (`ctr-<id>`), port, `last_test_result` (with `probe_status`, `probe_latency_ms`, `bind_address`), `deployment_handle`, recent logs |
| `probe_container_health` | HTTP status and latency through Traefik (`/apps/<slug>/health`) |
| `get_live_metrics_history` | CPU %, RSS MB, PIDs, network RX/TX |
| `get_live_processes` | Processes from `container.top()` |
| `get_live_security_controls` | Isolation controls from `HostConfig` and `Config` |

Results are cached for 2.5 s, the Docker client has a 3 s timeout, and route handlers call these
functions with `asyncio.to_thread` so the event loop is never blocked.

### Platform telemetry (docker-tester)

`services/docker-tester/src/server_observability.py` samples `/proc/stat`, `/proc/meminfo`,
`/proc/loadavg` and the root filesystem, plus `docker stats` for each container. The backend proxies
it at `GET /observability/server` and `GET /observability/components/{name}/processes`.

The backend must reach docker-tester with a valid token. `run.sh` resolves the container IP and
token automatically; otherwise set `DOCKER_TESTER_URL` and `DOCKER_TESTER_TOKEN`.
`GET /readyz` reports `docker_tester: ok` when this works.

### Warnings

`sandbox/observability/warning_engine.py` flags CPU spikes, memory near the limit, PID growth
and zombie processes. Warnings are shown in the UI. They are **not** sent to any external channel yet.

## Endpoints

See the [API reference](../api/README.md#7-sandbox-observability-sandboxes) sections 7 and 9.

## Known gaps

1. `/observability/*` and `/deployments/*` read routes are unauthenticated.
2. `/metrics` and `/admin` have no server-side admin role.
3. No alert delivery (email/Slack) and no long-term metric storage (history is in memory).
4. The live inspector needs Docker socket access from the API process (backend on the Docker host).
5. `/admin` user, sandbox and LLM tables still use sample data.

