# Project Implementation Status

This document summarizes the current implementation status across the core components of the AgentCloud ecosystem.

## 0. Frontend (`apps/frontend`)

The frontend is a Streamlit-based web application providing the user interface for repository management and analysis.

**Implemented Features:**
*   **GitHub OAuth Flow:** Securely connect GitHub accounts and authorize the AgentCloud app.
*   **Repository Management:** Fetch and display a list of authorized repositories.
*   **Codebase Analysis UI:** Trigger and display static architecture analysis data securely fetched from the backend API.

## 1. Backend (`apps/backend`)

The backend is a FastAPI application that serves as the central orchestration layer for AgentCloud.

**Implemented Features:**
*   **FastAPI Core:** The main entry point (`main.py`) wiring up routes, dependencies, and configuration.
*   **GitHub Integration:**
    *   Authentication and setup flow (`/github/setup`) utilizing GitHub Apps and JWTs (`github_auth.py`, `github_app.py`).
    *   Endpoints to fetch user repositories (`/github/repositories`) and clone private repositories (`github_clone.py`).
*   **Sandbox Observability Routes (`sandbox_routes.py`):**
    *   REST endpoints to inspect running sandboxes (`/sandboxes/{id}`).
    *   Retrieval of real-time metrics (`/metrics`), process information (`/processes`), and historical logs.
    *   Server-Sent Events (SSE) streaming for real-time observability.
*   **Deployment Orchestration:** Classes for managing and storing deployments (`deployment.py`, `deployment_services.py`).

## 2. Sandbox System / Docker Tester (`services/docker-tester`)

The Docker Tester service is the isolated execution runtime foundation designed to safely run untrusted code and automated test suites.

**Implemented Features:**
*   **Provider-Agnostic Interface (`SandboxProvider`):** Abstract base class allowing different backends. Currently implements `DockerSandboxProvider` (using `docker-py`).
*   **Strict State Machine (`SandboxLifecycle`):** Enforces legal state transitions (`CREATED` → `PREPARING` → `RUNNING` ↔ `COLLECTING` → `CLEANING` → `DESTROYED`) with immutable, UTC-timestamped audit logs.
*   **Resource & Configuration Management (`SandboxConfig`):** Unified Pydantic models enforcing limits on CPU cores, memory bounds, PIDs, network policies, and command timeouts.
*   **Hardened Security:** 
    *   Non-privileged execution with disabled inter-container communication (`enable_icc: false`).
    *   Path traversal validation for workspace uploads.
*   **Dynamic Dependency Loading:** Allows injecting `setup_commands` (like installing git) safely right after container startup for edge-case tool provisioning.
*   **Idempotent Cleanup (`CleanupManager`):** Thread-safe teardown ensuring containers and isolated networks are thoroughly reclaimed.

## 3. Repository Analyzer (`services/repo-scanner`)

The Repository Scanner is a static codebase analyzer that inspects cloned repositories to discover tech stacks and environment details.

**Implemented Features:**
*   **Framework Detection:**
    *   **Backend:** Python (FastAPI, Flask, Django) and Node.js (Express, NestJS, Koa) via `BackendAnalyzer`.
    *   **Frontend:** React, Next.js, Vue, Angular, and Svelte via `FrontendAnalyzer`.
*   **Tooling Discovery:** Identifies package managers (npm, pnpm, yarn, pip) and extracts build/start commands.
*   **Infrastructure & Env Detection:** Scans for `Dockerfile`, `docker-compose.yml`, and environment files (`.env`, `.env.example`).
*   **Intelligent Noise Filtering (`StructureAnalyzer`):** Automatically ignores non-source directories like `node_modules`, `.git`, `venv`, and `dist`.
*   **Workspace Management (`WorkspaceManager`):** Manages temporary, UUID-isolated workspace directories for safe repository cloning and inspection.
*   **Structured Output:** Produces strongly-typed Pydantic schemas (`RepositoryAnalysis`) for the master aggregator.
