# AgentCloud Architecture Overview

AgentCloud's microservice architecture isolates heavy background computation, untrusted code execution, and static codebase analysis into dedicated, modular services.

## High-Level Architecture

```mermaid
graph TD
    A[AgentCloud Apps / API \n(FastAPI & Streamlit Apps)] -->|Triggers & Manages| B[Repo Scanner]
    A -->|Orchestrates| C[Docker Tester]
    
    subgraph Services
    B
    C
    end
    
    B -->|Analyzes Workspace| D[Target Repository]
    C -->|Provides Execution| E[Isolated Docker Sandbox]
    E -->|Contains & Isolates| D
```

## Subsystems

### 1. Docker Tester (`services/docker-tester/`)
The **Docker Tester** service provides the isolated execution runtime foundation for the AgentCloud ecosystem. It is designed to provision, execute, monitor, and safely destroy ephemeral, resource-constrained sandbox environments.

**Component Architecture:**
```mermaid
graph TD
    SM[SandboxManager] --> SC[SandboxConfig]
    SM --> SL[SandboxLifecycle]
    SM --> CM[CleanupManager]
    SM --> SP[SandboxProvider ABC]
    
    SC[SandboxConfig <br/>- CPU & Memory Limits <br/>- Process & Timeout Bounds]
    SL[SandboxLifecycle <br/>- Finite State Machine <br/>- Audit Logging]
    CM[CleanupManager <br/>- Thread-safe Teardown <br/>- Idempotent Destroy]
    
    SP --> DSP[DockerSandboxProvider <br/>- docker-py SDK <br/>- cgroup limits]
```

**Key Highlights:**
- **Single Source of Truth (`SandboxConfig`)**: Unified configuration model enforcing CPU cores, string/byte memory bounds, process limits, command timeouts, and network policies.
- **Provider-Agnostic Interface**: The core execution engine (`SandboxProvider`) is decoupled from Docker, allowing future expansions (e.g., AWS Firecracker MicroVMs).
- **Strict State Machine (`SandboxLifecycle`)**: Enforces legal state transitions (`CREATED` → `PREPARING` → `RUNNING` ↔ `COLLECTING` → `CLEANING` → `DESTROYED`).
- **Idempotent Cleanup (`CleanupManager`)**: Guarantees that containers, isolated networks, and host workspace directories are completely reclaimed on success, failure, or timeout.

### 2. Repository Scanner (`services/repo-scanner/`)
The **Repository Scanner** ingests code repositories (local paths or cloned workspaces) and generates a structured analysis of the tech stack, build scripts, deployment configs, and environment dependencies.

**Key Features:**
- **Multi-Framework Detection**: Automatically detects backend frameworks (FastAPI, Flask, Django, Express, etc.) and frontend frameworks (React, Next.js, Vue, Angular, Svelte).
- **Package Manager Detection**: Identifies `npm`, `yarn`, `pnpm`, `bun`, and `pip` by inspecting lockfiles and manifests.
- **Docker & Compose Discovery**: Evaluates infrastructure configurations by scanning for `Dockerfile` and `docker-compose.yml`.
- **Workspace Management**: Creates isolated temporary workspaces in system temp directories with automatic cleanup.

## AI Remediation Pipeline

In addition to static analysis, AgentCloud features a **Sandboxed AI Remediation Agent**. It leverages the Docker Tester's isolated environment and the Repository Scanner's outputs to actively fix detected issues (e.g., missing Dockerfiles, broken configurations).

```mermaid
graph LR
    Analyzer[Deep Inspection Engine] -->|Finds Issues| Agent[AI Remediation Agent]
    Agent -->|Executes Sandbox Tools| Sandbox[Isolated Sandbox]
    Sandbox -->|Writes Fixes| Repo[Target Repository]
```
