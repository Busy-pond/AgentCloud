# Backend Pipeline & Architecture Updates

AgentCloud features a multi-stage autonomous pipeline for repository analysis, sandbox isolation, issue remediation, and deployment orchestration.

```mermaid
graph TD
    A[Phase 1: Project & Repo Setup<br/>Auth, Projects & GitHub Sync] -->|Trigger Analysis| B[Phase 2: Sandboxed Cloner<br/>Isolated Docker Container]
    B -->|Workspace Cloned| C[Phase 3: Deep Inspection Engine<br/>Frameworks, DBs, Secrets, Readiness]
    C -->|Outputs Blocking Issues| D[Phase 4: AI Remediation Agent<br/>Gemini / Groq LLMs + SandboxTools]
    D -->|Applies Fixes & Validates| E[Phase 5: Git Diff & Deployment<br/>Unified Diffs & Deployment State]
```

## Pipeline Stages

| Phase | Component | Location | Description |
|-------|-----------|----------|-------------|
| **1: Projects & Auth** | Backend Control Plane | `apps/backend/routers/` | Manages users, JWT auth, projects, and connected GitHub repositories in PostgreSQL. |
| **2: Cloning** | Sandboxed Cloner | `apps/backend/sandbox_cloner.py` | Securely clones repository code entirely inside ephemeral container storage without touching the host machine. |
| **3: Analysis** | Deep Inspection Engine | `services/repo-scanner/analyzer/` | Discovers components, databases, environment manifests, missing secrets, and outputs `DeploymentReadinessAnalysis`. |
| **4: Remediation** | AI Remediation Agent | `services/repo-scanner/agent/remediation_agent.py` | Autonomously plans and executes fixes using sandbox tools (`read_file`, `write_file`, `run_command`). |
| **5: Review & Diff** | Git Ops & Telemetry | `apps/backend/remediation_routes.py` | Extracts unified git diffs (`/remediate/{id}/changes`) and reports live telemetry over SSE. |

---

## How to Test the Full Backend Pipeline

### 1. Start the API Server

From the project root:

```bash
uvicorn apps.backend.main:app --reload --port 8000
```

### 2. Trigger an AI Remediation Job

Send a POST request to trigger the remediation agent against an active sandbox:

```bash
curl -X POST "http://localhost:8000/remediate/analyzer-test" \
  -H "Content-Type: application/json" \
  -d '{
    "sandbox_id": "analyzer-test",
    "issues": [
      {
        "id": "DOCKERFILE_MISSING",
        "severity": "error",
        "deployment_blocking": true,
        "component": "backend",
        "message": "Missing Dockerfile",
        "resolution": {
          "type": "auto_generate",
          "agent_allowed": true,
          "target_path": "Dockerfile"
        }
      }
    ],
    "analysis": {
      "repository_name": "sample-repo",
      "repository_type": "single_project",
      "application_type": "backend",
      "confidence": 0.95,
      "components": [],
      "primary_component": "backend",
      "environment": {
        "has_env_file": false,
        "has_env_example": false,
        "required_variables": [],
        "missing_secrets": []
      },
      "readiness": {
        "deployment_ready": false,
        "status": "blocked",
        "blocking_count": 1,
        "warning_count": 0,
        "issues": []
      }
    }
  }'
```

### 3. Check Remediation Job Status

```bash
curl -X GET "http://localhost:8000/remediate/analyzer-test/status"
```

### 4. View Remediation Results & LLM Actions

```bash
curl -X GET "http://localhost:8000/remediate/analyzer-test/result"
```

### 5. Inspect the Applied Git Diff

```bash
curl -X GET "http://localhost:8000/remediate/analyzer-test/changes"
```
