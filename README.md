# Git Start-of-Day Checklist

**Every team member must run these commands before starting work.**

## 1. Open the project

```powershell
cd D:\Coding\AgentCloud
```

## 2. Check your current branch and changes

```powershell
git status
git branch
```

Make sure you are on **your own feature branch**, not `main`.

Example:

```text
* Rinav
  main
```

> **Team rule:** You must always do your work on your own branch.  
> **Never develop directly on `main`.**

## 3. If you do not have a branch yet, create one

First make sure you have the latest `main`:

```powershell
git switch main
git pull
```

Then create your own branch:

```powershell
git switch -c YOUR-BRANCH-NAME
```

Example:

```powershell
git switch -c Ravi
```

Push the new branch to GitHub:

```powershell
git push -u origin YOUR-BRANCH-NAME
```

After this, future pushes only require:

```powershell
git push
```

> **Branch naming:** Use a clear name that identifies you or your feature.

---

## 4. Get the latest changes from GitHub

```powershell
git fetch origin
```

## 5. Update your own branch

```powershell
git pull
```

## 6. Bring the latest `main` into your branch

```powershell
git merge origin/main
```

If Git says:

```text
Already up to date.
```

you are ready to work.

> **Important:** You may merge `origin/main` **into your own branch** to stay updated.
>
> **You must NOT merge your branch into `main` yourself.**

## 7. Final check

```powershell
git status
```

Ideally:

```text
nothing to commit, working tree clean
```

---

# Start Working

Only after completing the checklist above should you begin making changes.

### When finished working

```powershell
git add .
git commit -m "Describe your changes"
git push
```

For a new branch, push it for the first time with:

```powershell
git push -u origin YOUR-BRANCH-NAME
```

After that, simply use:

```powershell
git push
```

---

# Pull Request and Merging Rules

### Every member must follow these rules

- **Always work on your own branch.**
- **Never commit directly to `main`.**
- **Never merge your own branch into `main`.**
- **Never merge another member's branch into `main`.**
- **Rinav and Rohan are the only members who merge code into `main`.**
- When your work is ready, **push your branch and create/update a Pull Request**.
- Wait for **Rinav or Rohan** to review and merge the Pull Request.

### Typical workflow

```text
main
  │
  ├── Member creates own branch
  │
  ▼
feature/member-branch
  │
  ├── Make changes
  ├── Test
  ├── Commit
  └── Push
  │
  ▼
Pull Request → main
  │
  ▼
Rinav / Rohan review
  │
  ▼
Rinav / Rohan merge into main
```

---

# Important Rules

**Never start development directly on `main`.**

**Always work on your own branch.**

**Only Rinav and Rohan merge code into `main`.**

**Never use `git restore` or delete files to solve a Git error until you know whether the changes are needed.**

If `git pull` says your local changes would be overwritten:

```powershell
git stash push -m "local work"
git pull
git stash pop
```

If there is a merge conflict, stop and resolve the conflict before continuing. If the conflict involves `main` or you are unsure how to resolve it, contact **Rinav or Rohan** rather than merging into `main yourself.

---

## The 5 commands every member should remember

```powershell
git status
git branch
git fetch origin
git pull
git merge origin/main
```

**Then work.**

---

## End-of-Day Quick Check

Before finishing your work:

```powershell
git status
git add .
git commit -m "Describe your changes"
git push
```

Make sure your work is pushed to **your own branch** so it is available for review.

---

# Docker Analyzer Sandbox Guide

The **Analyzer Sandbox** is an isolated container environment containing the repository scanner package (`services/repo-scanner/analyzer`) at `/opt/agentcloud/analyzer`, and a workspace (`/workspace`) where target repositories are cloned and analyzed without accessing the host machine.

```text
Docker Sandbox (agentcloud-analyzer-sandbox)
├── /opt/agentcloud/analyzer/    <-- Pre-baked repository analyzer
└── /workspace/                  <-- Target repository working directory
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

finally:
    manager.destroy_sandbox(sandbox_id)
```
