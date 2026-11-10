# AgentCloud Architecture Overview

AgentCloud's microservice and layered architecture isolates background computation, database persistence, untrusted code execution, static codebase analysis, and AI-driven remediation into dedicated, modular subsystems.

## High-Level Architecture

```mermaid
graph TD
    User["👤 Developer / User"]
    
    subgraph "Frontend Layer"
        NextApp["💻 Next.js 15 Web App (:3000)<br/>Projects, Repos, Settings & Pipeline"]
        StreamlitApp["📊 Streamlit Console (:8501)<br/>Live Telemetry, Metrics & Logs"]
    end

    subgraph "Control Plane (apps/backend)"
        API["⚙️ FastAPI Backend (:8000)<br/>Auth, Projects, Sandboxes & Remediation"]
        DB[("🗄️ PostgreSQL Database<br/>Users, Projects, Repositories, Connections")]
        GitHub["🐙 GitHub API & App"]
    end

    subgraph "Execution & Remediation Engines (services/)"
        DockerTester["🛠️ Docker Tester Engine<br/>Lifecycle, Limits, Cleanup"]
        Scanner["🔍 Repo Scanner & Readiness Engine<br/>Tech Stack, DB, Env, Issues"]
        Agent["🤖 AI Remediation Agent<br/>Gemini / Groq / OpenAI LLMs"]
    end

    subgraph "Isolated Sandboxes"
        Sandbox["🔒 Ephemeral Docker Sandbox<br/>Target Cloned Repository & Tools"]
    end

    User --> NextApp
    User --> StreamlitApp
    NextApp -->|REST API / JWT| API
    StreamlitApp -->|REST / SSE Telemetry| API
    API --> DB
    API --> GitHub
    API --> DockerTester
    API --> Scanner
    API --> Agent
    DockerTester -->|Provisions & Monitors| Sandbox
    Scanner -->|Inspects Files in| Sandbox
    Agent -->|Executes SandboxTools in| Sandbox
```

## Subsystems

### 1. Database & Persistence Layer (`alembic/`, `apps/backend/models/`, `apps/backend/db/`)
- **Async Engine**: SQLAlchemy 2.0 with PostgreSQL (`asyncpg`).
- **Entity Models**:
  - `User`: Email, username, bcrypt password hash, active status.
  - `Project`: User-owned projects with slug routing and cascading repository links.
  - `Repository`: Metadata, clone URL, branch, application type, and detected languages.
  - `GitHubConnection`: GitHub installation ID, account link, and token access state.
- **Migrations**: Alembic migration tracking (`alembic upgrade head`).

### 2. Control Plane & Backend API (`apps/backend/`)
- **Auth & Profiles**: JWT-based authentication (`/api/auth`) and user profile management (`/api/users`).
- **Project & Repository Domain**: RESTful CRUD endpoints (`/api/projects`, `/api/repositories`).
- **GitHub App Gateway**: Secure installation token generation, private repo cloning, and repository discovery (`/github`).
- **Sandbox Orchestrator**: REST endpoints and Server-Sent Events (SSE) telemetry for active sandboxes (`/sandboxes`).
- **Remediation Orchestrator**: Triggers asynchronous LLM repair jobs and formats unified git diffs (`/remediate`).

### 3. Docker Tester Foundation (`services/docker-tester/`)
The **Docker Tester** service provides the isolated execution runtime foundation for the AgentCloud ecosystem. It provisions, executes, monitors, and safely destroys ephemeral, resource-constrained sandbox environments.

**Key Invariants:**
- **Single Source of Truth (`SandboxConfig`)**: Unified configuration model enforcing CPU cores, string/byte memory bounds, process limits, command timeouts, and network policies.
- **Provider-Agnostic Interface (`SandboxProvider`)**: Execution contract decoupled from Docker internals, architected to support future backends (e.g., AWS Firecracker MicroVMs or gVisor).
- **Strict State Machine (`SandboxLifecycle`)**: Enforces legal state transitions (`CREATED` → `PREPARING` → `RUNNING` ↔ `COLLECTING` → `CLEANING` → `DESTROYED`).
- **Idempotent Cleanup (`CleanupManager`)**: Thread-safe teardown ensuring containers, isolated networks, and host workspace directories are completely reclaimed on success, failure, or timeout.

### 4. Repository Scanner & Deployment Readiness Engine (`services/repo-scanner/analyzer/`)
- **Multi-Framework Detection**: Python (FastAPI, Flask, Django), Node.js (Express, NestJS, Koa), and modern frontends (React, Next.js, Vue, Angular, Svelte).
- **Database & Secrets Audit**: Discovers PostgreSQL, MySQL, SQLite, MongoDB, Redis, and flags missing environment variables/secrets.
- **Readiness Rules Engine**: Aggregates component classification into a standardized `DeploymentReadinessAnalysis` schema with blocking vs warning issue categorization.

### 5. Sandboxed AI Remediation Agent (`services/repo-scanner/agent/`)
- **Autonomous Remediation**: LLM-driven agent (Gemini, Groq, OpenAI) equipped with sandbox execution tools (`read_file`, `write_file`, `run_command`, `git_diff`).
- **Fix Generation**: Automatically generates missing `Dockerfile` configurations, `.env` templates, dependency configurations, and validates them with test executions inside the container before reporting results.

### 6. User Interfaces (`apps/web` & `apps/frontend`)
- **Next.js Web App (`apps/web`)**: Production web dashboard with project wizards, deployment pipeline views, and settings.
- **Streamlit Console (`apps/frontend`)**: Observability cockpit with live CPU/memory charts, process monitors, and test runner terminal streaming.

### 7. Observability (added 2026-11-11)
- **Per-project:** the backend's `live_container_inspector.py` reads the app container directly (Docker stats, top, inspect) and probes `/health` through Traefik. The web app shows this on `/projects/[id]` for deployed projects, with the deployment pipeline collapsed behind a button.
- **Platform:** docker-tester samples host and container metrics (`/metrics/server`); the backend proxies them at `/observability/*` for the admin views.
- **Confirmation:** after secrets are saved, the web app routes to `/projects/[id]/live`, which shows the public link.
- See [Observability & Monitoring](../features/observability.md) for details and known gaps.
