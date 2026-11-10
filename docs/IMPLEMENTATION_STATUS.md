# Project Implementation Status

What is built across AgentCloud, as of the deployment-pipeline work (Milestones 0–8) and the observability work of 2026-11-11.

## Frontend (`apps/frontend`)

- Connect GitHub through the backend (`/github/install`, CSRF state). The single-use login code is
  exchanged for a bearer session that is kept in server-side Streamlit state.
- Repository discovery, sandboxed analysis, and a **Deploy** button.
- **Deployments** page: list with state badges, plus a detail view with a live timeline (2 s
  polling), readiness issues, the agent's diff (per-file unified diffs, Approve/Reject/Open PR), a
  password secrets form, build/test logs, the app URL, app logs, and Stop/Start/Redeploy/Delete.
- `BACKEND_URL`, `PUBLIC_BACKEND_URL` and `GITHUB_APP_INSTALL_URL` come from the environment.
- The older dashboard pages (metrics, git ops, testing) still show demo data where no live
  endpoint exists.

## Web app (`apps/web`)

- Next.js 15 app with a project list, creation wizard, and a per-project workspace
  (scan, sandbox & pipeline, AI fixes, settings & secrets, live confirmation).
- A deployed project opens on **observability**: live health probe, CPU/memory/PID charts,
  processes, isolation controls and logs. The pipeline and AST scan are collapsed behind buttons.
- Stack, database, port and container details come from the scanner output and the live
  container, not from hardcoded text.
- Saving secrets routes to a confirmation page (`/projects/[id]/live`) with the public link.
- Typecheck clean; 13 Vitest files / 66 tests pass.
- `/admin` still shows sample data for users, sandboxes and LLM usage. The `/metrics` admin check
  is client-side only.

## Backend + worker (`apps/backend`)

- Postgres persistence (SQLAlchemy + Alembic): sessions, deployments, deployment_events,
  remediation_jobs, app_secrets.
- Resumable `DeploymentOrchestrator`: clone → scan → remediate (approval gate) → secrets gate →
  build → test → deploy. Every transition persists an event and publishes to Redis.
- Celery runs the pipeline with only the deployment ID on the queue. Tasks are acked late; an
  interrupted stage is recorded as ERROR. `reconcile_apps` runs at worker start and every 10 minutes.
- Security: OAuth-during-install verification plus CSRF state, bearer sessions with a 24 h
  expiry, ownership checks on every resource, rate limits, per-user caps, generic error bodies,
  and JSON logs with token redaction.

- `live_container_inspector.py` reads the running app container (stats, top, inspect) and probes
  `/health` through Traefik. `GET /deployments/{id}` and `/sandboxes/{id}/*` return this live data.
- `/observability/server` and `/observability/components/{name}/processes` proxy platform
  telemetry from docker-tester.
- Tests: 90 pass, 10 fail. The failures predate this work (read routes without auth, celery
  dispatch, gate and cancellation tests).

## docker-tester (`services/docker-tester`)

- The only holder of the Docker socket. Every route needs the shared service token.
- Workspaces: one-shot credential clone, network cut after clone, analyzer, argv-only exec,
  path-checked file read/write/delete, diff and change sets. Only sandboxes it created are
  addressable.
- Builds with docker-py (timeout and memory cap, logs streamed into the observability store).
- Real smoke test on an internal network: HTTP probe or HEALTHCHECK, optional test command,
  containers always removed.
- App runtime: `app-<slug>` on `agentcloud-apps`, `unless-stopped`, `AppRuntimeConfig` limits,
  non-root, `no-new-privileges`, all capabilities dropped. Traefik reads routes from
  `/traefik/dynamic` (Traefik needs no socket).
- Start-up reconciliation removes orphaned sandboxes, test containers, networks and workspace dirs.
- Read-only observability routes (moved from the backend) with a bounded SSE stream.

## Analyzer and agent (`services/repo-scanner`)

- The analyzer is unchanged and runs inside `agentcloud-analyzer-sandbox`.
- `SandboxTools` now calls docker-tester over HTTP with the same public methods. `search_files`
  uses argv, and `run_command` has a binary allowlist, no shell operators and a 120 s cap.
- The agent refuses to dry-run when `REQUIRE_GEMINI` is set (the default in production).

## Infrastructure

- Per-service UTF-8 requirements, plus `requirements-dev.txt`.
- Dockerfiles in `infrastructure/docker/` (python:3.11-slim, uid 10001, HEALTHCHECK).
- `docker-compose.yml` (dev) and `docker-compose.prod.yml` (Traefik + Let's Encrypt, ports
  80/443 only, named volumes, log rotation). `Makefile`, `scripts/init-env.sh`, `scripts/dev-up.sh`.
- CI (`.github/workflows/ci.yml`): lint and unit tests, compose validation, image builds (pushed to
  GHCR on `main`), Docker integration tests, and an optional SSH deploy.

## Known limitations

- **Security:** `GET /deployments*` (durable-store routes) and `/observability/*` do not require a
  session or admin role. There is no server-side admin role. `JWT_SECRET_KEY` has an insecure
  default and real secrets exist in local `.env` files. See `LEFTOVER_WORK.md`.
- Deployment state exists in both an in-memory durable store and Postgres.
- No alert delivery for warnings and no persistent metric history.

- `restricted_egress` is not an allow-list. Sandboxes get full egress only while cloning and none
  afterwards. Builds and apps have normal outbound access.
- All apps share the `agentcloud-apps` network, so there is no per-tenant network isolation.
- v1 builds and deploys one component per repository (`primary_component`). Monorepos with
  several deployable services deploy only the selected one.
- Repositories without a Dockerfile need the agent (Gemini) to write one. There is no
  deterministic Dockerfile generator.
- Redeploy stops the old container before starting the new one, so there is a brief downtime.
