# Docker Analyzer Sandbox Guide

The **Analyzer Sandbox** is an isolated container environment containing the repository scanner package (`services/repo-scanner/analyzer`) at `/opt/agentcloud/analyzer`, and a workspace (`/workspace`) where target repositories are cloned and analyzed without accessing the host machine.

```mermaid
graph TD
    A[Docker Sandbox<br>agentcloud-analyzer-sandbox] --> B[/opt/agentcloud/analyzer/<br>Pre-baked repository analyzer]
    A --> C[/workspace/<br>Target repository working directory]
```

---

## 1. Build the Sandbox Image

> **Important:** The build context must be the **AgentCloud repository root** so Docker can access both `Dockerfile.sandbox` and `services/repo-scanner/analyzer/`.

From the project root:

```powershell
cd C:\Users\KIIT0001\AgentCloud
docker build -f Dockerfile.sandbox -t agentcloud-analyzer-sandbox .
```

Verify that the image is built and available locally:

```powershell
docker images agentcloud-analyzer-sandbox
```

---

## 2. Launching the Sandbox via Python (`SandboxManager`)

| Component | Path / File | Description |
|-----------|-------------|-------------|
| Orchestrator | `services/docker-tester` | Manages sandbox creation and limits |
| Entrypoint | `src/sandbox/test_sandbox.py` | Starts the container via SandboxManager |

The orchestrator in `services/docker-tester` manages sandbox creation, security invariants, lifecycle limits, and execution.

From the `services/docker-tester` directory:

```powershell
cd C:\Users\KIIT0001\AgentCloud\services\docker-tester
$env:PYTHONPATH="src"; py src/sandbox/test_sandbox.py
```

This will:

1. Initialize `SandboxManager` with `agentcloud-analyzer-sandbox`.
2. Provision and start the container with security sandboxing flags.
3. Verify that `/opt/agentcloud/analyzer` and `/workspace` exist inside the container.
4. Output the container name and keep it alive for interactive inspection until you press `Ctrl+C`.

---

## 3. Running Repository Analysis Inside the Sandbox

### Step A: Shell into the active sandbox container

Open a new PowerShell terminal and attach to the container:

```powershell
docker exec -it <container-name-or-id> /bin/sh
```

*(You can find the running container name with `docker ps` or use the name printed by `test_sandbox.py`, e.g., `sbx-cnt-sbx-xxxx`).*

### Step B: Clone a target repository

Inside the container:

```bash
cd /workspace
git clone https://github.com/<owner>/<repo>.git
```

### Step C: Run the Analyzer

Run the analyzer against the cloned repository:

```bash
python -m analyzer.repository_analyzer /workspace/<repo-name>
```

To export the analysis output to a JSON file:

```bash
python -m analyzer.repository_analyzer /workspace/<repo-name> > /workspace/analysis.json
cat /workspace/analysis.json
```

---

## 4. Programmatic Execution via `SandboxManager`

You can execute commands inside an active sandbox container directly from Python code:

```python
from sandbox import SandboxManager
from sandbox.config import SandboxConfig

config = SandboxConfig(base_image="agentcloud-analyzer-sandbox")
manager = SandboxManager(default_config=config)

sandbox_id = manager.create_sandbox()

try:
    # Clone repository
    manager.execute_in_sandbox(
        sandbox_id,
        command=["git", "clone", "https://github.com/a34656/Sentinel.git", "/workspace/Sentinel"]
    )

    # Run analysis
    result = manager.execute_in_sandbox(
        sandbox_id,
        command=["python", "-m", "analyzer.repository_analyzer", "/workspace/Sentinel"]
    )
    print(result.stdout)

    manager.destroy_sandbox(sandbox_id)
```

---

## Inspecting the Sandbox Environment (Interactive)

You can manually enter the running sandbox container to inspect the filesystem, run git commands, or verify the agent's work.

```powershell
# Shell into the running container (replace with your container ID)
docker exec -it d087bf25e3fb407206dcc8d3efde4abbd7dc9a2a53a5b1ca88eff662587f8230 /bin/sh

# Once inside the container, you can navigate and inspect repositories:
git clone https://github.com/a34656/ui-navigator.git
rm -rf repository && mv ui-navigator repository
cd repository
git status
cat Dockerfile
```

---

## FAQ: Updating the Sandbox Image

**Q: Will the changes I make in the repo analyzer (`services/repo-scanner/analyzer`) or the agent (`services/repo-scanner/agent`) automatically be included in the sandbox?**

**A: Yes, but you must rebuild the Docker image!** 
Whenever you modify python files in `services/repo-scanner`, those changes are copied into the sandbox image *during the Docker build process*. 

Run this from the project root to bake your new code into the image:
```powershell
cd C:\Users\KIIT0001\AgentCloud
docker build -f Dockerfile.sandbox -t agentcloud-analyzer-sandbox .
```
