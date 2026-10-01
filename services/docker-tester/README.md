# Docker Tester: Sandbox Foundation Service

The **Docker Tester** service (`services/docker-tester`) is the isolated execution runtime foundation for the AgentCloud ecosystem. It is designed to provision, execute, monitor, and safely destroy ephemeral, resource-constrained sandbox environments for running untrusted code, evaluating automated test suites, and performing dynamic repository analysis.

---

## Key Highlights & Architectural Invariants

- **Single Source of Truth (`SandboxConfig`)**: Unified Pydantic configuration model enforcing CPU cores, string/byte memory bounds (`512m`, `1g`, `256k`), process count limits (`pids_limit`), command timeouts, network policies, and global concurrency caps.
- **Provider-Agnostic Interface (`SandboxProvider`)**: The core execution engine is decoupled from Docker. Domain models (`ExecutionResult`, `SandboxMetrics`, `SandboxLogs`) contain no Docker-specific types, enabling seamless drop-in support for backends such as AWS Firecracker MicroVMs, gVisor `runsc`, or WebAssembly.
- **Strict State Machine (`SandboxLifecycle`)**: Enforces legal state transitions (`CREATED` → `PREPARING` → `RUNNING` ↔ `COLLECTING` → `CLEANING` → `DESTROYED`, plus `FAILED`), logging every transition with immutable, UTC-timestamped `TransitionRecord` audit logs.
- **Hardened Security & Isolation**:
  - Non-privileged execution (`privileged=False`, `no-new-privileges:true`).
  - Strict prohibition against mounting `docker.sock`.
  - Path traversal validation on all file uploads into the sandbox workspace.
  - Dedicated Docker bridge networks with inter-container communication disabled (`enable_icc: false`).
- **Deadline Enforcement**: Synchronous command execution with watchdog timers and process-tree termination (`kill -9 -1`) upon timeout.
- **Guaranteed Idempotent Cleanup (`CleanupManager`)**: Thread-safe teardown guarantees that containers, isolated networks, and host workspace directories are completely reclaimed on success, failure, or timeout.

---

## Component Architecture

```
                                  ┌───────────────────────────┐
                                  │      SandboxManager       │
                                  │ (Concurrency & Lifecycle) │
                                  └─────────────┬─────────────┘
                                                │
                 ┌──────────────────────────────┼──────────────────────────────┐
                 ▼                              ▼                              ▼
  ┌─────────────────────────────┐┌─────────────────────────────┐┌─────────────────────────────┐
  │        SandboxConfig        ││      SandboxLifecycle       ││       CleanupManager        │
  │ • CPU / NanoCPUs            ││ • Finite State Machine      ││ • Thread-safe lock          │
  │ • Memory Bytes / String     ││ • TransitionRecord audit    ││ • Idempotent destroy()      │
  │ • PIDs & Timeout Bounds     ││ • Invariant enforcement     ││ • Resource de-allocation    │
  └─────────────────────────────┘└─────────────────────────────┘└─────────────────────────────┘
                                                │
                                                ▼
                                 ┌─────────────────────────────┐
                                 │     SandboxProvider (ABC)   │
                                 └──────────────┬──────────────┘
                                                │
                       ┌────────────────────────┴────────────────────────┐
                       ▼                                                 ▼
        ┌─────────────────────────────┐                   ┌─────────────────────────────┐
        │    DockerSandboxProvider    │                   │   MicroVMSandboxProvider    │
        │ ─────────────────────────── │                   │ ─────────────────────────── │
        │ • docker-py SDK             │                   │ • Firecracker / VSOCK       │
        │ • Isolated bridge network   │                   │ • Tap device & rootfs overlay│
        │ • cgroup resource limits    │                   │ • Future drop-in extension  │
        │ • Demuxed stdout/stderr     │                   │                             │
        └─────────────────────────────┘                   └─────────────────────────────┘
```

---

## Lifecycle State Machine

```
             ┌─────────┐
             │ CREATED │
             └───┬─────┘
                 │
                 ▼
           ┌───────────┐
      ┌───►│ PREPARING │────┐
      │    └─────┬─────┘    │
      │          │          │
      │          ▼          │
      │    ┌───────────┐    │
      │    │  RUNNING  │◄───┼──────┐
      │    └───┬───┬───┘    │      │
      │        │   │        │      │
      │        │   ▼        │      │
      │        │ ┌────────────┐    │
      │        │ │ COLLECTING │────┘
      │        │ └─────┬──────┘
      │        │       │
      ▼        ▼       ▼
    ┌────────────────────┐
    │       FAILED       │
    └──────────┬─────────┘
               │
               ▼
    ┌────────────────────┐
    │      CLEANING      │
    └──────────┬─────────┘
               │
               ▼
    ┌────────────────────┐
    │     DESTROYED      │ (Terminal)
    └────────────────────┘
```

---

## Core Modules & API Reference

### 1. `sandbox.config.SandboxConfig`

The single source of truth for all sandbox resource limits and security parameters.

```python
from sandbox.config import SandboxConfig

config = SandboxConfig(
    cpu_limit=1.0,                       # 1.0 CPU core (1,000,000,000 nano_cpus)
    memory_limit="512m",                 # Supports "512m", "1g", "256k", or raw byte integer
    pids_limit=100,                      # Max 100 concurrent threads/processes
    execution_timeout_seconds=30,        # Max duration before SIGKILL
    network_policy="restricted_egress",  # Options: "none", "restricted_egress", "controlled"
    max_concurrent_sandboxes=5,          # Global concurrency limit
    base_image="python:3.11-slim"        # Base container image
)

# Helper properties
print(config.nano_cpus)           # 1000000000
print(config.memory_limit_bytes)  # 536870912
print(config.memory_limit_str)    # "512m"
```

### 2. `sandbox.manager.SandboxManager`

High-level orchestrator managing active sandboxes, concurrency limits, and state tracking.

```python
from sandbox.manager import SandboxManager
from sandbox.config import SandboxConfig

manager = SandboxManager(default_config=SandboxConfig(memory_limit="1g"))

# 1. Using the Context Manager (Recommended - Guaranteed Cleanup)
with manager.sandbox_session() as sandbox_id:
    # Upload source code or test scripts
    manager.upload_file(sandbox_id, b"print('Hello from Sandbox!')", "app/main.py")
    
    # Execute commands with timeout enforcement
    result = manager.execute_in_sandbox(sandbox_id, "python app/main.py")
    print("Exit Code:", result.exit_code)
    print("Stdout:", result.stdout)
    
    # Collect real-time metrics
    metrics = manager.collect_metrics(sandbox_id)
    print(f"CPU: {metrics.cpu_percent}%, Memory: {metrics.memory_usage_bytes} bytes, PIDs: {metrics.pids_count}")

# 2. Manual Lifecycle Management
sandbox_id = manager.create_sandbox()
try:
    result = manager.execute_in_sandbox(sandbox_id, ["ls", "-la"])
finally:
    manager.destroy_sandbox(sandbox_id)
```

### 3. `sandbox.base.SandboxProvider` (Domain Models)

Defines the standard data structures for command output and telemetry:

- **`ExecutionResult`**:
  - `exit_code: int`
  - `stdout: str`
  - `stderr: str`
  - `duration_seconds: float`
  - `timed_out: bool`
- **`SandboxMetrics`**:
  - `cpu_percent: float`
  - `memory_usage_bytes: int`
  - `memory_limit_bytes: int`
  - `pids_count: int`
  - `timestamp: datetime`
- **`SandboxLogs`**:
  - `stdout: str`
  - `stderr: str`
  - `combined: str` (Merged stdout and stderr stream)

---

## Error Handling & Exception Hierarchy

All custom exceptions inherit from `SandboxError`:

```
SandboxError
├── InvalidConfigError
├── InvalidStateTransitionError
├── SandboxExecutionError
│   └── SandboxTimeoutError
├── SandboxResourceError
├── SandboxNotFoundError
├── MaxSandboxesExceededError
└── SandboxSecurityError
```

---

## Test Suite & Verification

The service comes with comprehensive unit and integration test suites.

### Running Unit Tests (Mocked - Fast & No Docker Required)

Unit tests mock the Docker SDK, verifying state machine transitions, configuration validation, concurrency limits, timeout handling, and path traversal guards:

```powershell
.\venv311\Scripts\pytest services/docker-tester/tests/unit -v
```

**Test Coverage Summary (79 Passed Tests):**

- `test_config.py`: CPU/Memory parsing, unit multipliers (`k`, `m`, `g`), security validator rejecting `allow_privileged=True`, immutability tests.
- `test_lifecycle.py`: Valid pipeline paths, illegal transition rejections, failure recovery routing, timestamped audit log verification.
- `test_docker_provider_mocked.py`: Container creation with cgroup limits, command execution, timeout watchdog triggering process termination, file upload path traversal detection, metrics extraction.
- `test_sandbox_manager.py`: End-to-end execution, global `max_concurrent_sandboxes` enforcement, guaranteed cleanup on creation errors, context manager session lifecycle.
- `test_cleanup_manager.py`: Thread safety, double-destroy idempotency, lifecycle synchronization.
- `test_provider_base.py`: Domain model dataclass tests.

### Running Integration Tests (Requires Active Docker Engine)

Integration tests launch real Docker containers to validate end-to-end isolation and metrics collection:

```powershell
.\venv311\Scripts\pytest services/docker-tester/tests/integration -v
```

---

## Future Extensibility: MicroVM / Firecracker Provider

The `SandboxProvider` abstract class is built with a blueprint for microVM backends:

1. **`create(config)`**: Allocates a tap network device, initializes rootfs overlay from base image, sets hypervisor cgroup limits, and initializes VSOCK communication.
2. **`execute(command)`**: Dispatches payload over VSOCK to guest agent daemon with timeout deadline.
3. **`upload_file(source, destination_path)`**: Transfers bytes via virtio-fs or VSOCK stream.
4. **`collect_metrics()`**: Queries host cgroup v2 metrics (`cpu.stat`, `memory.current`, `pids.current`).
5. **`destroy()`**: Shuts down Firecracker hypervisor process, scrubs tap device and overlay disk.
