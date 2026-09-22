# Repository Scanner Service

The **Repository Scanner** (`services/repo-scanner`) is AgentCloud's static codebase analyzer. It inspects local folders or cloned git repositories to automatically discover tech stacks, backend and frontend frameworks, package managers, Docker manifests, build scripts, and environment configurations.

---

## Key Features

- **Multi-Framework Backend Detection**:
  - **Python**: Detects `FastAPI`, `Flask`, and `Django` from `requirements.txt`, `pyproject.toml`, and `Pipfile`.
  - **Node.js**: Detects `Express`, `NestJS`, and `Koa` from `package.json`.
- **Modern Frontend Detection**:
  - Detects `React`, `Next.js`, `Vue`, `Angular`, and `Svelte` from dependencies in `package.json`.
  - Identifies package managers (`pnpm`, `yarn`, `bun`, `npm`) based on lockfiles (`pnpm-lock.yaml`, `yarn.lock`, `bun.lockb`).
  - Extracts build and start commands (`package.json -> scripts.build`, `scripts.start`).
- **Docker & Compose Detection**:
  - Scans for `Dockerfile`, `docker-compose.yml`, and `docker-compose.yaml` throughout the repository tree.
- **Environment & Configuration Discovery**:
  - Discovers `.env`, `.env.example`, and `.env.sample` files.
- **Noise Filtering (`StructureAnalyzer`)**:
  - Intelligently ignores non-source directories such as `.git`, `node_modules`, `__pycache__`, `.venv`, `venv`, `dist`, `build`, `.next`, and `.cache`.
- **Ephemeral Workspace Management (`WorkspaceManager`)**:
  - Provides temporary, UUID-isolated workspace directories for safely cloning and inspecting repositories.
- **CLI & Programmatic APIs**:
  - Can be invoked directly as a Python CLI module or integrated into FastAPI backends.

---

## Architecture & Data Flow

```
                               ┌─────────────────────────────┐
                               │   Repository Directory /    │
                               │     Workspace Manager       │
                               └──────────────┬──────────────┘
                                              │
                               ┌──────────────┴──────────────┐
                               ▼                             ▼
                ┌─────────────────────────────┐┌─────────────────────────────┐
                │      StructureAnalyzer      ││     FrontendAnalyzer        │
                │ ─────────────────────────── ││ ─────────────────────────── │
                │ • Files & directories tree  ││ • React, Next, Vue, Svelte  │
                │ • Ignored folder filtering  ││ • pnpm / yarn / bun / npm   │
                │                             ││ • Build & start scripts     │
                └──────────────┬──────────────┘└──────────────┬──────────────┘
                               │                              │
                               ├──────────────────────────────┤
                               ▼                              ▼
                ┌─────────────────────────────┐┌─────────────────────────────┐
                │      BackendAnalyzer        ││     Docker & Env Parser     │
                │ ─────────────────────────── ││ ─────────────────────────── │
                │ • FastAPI, Flask, Django    ││ • Dockerfiles & Compose     │
                │ • Express, NestJS, Koa      ││ • .env, .env.example files  │
                │ • pip / npm discovery       ││                             │
                └──────────────┬──────────────┘└──────────────┬──────────────┘
                               │                              │
                               └──────────────┬───────────────┘
                                              ▼
                               ┌─────────────────────────────┐
                               │     RepositoryAnalyzer      │
                               │ (Master Aggregator & Model) │
                               └──────────────┬──────────────┘
                                              ▼
                               ┌─────────────────────────────┐
                               │     RepositoryAnalysis      │
                               │      (Pydantic Schema)      │
                               └─────────────────────────────┘
```

---

## Output Schema (`RepositoryAnalysis`)

The analysis produces a strongly-typed Pydantic model:

```json
{
  "repository_name": "my-sample-app",
  "languages": ["python", "javascript", "typescript"],
  "frontend": {
    "detected": true,
    "framework": "Next.js",
    "path": "apps/frontend",
    "package_manager": "pnpm",
    "build_command": "next build",
    "start_command": "next start"
  },
  "backend": {
    "detected": true,
    "framework": "FastAPI",
    "path": "apps/backend",
    "package_manager": "pip",
    "start_command": null,
    "port": null
  },
  "dependencies": {},
  "apis": [],
  "environment_files": [
    ".env.example"
  ],
  "docker": {
    "dockerfile": true,
    "compose": true,
    "dockerfile_paths": ["Dockerfile"],
    "compose_paths": ["docker-compose.yml"]
  }
}
```

---

## Component Reference

### 1. `analyzer.repository_analyzer.RepositoryAnalyzer`
The master orchestrator that triggers sub-analyzers and compiles the aggregate `RepositoryAnalysis` output.

```python
from pathlib import Path
from analyzer.repository_analyzer import RepositoryAnalyzer

analyzer = RepositoryAnalyzer(Path("/path/to/repo"))
analysis = analyzer.analyze()

print(f"Repository Name: {analysis.repository_name}")
print(f"Detected Languages: {analysis.languages}")
print(f"Frontend: {analysis.frontend.framework} ({analysis.frontend.package_manager})")
print(f"Backend: {analysis.backend.framework}")
print(f"Docker Present: {analysis.docker.dockerfile}")
```

### 2. `workspace.manager.WorkspaceManager`
Helper class for provisioning and safely tearing down temporary workspaces.

```python
from workspace.manager import WorkspaceManager

# Create a temporary workspace in temp directory
workspace_path = WorkspaceManager.create_workspace()
print("Workspace created at:", workspace_path)

try:
    # Clone repository or extract files into workspace_path
    ...
finally:
    # Safely remove workspace and all contents
    WorkspaceManager.cleanup(workspace_path)
```

---

## CLI Usage

You can run the analyzer directly from the command line on any directory:

```powershell
# Analyze current directory
python -m services.repo-scanner.analyzer.repository_analyzer .

# Analyze specific repository folder
python -m services.repo-scanner.analyzer.repository_analyzer "C:\path\to\target\repository"
```
