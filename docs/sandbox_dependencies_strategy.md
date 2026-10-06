# Architecture Decision: Sandbox Dependency Provisioning

## Context
When a new Docker sandbox is created by the `DockerSandboxProvider`, it needs to have essential tools (e.g., `git`, `curl`, `npm`, language runtimes) available to properly analyze and execute code from various repositories. 

Currently, sandboxes are spun up using a lightweight base image (`python:3.11-slim`), which lacks many of these tools by default. We needed a strategy to ensure sandboxes are equipped with the correct dependencies.

## Options Considered

### 1. Dynamic Loading (Runtime Setup Commands)
Injecting a sequence of shell commands (e.g., `apt-get install -y git`) that execute immediately after the sandbox container starts.

**Pros:**
* **Extreme Flexibility:** Dependencies can be determined and injected dynamically on a per-repository basis by the backend orchestration layer.
* **Lean Base Image:** Keeps the core Docker image very small.
* **Low Maintenance:** No need to constantly rebuild and push new Docker images when a new tool is needed.

**Cons:**
* **Slower Startup Time:** The container incurs a network and installation penalty (seconds to tens of seconds) every single time it boots.
* **Network Reliability:** Requires outbound internet access (`network_policy="restricted_egress"`); if package mirrors are down, sandbox creation fails.
* **Redundant Compute:** Wastes bandwidth and compute doing the exact same installation for every new sandbox.

### 2. Pre-baked Custom Image (Build-time Provisioning)
Modifying `Dockerfile.sandbox` to install all universally required tools, creating a slightly heavier but fully-equipped base image.

**Pros:**
* **Instantaneous Startup:** Tools are already on the disk layer, so the container is ready in <0.5 seconds.
* **High Reliability:** Immune to upstream package manager outages during runtime.
* **Strict Security:** Allows for completely air-gapped sandboxes (`network_policy="none"`) since nothing needs to be downloaded at boot.

**Cons:**
* **Image Bloat:** Packing the image with too many language runtimes can make it massive.
* **Inflexibility:** Niche or unexpected dependencies require an image rebuild.

## Our Strategy

We are adopting a **Hybrid Approach**:

1. **Pre-bake the Universals**: Any tool that is required by >80% of repository analyses (e.g., `git`, `curl`, `build-essential`) should be baked directly into the custom `Dockerfile.sandbox`. This guarantees fast startup times for the vast majority of workloads.
2. **Dynamic Loading for the Edge Cases**: We have implemented the `setup_commands` feature in `SandboxConfig`. The backend will use this exclusively to inject **repo-specific, niche dependencies** that are not present in the base image, on an as-needed basis.

## Edge Cases to Handle

1. **Network Timeout during Dynamic Setup**: If an `apt-get` or `npm install` command hangs indefinitely in a `setup_command`, the sandbox watchdog will terminate it after the configured `execution_timeout_seconds`. We must ensure these failures cleanly propagate as `SandboxResourceError` so the pipeline can gracefully fail or retry.
2. **Conflicting Dependencies**: Dynamically installing a package might accidentally overwrite or conflict with a pre-baked tool. `setup_commands` must be carefully vetted by the backend to avoid breaking the base environment.
3. **Storage Quota Exceeded**: Downloading massive dependencies via `setup_commands` could exceed the container's disk allocation. Future iterations of `SandboxConfig` may need an ephemeral storage limit enforced via Docker.
4. **Air-gapped Network Policies**: If a sandbox is requested with `network_policy="none"` for maximum security, but also requests `setup_commands` that require the internet, the setup will instantly fail. The backend orchestrator must validate that `setup_commands` are only used when outbound networking is permitted.
