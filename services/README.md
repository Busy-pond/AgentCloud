# AgentCloud Services

Welcome to the **AgentCloud Services** subsystem. This directory houses the core backend engine services that power repository scanning, code analysis, isolated execution, container orchestration, and testing sandboxes within the AgentCloud platform.

---

## Architecture Overview

AgentCloud's microservice architecture isolates heavy background computation, untrusted code execution, and static codebase analysis into dedicated, modular services:

```
                               ┌─────────────────────────────┐
                               │   AgentCloud Apps / API     │
                               │ (FastAPI & Streamlit Apps)  │
                               └──────────────┬──────────────┘
                                              │
                       ┌──────────────────────┴──────────────────────┐
                       ▼                                             ▼
        ┌─────────────────────────────┐               ┌─────────────────────────────┐
        │        repo-scanner         │               │        docker-tester        │
        │ ─────────────────────────── │               │ ─────────────────────────── │
        │ • Multi-Framework Detection │               │ • Ephemeral Sandboxes       │
        │ • Dependency & Config Parse │               │ • Strict Resource Bounds    │
        │ • Docker & Compose Scanner  │               │ • Timeout & Process Guard   │
        │ • Isolated Temp Workspaces  │               │ • State Machine & Metrics   │
        └─────────────────────────────┘               └─────────────────────────────┘
```

---

## Services Summary

| Service | Directory | Status | Description |
| :--- | :--- | :--- | :--- |
| **Docker Tester (Sandbox Foundation)** | [`docker-tester/`](./docker-tester/) | **Active** | Production-ready execution sandbox foundation providing resource-constrained, secure containers with a strict lifecycle state machine, real-time metrics, execution timeouts, and guaranteed idempotent cleanup. |
| **Repository Scanner** | [`repo-scanner/`](./repo-scanner/) | **Active** | Static codebase analyzer detecting frontend frameworks (React, Next.js, Vue, Angular, Svelte), backend frameworks (FastAPI, Flask, Django, Express, NestJS, Koa), package managers, Docker setups, and environment manifests. |

---

## Detailed Service Descriptions

### 1. Docker Tester (`services/docker-tester`)

The `docker-tester` service provides a secure, isolated sandbox runtime environment for executing untrusted user code, running automated test suites, and orchestrating ephemeral validation workflows.

#### Key Features
- **Config & Limits Single Source of Truth (`SandboxConfig`)**: Enforces CPU limits (nano CPUs), string or byte memory limits (e.g. `512m`, `1g`), PID caps (e.g. max 100 processes), execution timeouts, and network isolation policies (`none`, `restricted_egress`, `controlled`).
- **Provider-Agnostic Interface (`SandboxProvider`)**: Abstract base contract decoupled from Docker internals, architected to support future backends like AWS Firecracker MicroVMs, gVisor `runsc`, or WebAssembly runtimes without touching upper-level orchestration logic.
- **Strict State Machine (`SandboxLifecycle`)**: Pure state machine tracking states `CREATED` → `PREPARING` → `RUNNING` ↔ `COLLECTING` → `CLEANING` → `DESTROYED`, complete with timestamped transition records and reason tracking.
- **Hardened Container Isolation (`DockerSandboxProvider`)**:
  - Unprivileged containers (`privileged=False`, `no-new-privileges:true`).
  - Prohibits mounting the host `docker.sock`.
  - Directory traversal prevention on file uploads.
  - Isolated Docker bridge network with disabled inter-container chatter (`com.docker.network.bridge.enable_icc: false`).
  - Deadline-based execution with thread pool watchdog and SIGKILL (`kill -9 -1`) process termination upon timeout.
- **Guaranteed Idempotent Cleanup (`CleanupManager`)**: Thread-safe resource teardown ensuring all containers, networks, and host temporary workspace files are scrubbed under success, error, or timeout conditions.
- **Manager & Session Context (`SandboxManager`)**: Enforces global concurrency caps (`max_concurrent_sandboxes`) and offers a clean context manager (`sandbox_session()`).

> For full documentation, refer to the [Docker Tester README](./docker-tester/README.md).

---

### 2. Repository Scanner (`services/repo-scanner`)

The `repo-scanner` service ingests code repositories (local paths or cloned workspaces) and generates a structured analysis of the tech stack, build scripts, deployment configs, and environment dependencies.

#### Key Features
- **Multi-Framework Detection**:
  - **Backend**: FastAPI, Flask, Django (Python via `requirements.txt`, `pyproject.toml`, `Pipfile`), Express, NestJS, Koa (Node.js via `package.json`).
  - **Frontend**: React, Next.js, Vue, Angular, Svelte.
- **Package Manager Detection**: Identifies `npm`, `yarn`, `pnpm`, `bun`, and `pip` by inspecting lockfiles and manifests.
- **Docker & Compose Discovery**: Scans for `Dockerfile`, `docker-compose.yml`, and `docker-compose.yaml` paths across the project.
- **Environment & Config Analysis**: Identifies `.env`, `.env.example`, and `.env.sample` files while filtering out noise directories (`node_modules`, `.venv`, `.git`, `dist`, `build`).
- **Workspace Management (`WorkspaceManager`)**: Creates isolated temporary workspaces in system temp directories with automatic cleanup.
- **CLI & Module Interface**: Can be run directly via `python -m analyzer.repository_analyzer <repo_path>` or imported into backend services.

> For full documentation, refer to the [Repository Scanner README](./repo-scanner/README.md).

---

## Directory Structure

```text
services/
├── docker-tester/                     # Sandbox execution & testing engine
│   ├── README.md                      # Detailed docker-tester documentation
│   ├── src/
│   │   └── sandbox/
│   │       ├── __init__.py            # Exported sandbox API
│   │       ├── base.py                # Abstract SandboxProvider & domain models
│   │       ├── cleanup.py             # Idempotent CleanupManager
│   │       ├── config.py              # SandboxConfig (Pydantic model & validators)
│   │       ├── docker_provider.py     # Docker SDK implementation
│   │       ├── exceptions.py          # Custom domain exceptions
│   │       ├── lifecycle.py           # Finite state machine & audit log
│   │       └── manager.py             # SandboxManager orchestration & concurrency
│   └── tests/
│       ├── conftest.py                # Pytest fixtures and helpers
│       ├── integration/               # Docker daemon integration tests
│       │   └── test_docker_integration.py
│       └── unit/                      # Isolated mock-based unit tests (79 passed)
│           ├── test_cleanup_manager.py
│           ├── test_config.py
│           ├── test_docker_provider_mocked.py
│           ├── test_lifecycle.py
│           ├── test_provider_base.py
│           └── test_sandbox_manager.py
│
├── repo-scanner/                      # Repository tech stack analyzer
│   ├── README.md                      # Detailed repo-scanner documentation
│   ├── analyzer/
│   │   ├── __init__.py
│   │   ├── backend_analyzer.py        # Python & Node backend detection
│   │   ├── frontend_analyzer.py       # React, Vue, Next, Svelte detection
│   │   ├── models.py                  # Pydantic schemas (RepositoryAnalysis, etc.)
│   │   ├── repository_analyzer.py     # Master orchestrator & CLI entrypoint
│   │   └── structure_analyzer.py      # Directory tree & file indexer
│   └── workspace/
│       ├── __init__.py
│       └── manager.py                 # Ephemeral workspace creator & cleanup
│
└── README.md                          # Master services documentation (this file)
```

---

## Running Tests & Quality Verification

### 1. Docker Tester Unit Tests (Mocked - No Docker Daemon required)
```powershell
# From the project root with the virtual environment activated
.\venv311\Scripts\pytest services/docker-tester/tests/unit -v
```

### 2. Docker Tester Integration Tests (Requires active Docker Desktop/daemon)
```powershell
.\venv311\Scripts\pytest services/docker-tester/tests/integration -v
```

### 3. Repository Scanner Manual / CLI Verification
```powershell
# Run the scanner against any local repository or workspace
.\venv311\Scripts\python -m services.repo-scanner.analyzer.repository_analyzer .
```

---

## Development Principles & Security Standards

1. **No Hardcoded Limits**: All resource allocations (CPU, memory, timeouts, process limits) must be defined exclusively through `SandboxConfig`.
2. **Strict Security Boundaries**:
   - Containers run unprivileged with `no-new-privileges:true`.
   - Mounting host socket `/var/run/docker.sock` is strictly prohibited and explicitly blocked.
   - File uploads validate against path traversal attacks.
3. **Idempotent Teardown**: Any resource provisioned (containers, bridge networks, temporary workspace directories) must have guaranteed, safe teardown logic via `CleanupManager`.
4. **Comprehensive Test Coverage**: Core business logic, configuration invariants, and state machine transitions are validated with unit tests.
