# Project Implementation Status

This document summarizes the current implementation status across the core components of the AgentCloud ecosystem.

## 0. Frontend Applications

### A. Next.js Web Application (`apps/web`)
The primary web dashboard built with Next.js 15 (App Router) and TypeScript.

**Implemented Features:**
*   **Projects Management:** Dashboard for organizing projects, viewing active repositories, and tracking pipeline states (`/projects`).
*   **Project Creation Wizard:** Multi-step wizard to initialize projects, select templates, and configure repository sources (`/projects/new`).
*   **Project Overview & Inspection:** Tabbed dashboard for deployment status, logs, automated remediation fixes, and pipeline diagnostics (`/projects/[id]`).
*   **Settings Management:** Environment variable configuration, deployment branches, and repository settings (`/projects/[id]/settings`).
*   **Local & Remote Persistence:** Client-side persistence layer with support for backend synchronization (`lib/projectStorage.ts`, `lib/projects.ts`).

### B. Streamlit Analytics Console (`apps/frontend`)
The developer observability cockpit for real-time telemetry and test execution.

**Implemented Features:**
*   **Auto-Startup System:** Automatically detects offline backend/services and launches them in the background.
*   **Live Metrics & Telemetry:** Visualizes real-time CPU, memory, active process counts, and container events.
*   **AI Remediation & Git Ops UI:** Displays file diffs, insertions/deletions, and modified files from AI agent repairs.
*   **Test Runner:** Runs test suites with live stdout/stderr streaming and pass-rate visualizations.

---

## 1. Backend Core & Control Plane (`apps/backend`)

The backend is a FastAPI application that serves as the central control and orchestration plane.

**Implemented Features:**
*   **Authentication & User Domain (`/api/auth`, `/api/users`):**
    *   JWT-based user registration, login, refresh, and profile management.
    *   Bcrypt password hashing and secure dependency injection (`get_current_user`).
*   **Projects & Repositories Domain (`/api/projects`, `/api/repositories`):**
    *   Full CRUD persistence for projects and repositories.
    *   Unique slug generation, ownership validation, and cascading deletes.
*   **Database & Migrations (`alembic/`, `apps/backend/models/`, `apps/backend/db/`):**
    *   Async SQLAlchemy 2.0 engine using `asyncpg`.
    *   Alembic schema migrations with models for `User`, `Project`, `Repository`, `GitHubConnection`, `Deployment`, `RemediationAttempt`, and `DeploymentEvent`.
    *   PostgreSQL / SQLite OCC persistence store (`SqlAlchemyDeploymentStore`) enforcing atomic version transitions.
*   **GitHub Integration (`/github`):**
    *   OAuth and installation lifecycle management (`/github/setup`, `/github/repositories`).
    *   Dynamic GitHub App installation token generation with automatic retries and timeout protection.
*   **Sandboxed Repository Analysis (`/github/analyze`):**
    *   Clones private repositories directly inside Docker sandboxes (`SandboxedRepositoryAnalyzer`).
*   **AI Remediation Engine (`/remediate`):**
    *   Asynchronous job runner (`RemediationJobManager`) managing agent execution.
    *   Status polling, execution results, and git diff summaries (`/changes`).
*   **Sandbox Observability (`/sandboxes`):**
    *   Snapshot retrieval, real-time process listing, security state, and SSE live telemetry.
*   **Deployment Orchestration (`/deployments`):**
    *   16-state OCC state machine, pre-deployment gatekeeper, and SSE event streaming.
    *   Dual execution dispatching: distributed Celery workers with automated fallback to asynchronous background tasks.

---

## 2. Sandbox Foundation (`services/docker-tester`)

The Docker Tester service is the isolated execution runtime foundation.

**Implemented Features:**
*   **Provider-Agnostic Interface (`SandboxProvider`):** Decoupled abstract contract implemented by `DockerSandboxProvider`.
*   **Lifecycle State Machine (`SandboxLifecycle`):** Strictly enforces valid transitions (`CREATED` → `PREPARING` → `RUNNING` ↔ `COLLECTING` → `CLEANING` → `DESTROYED`, plus `FAILED`) with immutable UTC audit logging.
*   **Resource & Configuration Bounds (`SandboxConfig`):** Enforces CPU limits (nanocpus), memory bounds, PID caps, command timeouts, and network isolation policies.
*   **Security & Hardening:** Non-privileged containers (`no-new-privileges: true`), path traversal protection on file uploads, and inter-container chatter disabled (`enable_icc: false`).
*   **Dynamic Dependency Loading:** Support for `setup_commands` to inject niche dependencies on container startup.
*   **Guaranteed Cleanup (`CleanupManager`):** Thread-safe, idempotent destruction of containers, bridge networks, and temporary workspaces.

---

## 3. Deep Inspection Engine (`services/repo-scanner/analyzer`)

The static codebase inspection engine evaluating repository readiness.

**Implemented Features:**
*   **Component Classifier & Detectors:** Detects backend frameworks (FastAPI, Flask, Django, Express, NestJS, Koa) and frontend frameworks (React, Next.js, Vue, Angular, Svelte) with confidence scoring.
*   **Database Detection:** Identifies PostgreSQL, MySQL, SQLite, MongoDB, Redis, and ORM usage.
*   **Environment & Secrets Audit:** Detects `.env` files, required variables, and flags missing deployment secrets.
*   **Infrastructure Scanner:** Discovers `Dockerfile`, `docker-compose.yml`, and build configurations.
*   **Readiness Rules Engine:** Evaluates deployment readiness and produces structured `DeploymentReadinessAnalysis` schemas.

---

## 4. AI Remediation Agent (`services/repo-scanner/agent`)

The autonomous LLM-driven remediation agent fixing deployment blockers inside sandboxes.

**Implemented Features:**
*   **Multi-Provider LLM Integration (`llm_providers.py`):** Pluggable providers supporting Google Gemini, Groq (Llama-3), and OpenAI.
*   **Sandbox Tooling (`sandbox_tools.py`):** Secure tool suite allowing LLMs to read files, write code, run shell commands, and compute git diffs in container isolation.
*   **Remediation Loop (`remediation_agent.py`):** Diagnoses readiness issues, generates targeted fixes (Dockerfiles, config files, script fixes), verifies them via test commands, and returns structured resolution reports.

---

## 5. Remaining & Leftover Engineering Work

For a comprehensive inventory of all pending, incomplete, and roadmap work across every subsystem, see:
👉 **[Leftover Work & Engineering Roadmap](file:///home/appdev/AgentCloud/docs/LEFTOVER_WORK.md)**

