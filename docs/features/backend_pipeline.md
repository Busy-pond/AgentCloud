# Backend Pipeline & Architecture Updates (Phases 1-3)

We have significantly upgraded the backend architecture to support automated AI remediation.

```mermaid
graph TD
    A[Phase 1: Sandbox Cloner] -->|Clones Repo| B[Phase 2: Deep Inspection Engine]
    B -->|Outputs Issues| C[Phase 3: AI Remediation Agent]
    C -->|Uses SandboxTools| D[Executes fixes in Sandbox]
```

| Phase | Component | File Path | Description |
|-------|-----------|-----------|-------------|
| **1: Cloning** | Sandbox Cloner | `apps/backend/sandbox_cloner.py` | Clones repository entirely inside the sandbox container. |
| **2: Analyzer** | Deep Inspection Engine | `services/repo-scanner/analyzer` | Detects frameworks, DB configs, missing secrets, etc. |
| **3: Remediation** | AI Remediation Agent | `services/repo-scanner/agent/remediation_agent.py` | Uses Gemini to execute tools and generate fixes in sandbox. |

## How to Test the Full Backend Pipeline

1. **Start the API Server**:
   ```powershell
   cd C:\Users\KIIT0001\AgentCloud\apps\backend
   uvicorn main:app --reload --port 8000
   ```

2. **Trigger the Remediation Pipeline** (Simulated issue):
   ```powershell
   Invoke-RestMethod -Uri "http://localhost:8000/remediate/analyzer-test" -Method Post -ContentType "application/json" -Body '{
       "sandbox_id": "analyzer-test",
       "issues": [{"id": "DOCKERFILE_MISSING", "severity": "error", "deployment_blocking": true, "component": "backend", "message": "Missing Dockerfile", "resolution": {"type": "auto_generate", "agent_allowed": true, "target_path": "Dockerfile"}}],
       "analysis": {"repository_name": "ui-navigator", "repository_type": "single_project", "application_type": "frontend", "confidence": 0.95, "components": [], "primary_component": "frontend", "environment": {"has_env_file": false, "has_env_example": false, "required_variables": [], "missing_secrets": []}, "readiness": {"deployment_ready": false, "status": "blocked", "blocking_count": 1, "warning_count": 0, "issues": []}}
   }'
   ```

3. **Check the Status**:
   ```powershell
   Invoke-RestMethod -Uri "http://localhost:8000/remediate/analyzer-test/status" -Method Get
   ```

4. **View the Result and Tool Actions**:
   ```powershell
   Invoke-RestMethod -Uri "http://localhost:8000/remediate/analyzer-test/result" -Method Get
   ```

5. **View the Detailed Git Diff (Phase 4 UI)**:
   ```powershell
   Invoke-RestMethod -Uri "http://localhost:8000/remediate/analyzer-test/changes" -Method Get
   ```
