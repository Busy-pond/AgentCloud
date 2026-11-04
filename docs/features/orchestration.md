# Member 4 — Backend Deployment Orchestration & Integration Guide

## 1. Executive Summary & Purpose

The **Backend Deployment Orchestration Engine** serves as the central workflow coordinator connecting:
- **Member 3**: Database persistence and durable state management.
- **Member 5**: Repository scanning, readiness analysis, and AI code remediation (`repo-scanner`).
- **Member 6**: Ephemeral Docker sandboxing, automated test suite execution, and production deployment (`docker-tester`).
- **Frontend / Client**: Live progress streaming via Server-Sent Events (SSE), manual gate approvals, and cancellation.

### Key Architectural Safeguards
1. **Cryptographic Workspace Artifact Tracking**: Guarantees zero code divergence between what was tested/remediated and what is deployed via SHA-256 digests.
2. **Failure Classification & Escalation Matrix**: Decouples remediable code/config defects from security-critical policy blockers and transient infrastructure outages.
3. **Durable State Machine with Optimistic Concurrency Control (OCC)**: Version-checked state transitions (`version: int`) prevent duplicate queue deliveries or concurrent workers from corrupting jobs.
4. **Strict Pre-Deployment Gatekeeper**: Validates artifact hashes, test pass statuses, and mandatory approval flags prior to launching containers.
5. **Idempotent Resource Teardown**: Guarantees cleanup of all sandboxes and temporary files across success, error, timeout, and cancellation states.

---

## 2. End-to-End Orchestration Architecture

```mermaid
flowchart TD
    Client[Frontend / Client] -->|"POST /deployments/orchestrate"| API[FastAPI Deployment Router]
    API -->|"Async Task / Celery"| Worker[Worker Task Runner]
    API -.->|"GET /deployments/:id/stream"| Client

    subgraph Orchestrator["Member 4 Pipeline Orchestrator"]
        Init["1. Create Record (Version=1)"] --> Scan["2. Member 5: Repository Analyzer"]
        Scan --> SHAValidation{"3. Commit SHA Guardrail"}
        
        SHAValidation -->|SHA Mismatch| FailSHA["State: ERROR (Revision Mismatch)"]
        SHAValidation -->|SHA Verified| Provision["4. Member 6: Provision Sandbox"]

        Provision --> TestRun["5. Member 6: Execute Test Suite"]
        TestRun --> Classifier{"6. Failure Classifier"}

        Classifier -->|Tests Passed & Clean| Gatekeeper["7. Pre-Deployment Gatekeeper"]
        Classifier -->|Remediable Defect| RemediationBudget{"Attempts < 3?"}
        Classifier -->|Security Blocker| SecurityBlock["State: BLOCKED (Escalate)"]
        Classifier -->|Transient Infra Error| InfraRetry{"Infra Budget < 2?"}

        RemediationBudget -->|Yes| AgentFix["8. Member 5: AI Remediation Agent"]
        AgentFix --> RecordDiff["Record Git Diff & Update Workspace"]
        RecordDiff --> TestRun
        RemediationBudget -->|Exhausted| FailRemediation["State: FAILED (Agent Exhausted)"]

        InfraRetry -->|Yes| Backoff["Exponential Backoff"] --> Provision
        InfraRetry -->|Exhausted| FailInfra["State: ERROR (Infra Down)"]

        Gatekeeper -->|Approved & Hash Valid| Deploy["9. Member 6: Deploy Approved Artifact"]
        Gatekeeper -->|Approval Pending| PauseBlock["State: BLOCKED (Awaiting Sign-off)"]

        Deploy --> HealthCheck{"10. Liveness & Health Probe"}
        HealthCheck -->|Healthy| StateRunning["State: RUNNING"]
        HealthCheck -->|Unhealthy| FailDeploy["State: ERROR (Health Check Failed)"]
    end

    subgraph Teardown["Guaranteed Teardown (Finally Block)"]
        Cleanup["Idempotent Sandbox & Workspace Purge"]
    end

    StateRunning --> Cleanup
    FailSHA --> Cleanup
    FailRemediation --> Cleanup
    FailInfra --> Cleanup
    FailDeploy --> Cleanup
```

---

## 3. Finite State Machine & Allowed Transitions

The pipeline implements a 16-state finite state machine with strict transition fencing:

| State | Description | Permitted Next States |
| :--- | :--- | :--- |
| `QUEUED` | Initial job record registered. | `SCANNING`, `CANCELLING`, `ERROR` |
| `SCANNING` | Member 5 static analysis active. | `SCAN_COMPLETED`, `CANCELLING`, `FAILED`, `ERROR` |
| `SCAN_COMPLETED` | Report validated and commit SHA verified. | `SANDBOX_PROVISIONING`, `BLOCKED`, `CANCELLING`, `ERROR` |
| `SANDBOX_PROVISIONING`| Ephemeral container creation in progress. | `TESTING`, `CANCELLING`, `ERROR` |
| `TESTING` | Running build, linting, and unit test suites. | `PASSED`, `REMEDIATION_REQUIRED`, `FAILED`, `CANCELLING`, `ERROR` |
| `REMEDIATION_REQUIRED`| Test failure or missing config identified. | `REMEDIATING`, `BLOCKED`, `FAILED`, `CANCELLING`, `ERROR` |
| `REMEDIATING` | Member 5 AI agent active in sandbox. | `RE_TESTING`, `FAILED`, `CANCELLING`, `ERROR` |
| `RE_TESTING` | Re-verifying agent-applied patches. | `PASSED`, `REMEDIATION_REQUIRED`, `FAILED`, `CANCELLING`, `ERROR` |
| `PASSED` | Tests passed; immutable artifact hash frozen. | `DEPLOYING`, `BLOCKED`, `CANCELLING`, `ERROR` |
| `BLOCKED` | Awaiting human approval or manual sign-off. | `DEPLOYING`, `FAILED`, `CANCELLING`, `ERROR` |
| `DEPLOYING` | Member 6 container runtime deployment active. | `RUNNING`, `FAILED`, `CANCELLING`, `ERROR` |
| `RUNNING` | Application live and healthy. *(Terminal)* | `ERROR` |
| `FAILED` | Remediation budget exhausted or policy breached. | *(Terminal)* |
| `CANCELLING` | Teardown initiated by user or supervisor. | `CANCELLED`, `ERROR` |
| `CANCELLED` | Gracefully aborted; resources reclaimed. | *(Terminal)* |
| `ERROR` | Unrecoverable error or daemon crash. | *(Terminal)* |

---

## 4. Failure Classification & Resolution Matrix

```mermaid
graph TD
    Failure[Failure Detected] --> CheckType{Classify Failure}
    
    CheckType -->|Missing port, broken syntax, test failure| Remediable[Remediable Code Defect]
    CheckType -->|Privileged root, exposed secrets, unpinned CVE| Security[Security / Policy Blocker]
    CheckType -->|Docker socket busy, network timeout| Infra[Transient Infrastructure]
    CheckType -->|Git SHA shifted, malformed repo URL| Permanent[Permanent / Invalid Input]

    Remediable --> AgentLoop[Trigger Member 5 AI Agent<br>Budget: 3 attempts]
    Security --> Escalate[Transition to BLOCKED<br>Require Human Sign-Off]
    Infra --> RetryBackoff[Exponential Backoff Retry<br>Budget: 2 retries]
    Permanent --> Terminate[Immediate Transition to FAILED/ERROR]
```

---

## 5. How Other Members Can Use This Service

### 5.1 For Frontend Engineers (Progress Streaming & Control)

#### 1. Initiate Orchestration
```http
POST /deployments/orchestrate
Content-Type: application/json

{
  "repository": {
    "name": "my-service",
    "clone_url": "https://github.com/my-org/my-service.git"
  },
  "access_token": "ghp_...",
  "target_revision": "a1b2c3d4e5f6",
  "require_manual_approval": false
}
```
**Response (202 Accepted):**
```json
{
  "deployment_id": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
  "state": "QUEUED",
  "version": 1,
  "stream_url": "/deployments/7c9e6679-7425-40de-944b-e07fc1f90ae7/stream"
}
```

#### 2. Stream Live Progress via SSE (JavaScript Example)
```javascript
const eventSource = new EventSource('/deployments/7c9e6679-7425-40de-944b-e07fc1f90ae7/stream');

eventSource.onmessage = (event) => {
  const payload = JSON.parse(event.data);
  console.log(`Event: ${payload.event}`, payload.data);

  if (payload.event === "STATE_CHANGED") {
    updateUIState(payload.data.state);
  } else if (payload.event === "COMPLETED") {
    showDeploymentComplete(payload.data.artifact_hash);
    eventSource.close();
  }
};
```

#### 3. Cancel Active Deployment
```http
POST /deployments/{id}/cancel
```

#### 4. Sign-off on Gated Deployment
```http
POST /deployments/{id}/approve
Content-Type: application/json

{
  "approver": "lead-sre@company.com"
}
```

---

### 5.2 For Member 5 (Scanner & AI Agent Integration)
Member 4 wraps Member 5's interfaces in [`RealAnalyzerAdapter`](file:///home/appdev/AgentCloud/apps/backend/adapters/service_adapters.py#L57) and [`RealAgentAdapter`](file:///home/appdev/AgentCloud/apps/backend/adapters/service_adapters.py#L226):
- **Analyzer contract**: Member 5's `RepositoryAnalyzer(repo_dir).analyze()` is executed. Its `ReadinessIssueInfo` items are mapped into `NormalizedIssue`, separating `remediable_by_agent: true` from non-remediable security issues.
- **Agent contract**: If testing fails, Member 4 instantiates `RemediationOrchestrator(sandbox_id, issues, analysis)` and runs it. The returned `git_diff` is added to the deployment's audit history:
  ```python
  record.remediation_history.append(
      RemediationAttemptRecord(
          attempt_number=remediation_attempt,
          git_diff=outcome.git_diff,
          files_modified=outcome.files_modified,
      )
  )
  ```

---

### 5.3 For Member 6 (Docker Sandbox & Tester Integration)
Member 4 communicates with Member 6 via [`RealDockerTesterAdapter`](file:///home/appdev/AgentCloud/apps/backend/adapters/service_adapters.py#L152):
- **`create_sandbox`**: Sends `POST /sandboxes` with resource limits (`memory: 512m`, `cpus: 1.0`).
- **`run_tests`**: Sends `POST /test` targeting the sandbox. Collects `exit_code`, `stdout`, `stderr`, and `error`.
- **`deploy_artifact`**: Sends `POST /deploy` providing the immutable `artifact_hash`. Member 6 validates the hash matches the built container before launch.
- **`destroy_sandbox`**: Sends `DELETE /sandboxes/{id}` in guaranteed `finally` blocks.

---

### 5.4 For Member 3 (Database & Data-Access Layer)
The store interface in [`apps/backend/deployment_state.py`](file:///home/appdev/AgentCloud/apps/backend/deployment_state.py) defines the contract required for database persistence:
- **Optimistic Concurrency Control (OCC)**:
  ```sql
  UPDATE deployments 
  SET state = :new_state, version = version + 1, updated_at = :now
  WHERE id = :deployment_id AND version = :expected_version;
  ```
  If 0 rows are affected, a `ConcurrencyConflictError` is raised, preventing stale worker overwrites.

---

## 6. Directory Structure of Member 4 Code

```text
apps/backend/
├── adapters/
│   ├── contracts.py                # Formal ABC contracts, domain models, and exceptions
│   ├── mock_adapters.py            # Unit-testing mock adapters
│   └── service_adapters.py         # Concrete adapters for Members 5 & 6
├── deployment_state.py             # 16-state FSM, OCC logic, and immutable artifact hashing
├── deployment_events.py            # EventBroker for SSE streaming and Redis pub/sub
├── deployment_routes.py            # FastAPI endpoints (/orchestrate, /status, /cancel, /approve, /stream)
├── orchestrator.py                 # Core workflow orchestrator, retry policies, gatekeeper
├── tasks.py                        # Celery task runner delegating to PipelineOrchestrator
└── tests/
    ├── test_deployment.py
    ├── test_deployment_routes.py
    ├── test_durable_state_and_concurrency.py
    ├── test_gates_and_fault_tolerance.py
    ├── test_orchestrator_pipeline.py
    ├── test_sandbox_api.py
    ├── test_sandbox_cloner.py
    ├── test_service_adapters.py
    └── test_services_integration.py
```

---

## 7. Automated Test Suite & Execution Guide

### 7.1 Overview of Test Suites

| Test File | Test Count | Key Scenarios Covered |
| :--- | :---: | :--- |
| [`test_durable_state_and_concurrency.py`](file:///home/appdev/AgentCloud/apps/backend/tests/test_durable_state_and_concurrency.py) | 6 | Full 16-state legal progression, invalid transition rejection, terminal state fencing, multithreaded OCC race condition, remediation diff history, SHA-256 digest validation. |
| [`test_gates_and_fault_tolerance.py`](file:///home/appdev/AgentCloud/apps/backend/tests/test_gates_and_fault_tolerance.py) | 5 | Manual approval gate enforcement, transient infra error retry with backoff, infra budget exhaustion, remediation attempt budget exhaustion (max 3), unhealthy deployment detection. |
| [`test_orchestrator_pipeline.py`](file:///home/appdev/AgentCloud/apps/backend/tests/test_orchestrator_pipeline.py) | 6 | End-to-end happy path, AI remediation loop with unified diff, security blocker halting in `BLOCKED`, Git commit SHA mismatch guardrail, OCC version fencing, cancellation teardown. |
| [`test_service_adapters.py`](file:///home/appdev/AgentCloud/apps/backend/tests/test_service_adapters.py) | 2 | Member 5 `ReadinessIssueInfo` mapping to `NormalizedIssue`, network/timeout error translation to `TransientInfrastructureError`. |
| [`test_deployment_routes.py`](file:///home/appdev/AgentCloud/apps/backend/tests/test_deployment_routes.py) | 4 | `POST /deployments/orchestrate`, `GET /status`, `POST /cancel`, `POST /approve`. |
| [`test_deployment_db_models.py`](file:///home/appdev/AgentCloud/apps/backend/tests/test_deployment_db_models.py) | 3 | Member 3 `Deployment`/`RemediationAttempt`/`DeploymentEvent` database models, `SyncSqlAlchemyDeploymentStore` atomic OCC, Member 4 Celery worker dispatching & fallback. |
| *Existing Backend Tests* | 13 | Legacy deployment, sandbox API, sandbox cloner, and phase integration tests. |
| **Total** | **39** | **100% Passed** |

---

### 7.2 How to Run the Tests

#### Run Entire Backend Test Suite (All 39 Tests)
```bash
.venv/bin/pytest apps/backend/tests/ -v
```

#### Run Specific Test Modules
```bash
# 1. State machine & OCC concurrency tests
.venv/bin/pytest apps/backend/tests/test_durable_state_and_concurrency.py -v

# 2. Gatekeeper & fault tolerance tests
.venv/bin/pytest apps/backend/tests/test_gates_and_fault_tolerance.py -v

# 3. Core pipeline orchestration tests
.venv/bin/pytest apps/backend/tests/test_orchestrator_pipeline.py -v

# 4. FastAPI routes tests
.venv/bin/pytest apps/backend/tests/test_deployment_routes.py -v

# 5. Service adapter tests
.venv/bin/pytest apps/backend/tests/test_service_adapters.py -v

# 6. Database models & Celery worker dispatch tests
.venv/bin/pytest apps/backend/tests/test_deployment_db_models.py -v
```
