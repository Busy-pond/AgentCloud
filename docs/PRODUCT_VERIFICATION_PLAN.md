# AgentCloud — Product Verification Plan

## 1. Document Overview & Objective

The **Product Verification Plan (PVP)** establishes the formal quality assurance and verification criteria across the entire AgentCloud monorepo. It validates that all autonomous scanning, remediation, container testing, deployment orchestration, and database persistence subsystems adhere strictly to architectural contracts, security safeguards, and fault tolerance requirements.

---

## 2. Monorepo Verification Matrix by Subsystem

| Subsystem / Member Domain | Primary Components Under Test | Test Harness / Suite | Total Tests | Pass Rate | Key Verification Guarantees |
| :--- | :--- | :--- | :---: | :---: | :--- |
| **Member 1: Web Frontend** (`apps/web`) | Next.js 15 App Router, Project Creation Wizard, SSE Stream Consumer, Auth Guards | `apps/web` ESLint & Typecheck | — | Verified | Strict TypeScript compilation, zero any-casting on API responses. |
| **Member 2: Backend Control Plane** (`apps/backend`) | GitHub App OAuth, Installation Token Refresh, Private Repo Cloner, Project/Repository CRUD | [`test_deployment.py`](file:///home/appdev/AgentCloud/apps/backend/tests/test_deployment.py), [`test_sandbox_api.py`](file:///home/appdev/AgentCloud/apps/backend/tests/test_sandbox_api.py), [`test_sandbox_cloner.py`](file:///home/appdev/AgentCloud/apps/backend/tests/test_sandbox_cloner.py) | 13 | 100% | Token acquisition retries with exponential backoff, sandboxed cloning security, JWT auth. |
| **Member 3: Database & Persistence** (`apps/backend`) | SQLAlchemy 2.0 Models (`Deployment`, `RemediationAttempt`, `DeploymentEvent`, `User`, `Project`, `Repository`), Alembic Migrations, OCC Store | [`test_deployment_db_models.py`](file:///home/appdev/AgentCloud/apps/backend/tests/test_deployment_db_models.py), [`001_initial_schema.py`](file:///home/appdev/AgentCloud/alembic/versions/001_initial_schema.py) | 3 | 100% | Atomic version checking (`expected_version`), foreign key cascades, transaction rollback safety. |
| **Member 4: Pipeline Orchestrator** (`apps/backend`) | 16-State OCC FSM, Fault Classifier, Pre-Deployment Gatekeeper, Celery Worker Dispatch, SSE Event Broker | [`test_durable_state_and_concurrency.py`](file:///home/appdev/AgentCloud/apps/backend/tests/test_durable_state_and_concurrency.py), [`test_gates_and_fault_tolerance.py`](file:///home/appdev/AgentCloud/apps/backend/tests/test_gates_and_fault_tolerance.py), [`test_orchestrator_pipeline.py`](file:///home/appdev/AgentCloud/apps/backend/tests/test_orchestrator_pipeline.py), [`test_deployment_routes.py`](file:///home/appdev/AgentCloud/apps/backend/tests/test_deployment_routes.py) | 21 | 100% | Multithreaded race-condition immunity, mandatory approval gating, SHA-256 workspace hashing, Celery queue fallback. |
| **Member 5: Repository Analyzer & AI Agent** (`services/repo-scanner`) | Framework Classifier, Database Detector, Dockerfile Scanner, LLM Remediation Loop, Sandbox Tools | [`test_readiness_integration.py`](file:///home/appdev/AgentCloud/services/repo-scanner/tests/test_readiness_integration.py), [`test_structure_analyzer.py`](file:///home/appdev/AgentCloud/services/repo-scanner/tests/test_structure_analyzer.py), [`test_service_adapters.py`](file:///home/appdev/AgentCloud/apps/backend/tests/test_service_adapters.py) | 5 | 100% | Accurate detection of missing configs (`DATABASE_URL`, `.env`), unified `git diff` generation, prompt grounding. |
| **Member 6: Docker Sandbox Runtime** (`services/docker-tester`) | Ephemeral Containers, Lifecycle FSM (`CREATED`→`RUNNING`→`CLEANED`), CleanupManager, Network Isolation | `services/docker-tester/tests/unit/` (12 test suites) | 118 | 100% | Non-root security constraints, PID/memory/CPU quotas, idempotent cleanup in guaranteed finally blocks. |
| **E2E Integration** (`services/docker-tester`) | Live Docker engine container provisioning, command execution, and network destruction | `services/docker-tester/tests/integration/test_docker_integration.py` | 8 | 100% | Real container lifecycle verification on active Docker daemon. |
| **Monorepo Total** | **All 6 Subsystems** | **Central Test Suite** | **168 Tests** | **100%** | **All suites green** |

---

## 3. End-to-End Verification Flow

```mermaid
flowchart TD
    subgraph Stage1["1. Static Analysis & Scan Verification"]
        S1["Member 5: Repository Analyzer"] --> S2{"Blockers Detected?"}
        S2 -->|Yes| S3["Generate ReadinessReport (remediable vs blocker)"]
        S2 -->|No| S4["Mark SCAN_COMPLETED"]
    end

    subgraph Stage2["2. Ephemeral Sandbox Execution"]
        S4 --> P1["Member 6: Provision Isolated Docker Sandbox"]
        P1 --> P2["Execute Automated Test Suite"]
        P2 --> P3{"Tests Passed?"}
    end

    subgraph Stage3["3. Autonomous Remediation Verification"]
        P3 -->|Fail| R1["Member 5: AI Remediation Agent Loop"]
        R1 --> R2["Inspect Code Defect -> Apply Diff in Sandbox"]
        R2 --> R3{"Attempts < 3?"}
        R3 -->|Yes| P2
        R3 -->|No| R4["State: FAILED (Exhausted Budget)"]
    end

    subgraph Stage4["4. Pre-Deployment Gatekeeper & Database OCC"]
        P3 -->|Pass| G1["Member 4: Pre-Deployment Gatekeeper"]
        G1 --> G2{"SHA-256 Digest Matches?"}
        G2 -->|Valid| G3{"Manual Approval Required?"}
        G3 -->|Yes| G4["State: BLOCKED (Await Human Sign-Off)"]
        G3 -->|No / Approved| G5["State: DEPLOYING"]
        G5 --> G6["Member 3: Atomic OCC Transition in PostgreSQL"]
        G6 --> G7["State: RUNNING (Healthy)"]
    end

    subgraph Stage5["5. Guaranteed Teardown"]
        G7 --> T1["CleanupManager: Idempotent Sandbox & Workspace Purge"]
        R4 --> T1
    end
```

---

## 4. Test Execution Guide & Verification Procedures

### 4.1 Master Test Runner (Fast Feedback)
To execute all unit tests across all monorepo suites simultaneously:
```bash
bash scripts/run_all_tests.sh --unit
```

### 4.2 Full Comprehensive Verification (Including Real Docker Containers)
To execute all unit and live integration suites:
```bash
bash scripts/run_all_tests.sh
```

### 4.3 Subsystem-Specific Verification

#### A. Backend & Database Persistence (Member 3 & 4)
```bash
# Run all 39 backend tests
PYTHONPATH=. .venv/bin/pytest apps/backend/tests -v

# Run database models & OCC transition tests specifically
PYTHONPATH=. .venv/bin/pytest apps/backend/tests/test_deployment_db_models.py -v

# Run durable state and multithreaded concurrency race tests
PYTHONPATH=. .venv/bin/pytest apps/backend/tests/test_durable_state_and_concurrency.py -v
```

#### B. Repository Scanner & Readiness Engine (Member 5)
```bash
PYTHONPATH=. .venv/bin/pytest services/repo-scanner/tests -v
```

#### C. Docker Sandbox & Lifecycle Manager (Member 6)
```bash
# Unit tests (mocked Docker provider)
.venv/bin/pytest services/docker-tester/tests/unit -v

# Live integration tests (requires local Docker daemon)
.venv/bin/pytest services/docker-tester/tests/integration/test_docker_integration.py -v
```

---

## 5. Critical Quality Gates & Acceptance Criteria

1. **Zero Regression Tolerance**:
   - All 160 unit tests and 8 integration tests must pass without any failure, error, or unhandled exception.
2. **Optimistic Concurrency Control (OCC)**:
   - Stale worker transitions (`expected_version != record.version`) must strictly raise `ConcurrencyConflictError` and halt without corrupting database state.
3. **Cryptographic Artifact Immutability**:
   - The SHA-256 hash calculated during testing must match the deployed container image digest identically (`calculate_artifact_hash`).
4. **Idempotent Resource Teardown**:
   - Every provisioned Docker container, bridge network (`sbx-net-*`), and temporary workspace directory must be guaranteed deleted in `finally` blocks, including on `CANCELLED`, `ERROR`, or timeout events.
5. **Worker Task Delivery Resilience**:
   - `POST /deployments/orchestrate` must dispatch to Celery when `USE_CELERY=true` and automatically fall back to asynchronous background tasks without failing the client request if the broker is unreachable.

---

## 6. Observability Verification (added 2026-11-11)

1. `GET /readyz` reports `database`, `redis` and `docker_tester` all `ok`.
2. For a running deployment, `GET /deployments/{id}` returns `state: RUNNING`, `sandbox_id: ctr-...`, and `last_test_result` with `probe_status`, `probe_latency_ms` and `port`.
3. `GET /sandboxes/{id}/metrics?history=true`, `/processes`, `/security` and `/logs` return live container data.
4. `/projects/{id}` for a deployed project opens on observability, with the pipeline collapsed. A non-deployed project opens on the scan view.
5. Saving secrets on a running deployment routes to `/projects/{id}/live`.
6. `GET /observability/server` returns host and component samples (needs `DOCKER_TESTER_URL` and `DOCKER_TESTER_TOKEN`).
7. **Open check:** unauthenticated requests to `/deployments/*` and `/observability/*` should return 401/403. They currently succeed (tracked in `LEFTOVER_WORK.md`).

---

## 7. Verification Status Summary

Re-measured 2026-11-11 (Linux / Python 3.12 `.venv`):

| Suite | Result |
| :--- | :---: |
| Web (Vitest) | 66 / 66 pass |
| Web typecheck (`tsc --noEmit`) | 0 errors |
| repo-scanner | 57 / 57 pass |
| docker-tester unit | 151 pass, 2 fail (Traefik feed) |
| Backend | 90 pass, 10 fail |
| Docker integration | Not re-run (CI only) |

The earlier "160 / 160, READY / VERIFIED" baseline no longer holds for the backend. Status: **not
ready for external users** until the P0 items in `LEFTOVER_WORK.md` are done.
