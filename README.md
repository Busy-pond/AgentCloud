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
| **Backend API** | `apps/backend/` | The core FastAPI backend orchestrating sandboxes, analysis, and remediation pipelines. |
| **Docker Tester** | `services/docker-tester/` | Manages sandbox creation, lifecycle, and security invariants (`SandboxManager`). |
| **Repo Scanner Analyzer** | `services/repo-scanner/analyzer/` | The deep inspection engine that detects frameworks, DB configs, missing secrets, and deployment issues. |
| **Repo Scanner Agent** | `services/repo-scanner/agent/` | The AI remediation agent (powered by Gemini) that executes tools inside the sandbox to fix identified issues. |
| **Sandbox Image** | `Dockerfile.sandbox` | The isolated container definition that hosts the analyzer and clones the target repository. |

## Documentation

- [GitHub and Workflow Rules](docs/github_rules.md)
- [Feature: Sandbox Environment Guide](docs/features/sandbox.md)
- [Feature: Backend Pipeline and Architecture](docs/features/backend_pipeline.md)
- [Feature: Testing Guide](docs/features/testing.md)
