# AgentCloud

AgentCloud is a platform designed to automatically analyze repositories for deployment readiness and provide AI-driven automated remediation for issues found. It clones repositories in an isolated Docker sandbox, runs a deep inspection engine to discover missing configurations, and leverages an AI agent to fix those issues directly within the sandbox.

## Architecture Overview

```mermaid
graph TD
    A[AgentCloud Backend API] -->|Manages| B(Docker Sandbox Manager)
    B -->|Provisions| C[Isolated Docker Sandbox]
    C -->|1. Clones Repo| D[Target Repository]
    C -->|2. Runs Analyzer| E[Deep Inspection Engine]
    E -->|Outputs Issues| A
    A -->|Triggers Remediation| F[AI Remediation Agent]
    F -->|Executes Sandbox Tools| C
    F -->|Generates Fixes| D
```

## System Components

| Component | Path | Description |
|-----------|------|-------------|
| **Backend API** | `apps/backend/` | FastAPI backend orchestrating sandboxes, GitHub apps, repository analysis, database/auth, and AI remediation pipelines. |
| **Web App (Next.js)** | `apps/web/` | Modern Next.js 15 dashboard for managing projects, repositories, deployment pipelines, and settings. |
| **Streamlit Dashboard** | `apps/frontend/` | Interactive Streamlit analytics UI for live sandbox telemetry, metrics, log streaming, and manual test execution. |
| **Database & Migrations** | `alembic/`, `apps/backend/models/`, `apps/backend/db/` | PostgreSQL async SQLAlchemy engine and Alembic migrations tracking users, projects, repositories, and GitHub connections. |
| **Docker Tester** | `services/docker-tester/` | Ephemeral sandbox runtime manager enforcing resource limits, security policies, and lifecycle state machines (`SandboxManager`). |
| **Repo Scanner Analyzer** | `services/repo-scanner/analyzer/` | Deep inspection engine analyzing tech stacks, databases, frameworks, environment files, and deployment readiness. |
| **Repo Scanner Agent** | `services/repo-scanner/agent/` | AI remediation agent (Gemini / Groq LLM integration) executing sandbox tools to automatically repair deployment issues. |
| **Sandbox Container** | `Dockerfile.sandbox` | Isolated container image bundling the analyzer engine and toolchain to clone and remediate code in isolation. |

## Documentation Hub

Explore the guides, architecture specifications, API references, and subsystem READMEs across the repository:

### 🏛️ Architecture & System Design
- [Architecture Overview](docs/architecture/overview.md) — Multi-service architecture, isolation design, and data flow.
- [System Architecture Diagram](docs/architecture/diagram.md) — End-to-end Mermaid diagram of the 4-phase execution lifecycle.
- [Project Implementation Status](docs/IMPLEMENTATION_STATUS.md) — Comprehensive status of all components and roadmap features.
- [Remediation Architecture & Plan](PHASE2_REMEDIATION_PLAN.md) — Remediation agent technical spec, tool definitions, and design.

### 🔌 API & Integration Reference
- [API Reference Guide](docs/api/README.md) — Complete endpoint reference for Authentication, Users, Projects, Repositories, Sandboxes, and AI Remediation.
- [GitHub Integration & Team Rules](docs/github_rules.md) — Daily git workflow, branching guidelines, commit rules, and PR standards.

### 🚀 Core Platform Features
- [Deployment Orchestration & Integration Guide](docs/features/orchestration.md) — Member 4 background workflow engine connecting analyzer, sandbox, agent remediation, Docker tester, pre-deployment gates, and SSE streaming.
- [Backend Pipeline & Remediation](docs/features/backend_pipeline.md) — Multi-stage analysis and AI remediation pipeline guide with testing commands.
- [Sandbox Environment Guide](docs/features/sandbox.md) — Guide to building and executing isolated Docker sandboxes.
- [Sandbox Dependency Provisioning Strategy](docs/sandbox_dependencies_strategy.md) — Architectural decision record on dynamic loading vs pre-baked containers.
- [Automated Testing Guide](docs/features/testing.md) — Discovering and running the test suite via the centralized runner script.
- [Product Verification Plan](docs/PRODUCT_VERIFICATION_PLAN.md) — Comprehensive quality assurance criteria, OCC verification, and subsystem test matrices.

### 📦 Subsystem Documentation
- [Backend Service (`apps/backend`)](apps/backend/README.md) — FastAPI control plane, database schema, Alembic migrations, and route handlers.
- [Web Application (`apps/web`)](apps/web/README.md) — Next.js 15 web app, project dashboard, creation wizard, and settings.
- [Frontend Analytics Console (`apps/frontend`)](apps/frontend/README.md) — Streamlit telemetry cockpit, auto-service starter, and live log viewer.
- [Services Engine (`services`)](services/README.md) — Core backend engines overview.
- [Docker Tester Engine (`services/docker-tester`)](services/docker-tester/README.md) — Sandbox lifecycle state machine, resource bounds, and cleanup manager.
- [Repository Scanner (`services/repo-scanner`)](services/repo-scanner/README.md) — Deep inspection engine and AI remediation agent modules.

---

## GitHub Rules & Push Workflow

To maintain code quality and prevent merge conflicts across the team, all contributors must strictly adhere to the following Git workflow.

> [!IMPORTANT]
> - **Never commit or push directly to `main`.**
> - **Always work on your dedicated personal or feature branch.**
> - **Never merge your branch into `main` directly.** Pull Requests are reviewed and merged exclusively by repository maintainers (**Rinav / Rohan**).

### Workflow Overview

```mermaid
graph LR
    A[main] -->|git switch -c your-branch| B[Feature Branch]
    B -->|git add & commit| C[Local Commits]
    C -->|git push -u origin your-branch| D[Remote Branch]
    D -->|Open PR on GitHub| E[Pull Request]
    E -->|Reviewed & Approved| F[Merged into main]
```

### Daily Git Checklist & Commands

#### 1. Start-of-Day: Sync with `main`
Always pull the latest changes before starting work:

```bash
# Switch to main and get latest updates
git switch main
git pull origin main

# Switch to your existing feature branch (or create a new one)
git switch <your-branch-name>
# (To create a new branch: git switch -c <your-branch-name>)

# Sync the latest main into your feature branch
git merge origin/main
```

#### 2. Check Working State
Confirm your current branch and active edits:

```bash
git status
git branch
```

#### 3. Stage and Commit Changes
Make concise, meaningful commit messages:

```bash
# Stage modified and new files
git add .

# Commit with a descriptive message
git commit -m "feat: add user authentication router and schemas"
```

#### 4. Push to GitHub

**For a brand-new branch (first push):**
```bash
git push -u origin <your-branch-name>
```

**For subsequent pushes on existing branches:**
```bash
git push
```

#### 5. Open a Pull Request (PR)
1. Go to GitHub and open a **Pull Request** targeting `main` from your branch.
2. Fill out the PR summary with changes made, issues solved, and test verification.
3. Request review from maintainers (**Rinav** or **Rohan**).

---

### Essential Git Quick Reference

| Command | Purpose |
|---------|---------|
| `git status` | Inspect active branch and uncommitted modifications |
| `git branch` | List local branches and identify current active branch |
| `git fetch origin` | Download recent remote commits without touching local files |
| `git pull origin <branch>` | Pull and integrate remote updates into your branch |
| `git merge origin/main` | Rebase/merge latest `main` updates into your working branch |
| `git add <file>` / `git add .` | Stage specific files or all changes for commit |
| `git commit -m "<message>"` | Commit staged changes with a descriptive summary |
| `git push -u origin <branch>` | Push branch to GitHub and set up remote tracking |
| `git push` | Push committed changes to tracking remote branch |
| `git stash` / `git stash pop` | Temporarily shelve uncommitted work to pull or switch branches |
