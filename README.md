# AgentCloud

AgentCloud deploys GitHub repositories. A user connects GitHub and picks a repository. AgentCloud
then clones it into an isolated sandbox, analyzes it, and has an AI agent fix deployment blockers
(after the user approves the diff). It builds and smoke-tests an image and runs the app at
`https://<slug>.<APPS_DOMAIN>`.

```
Browser ──HTTPS──▶ Traefik (Let's Encrypt)
                     ├── PLATFORM_DOMAIN/      → frontend (Streamlit)
                     ├── PLATFORM_DOMAIN/api   → backend (FastAPI, no Docker access)
                     └── *.APPS_DOMAIN         → user app containers (network: agentcloud-apps)
backend ──Celery/Redis──▶ worker (pipeline steps, no Docker access)
backend/worker ──HTTP + service token──▶ docker-tester ◀── only service with /var/run/docker.sock
Postgres: sessions, deployments, deployment_events, remediation_jobs, app_secrets (encrypted)
```

## Pipeline

```
REPOSITORIES_UPLOADED → CLONING → SCANNING → CONFIGURATION_READY
  → (blocking issues the agent may fix) REMEDIATING → AWAITING_APPROVAL → (approve) CONFIGURATION_READY
  → (missing secrets) AWAITING_SECRETS → (submit) CONFIGURATION_READY
  → BUILDING → TESTING → PASSED | FAILED
  → DEPLOYING → RUNNING ⇄ STOPPED
any non-terminal → ERROR          RUNNING/STOPPED/FAILED/ERROR → redeploy
```

Every transition writes a `deployment_events` row and publishes to Redis channel
`deployment_updates:{id}`. The workspace sandbox is destroyed when the pipeline reaches
RUNNING, FAILED or ERROR.

| Component | Path | Role |
|---|---|---|
| Backend API | `apps/backend` | GitHub App auth, sessions, deployments, approval/secrets, proxies observability |
| Worker | `apps/backend/tasks.py` | Runs `DeploymentOrchestrator` and the remediation agent; reconciles apps with the DB |
| docker-tester | `services/docker-tester` | Workspaces (clone/analyze/exec/files/diff), image builds, smoke tests, app containers, Traefik route feed |
| Analyzer | `services/repo-scanner/analyzer` | Deployment readiness analysis (runs inside the sandbox image) |
| Agent | `services/repo-scanner/agent` | Gemini remediation agent; its tools call docker-tester over HTTP |
| Frontend | `apps/frontend` | Connect GitHub, pick a repository, deploy, review diffs, enter secrets, manage apps |

## Local development

Requirements: Docker Engine with Compose v2 (Linux, or Docker Desktop), and a GitHub App
(see [the runbook](infrastructure/deployment/README.md#4-register-the-github-app); for local use
set its setup URL to `http://localhost:8000/github/setup`).

```bash
make up            # = scripts/init-env.sh + build the sandbox image + docker compose up --build -d
# or, without make:
bash scripts/dev-up.sh
```

`scripts/init-env.sh` creates `.env` from `.env.example` and generates the service token, the
Traefik token, the Fernet key and the Postgres password. You then fill in `GITHUB_APP_ID`,
`GITHUB_APP_NAME`, `GITHUB_APP_INSTALL_URL` and `GITHUB_PRIVATE_KEY` (or `GITHUB_PRIVATE_KEY_PATH`).
Set `GEMINI_API_KEY` to enable the remediation agent.

| URL | What |
|---|---|
| http://localhost:8501 | Frontend |
| http://localhost:8000/docs | Backend API |
| http://&lt;slug&gt;.localhost:8080 | Deployed apps |

Flow: **Repository** → *Connect GitHub App* → *Refresh Repositories* → select → *Deploy* →
**Deployments** shows the live timeline, the agent's diff (Approve/Reject), a secrets form, the
build and test logs, and the app URL.

Without Docker you can run the backend on the host for API work: `cd apps/backend &&
PIPELINE_EXECUTOR=inline uvicorn main:app --reload` (SQLite is the default `DATABASE_URL`).

### Tests

```bash
pip install -r requirements-dev.txt
bash scripts/run_all_tests.sh --unit     # backend, repo-scanner, docker-tester unit suites
bash scripts/run_all_tests.sh            # + Docker integration tests (needs the sandbox image)
```

The integration suite builds `tests/fixtures/sample-fastapi-app`, which must pass, and
`tests/fixtures/sample-crashing-app`, which must fail with its logs. Both run through the real
build → smoke test → deploy code.

### Rebuild the sandbox image after analyzer changes

The analyzer is baked into `agentcloud-analyzer-sandbox`. After editing
`services/repo-scanner/analyzer`, run `make sandbox-image` (or
`docker build -f Dockerfile.sandbox -t agentcloud-analyzer-sandbox .`).

## Deploying AgentCloud

A single Linux VM with Docker Engine and Compose (for example 4 vCPU / 8 GB):

```bash
make prod-up    # docker compose -f docker-compose.prod.yml up -d --build
```

DNS, the production GitHub App, `.env`, backups, upgrades and rollbacks are covered step by
step in **[infrastructure/deployment/README.md](infrastructure/deployment/README.md)**.

## Security model (summary)

- Only docker-tester holds the Docker socket. It only acts on sandboxes it created; arbitrary
  container names are rejected. Every endpoint except `/healthz` needs `DOCKER_TESTER_TOKEN`.
- GitHub tokens are minted per use from the installation and never queued or stored. Clones use
  a one-shot `http.extraheader` passed through the exec environment, never the URL or `.git/config`.
  Sandboxes are disconnected from every network after cloning.
- The agent's `run_command` is argv-only, with a binary allowlist and a timeout. Searches use argv, not shell strings.
- Sessions are bearer tokens (24 h) handed over through a single-use login code. In production,
  GitHub "OAuth during installation" proves the user can access the installation, with a CSRF `state`.
- Every deployment, remediation and sandbox route checks ownership. Deploy and remediate are rate
  limited, and each user has a cap on concurrent pipelines and total deployments.
- App secrets are Fernet-encrypted at rest and only injected into the app's container.
- App containers run non-root (default `10001:10001`) with `no-new-privileges`, all capabilities
  dropped, and CPU/memory/PID limits from `AppRuntimeConfig`.

Contributing and the team Git workflow: [CONTRIBUTING.md](CONTRIBUTING.md).
