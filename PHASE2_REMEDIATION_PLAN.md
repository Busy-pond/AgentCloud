# Phase 2 — Real Remediation Agent Integration

## Overall target

We want to reach this:

```text
Test Repository
      │
      ▼
Create Sandbox
      │
      ▼
Upload Repository
      │
      ▼
Run Analyzer
      │
      ▼
Analyzer reports error
      │
      ▼
RemediationAgent
      │
      ├── list_files()
      ├── read_file()
      ├── search_files()
      ├── modify_file()
      ├── run_command()
      └── run_analyzer()
      │
      ▼
Files fixed
      │
      ▼
Run Analyzer again
      │
      ▼
PASS
```

Once this works, we can connect it to the actual Docker tester pipeline.

---

# Step 1 — Inspect the Remediation Agent

Before changing anything, inspect these files:

```bash
cd ~/AgentCloud

find services -type f | grep -Ei \
"remediation|sandbox_tools|analyzer|orchestrat"
```

Then inspect the remediation implementation:

```bash
sed -n '1,260p' services/docker-tester/src/remediation/agent.py
```

If the path is different, locate it first with:

```bash
find services -type f -iname "*remediation*"
```

### What we're checking

We need to verify:

```text
RemediationAgent
    ↓
SandboxTools
```

and make sure the agent is **not doing things like**:

```python
subprocess.run(...)
docker exec ...
open(...)
os.system(...)
```

directly against the host.

The agent should interact with the repository through the sandbox abstraction.

---

# Step 2 — Inspect the Remediation Orchestrator

Find it:

```bash
find services -type f | grep -Ei "orchestrat"
```

Then inspect it.

The intended architecture should be roughly:

```text
Orchestrator
      │
      ▼
RemediationAgent
      │
      ▼
SandboxTools
      │
      ▼
Sandbox
```

The orchestrator should be responsible for the **workflow**, while the agent is responsible for **reasoning/remediation**.

---

# Step 3 — Verify the agent's tool interface

We already proved that these tools work individually:

```text
list_files       ✅
read_file        ✅
search_files     ✅
write_file       ✅
modify_file      ✅
delete_file      ✅
run_command      ✅
git_diff         ✅
```

Now verify that the RemediationAgent actually exposes/uses them.

We want something conceptually like:

```python
tools.list_files(...)
tools.read_file(...)
tools.search_files(...)
tools.write_file(...)
tools.modify_file(...)
tools.run_command(...)
tools.git_diff(...)
tools.run_analyzer(...)
```

The important point is:

> The agent should not have to know anything about Docker.

---

# Step 4 — Test the agent without Gemini/LLM first

You already ran a **dry-run remediation test**.

It produced:

```text
STATUS: RemediationStatus.COMPLETED
ISSUES RESOLVED: ['DOCKERFILE_MISSING']
FILES CHANGED: ['Dockerfile']
TOOL CALLS: 3
```

That proves the basic agent orchestration exists.

But it was:

```text
DRY RUN
```

Now we need to make it operate against the **real sandbox**.

Create a dedicated test:

```text
tmp/test_real_remediation_agent.py
```

The test should:

1. Create sandbox.
2. Create intentionally broken repository.
3. Upload repository.
4. Instantiate `SandboxTools`.
5. Instantiate `RemediationAgent`.
6. Give it the analyzer failure.
7. Let it perform remediation.
8. Verify the files changed.
9. Run the analyzer again.
10. Verify the problem is resolved.
11. Destroy sandbox.

---

# Step 5 — Use a deterministic bug first

Do **not** start with a complicated real GitHub project.

Use a deliberately broken repository.

For example:

```text
repository/
├── app.py
└── requirements.txt
```

`app.py`:

```python
def main():
    print(message)

if __name__ == "__main__":
    main()
```

This intentionally produces:

```text
NameError: name 'message' is not defined
```

Then the expected remediation is something like:

```python
def main():
    message = "Hello AgentCloud"
    print(message)

if __name__ == "__main__":
    main()
```

This gives us a deterministic test:

```text
BROKEN
  ↓
Analyzer
  ↓
NameError
  ↓
Agent
  ↓
Modify app.py
  ↓
Analyzer
  ↓
PASS
```

---

# Step 6 — First test the analyzer independently

Before involving the agent, run:

```bash
python ...
```

against the broken repository.

We need to prove:

```text
Analyzer
   ↓
app.py
   ↓
NameError
```

and that the analyzer returns a structured error.

For example:

```json
{
  "status": "failed",
  "errors": [
    {
      "type": "NameError",
      "message": "name 'message' is not defined",
      "file": "app.py"
    }
  ]
}
```

**Don't assume the exact schema.**

Use whatever schema your actual analyzer returns.

---

# Step 7 — Test `run_analyzer()` through SandboxTools

This is the next important missing test.

We've tested:

```text
list_files
read_file
search_files
write_file
modify_file
delete_file
run_command
git_diff
```

but not yet:

```text
run_analyzer
```

So test:

```python
tools.run_analyzer(...)
```

against the deliberately broken repository.

The expected flow is:

```text
SandboxTools
     ↓
run_analyzer()
     ↓
/opt/agentcloud/analyzer/repository_analyzer.py
     ↓
/workspace/repository
     ↓
Analyzer result
```

### This is important

Earlier we identified that `run_analyzer()` expects:

```text
/opt/agentcloud/analyzer/repository_analyzer.py
```

inside the sandbox.

We need to verify that this actually exists in the Docker image.

If it doesn't, **stop here and fix the sandbox image before continuing.**

---

# Step 8 — Run the remediation agent against the real sandbox

Once `run_analyzer()` works, connect:

```text
Analyzer
   ↓
Error
   ↓
RemediationAgent
```

The agent should be given the actual analyzer output.

It should then be able to:

```text
1. Understand error
2. list_files
3. inspect app.py
4. identify undefined variable
5. modify app.py
6. run analyzer
7. see whether error remains
```

This is the first genuinely important AgentCloud test.

---

# Step 9 — Verify the actual modification

After the agent reports success, don't trust the agent's response.

Verify independently.

For example:

```bash
cat /workspace/repository/app.py
```

through the sandbox.

And check:

```text
git diff
```

We should see an actual change.

This distinction matters:

```text
Agent says:
"Fixed the problem."
```

is not sufficient.

We need:

```text
Agent says fixed
        +
File actually changed
        +
Analyzer actually passes
```

---

# Step 10 — Verify remediation loop

The most important part is that the agent doesn't simply make one modification.

We want:

```text
                  ┌───────────────┐
                  │ Run Analyzer  │
                  └───────┬───────┘
                          │
                       FAILED
                          │
                          ▼
                  ┌───────────────┐
                  │ Agent analyzes│
                  └───────┬───────┘
                          │
                          ▼
                  ┌───────────────┐
                  │ Modify files  │
                  └───────┬───────┘
                          │
                          ▼
                  ┌───────────────┐
                  │ Run Analyzer  │
                  └───────┬───────┘
                          │
                    ┌─────┴─────┐
                    │           │
                  PASS        FAIL
                    │           │
                    ▼           ▼
                  DONE       Retry
```

There must be a **maximum remediation iteration count**.

For example:

```text
MAX_REMEDIATION_ATTEMPTS = 3
```

Otherwise an agent could potentially loop forever.

---

# Step 11 — Test an unfixable error

This is just as important.

Create a repository where the agent **cannot reasonably fix the problem**.

For example, deliberately require a nonexistent external service:

```text
Database connection
        ↓
External server unavailable
```

The agent should eventually produce something like:

```text
RemediationStatus.FAILED
```

rather than:

```text
infinite loop
```

or falsely claiming success.

We want:

```text
Attempt 1 → failed
Attempt 2 → failed
Attempt 3 → failed
                  ↓
             STOP
                  ↓
          Report failure
```

---

# Step 12 — Test malicious/untrusted repository behavior

Because this is executing GitHub repositories, this is extremely important.

Test that repository code **cannot escape the sandbox**.

Examples to test:

```text
/workspace/repository
```

should not allow the agent to access arbitrary host files.

Test things such as:

```bash
pwd
```

```bash
ls /
```

and attempts to access host-sensitive paths.

The exact security expectations depend on your sandbox configuration, but the principle is:

```text
Repository
   X
   └──> Host filesystem
```

The repository should only have the permissions intentionally granted to the container.

---

# Step 13 — Test the actual Docker tester pipeline

Once the remediation agent works independently, connect it to the existing Docker tester.

The target becomes:

```text
GitHub Repository
       │
       ▼
Repository Scanner
       │
       ▼
Docker Tester
       │
       ▼
Create Sandbox
       │
       ▼
Clone / Upload Repository
       │
       ▼
Run Analyzer / Tests
       │
       ├───────────────┐
       │               │
      PASS            FAIL
       │               │
       ▼               ▼
   Deploy        Remediation Agent
                       │
                       ▼
                  Modify Sandbox
                       │
                       ▼
                  Run Tests Again
                       │
                  ┌────┴────┐
                  │         │
                 PASS      FAIL
                  │         │
                  ▼         ▼
               Deploy    Report Error
```

This is where AgentCloud starts behaving like the actual product you described.

---

# Step 14 — Test with a real repository

Only after the deterministic test passes should you use an actual GitHub project.

Use a small repository first.

Prefer:

```text
Simple frontend
+
Simple backend
```

rather than a huge production project.

The first real test should prove:

```text
GitHub
  ↓
Clone
  ↓
Sandbox
  ↓
Analyze
  ↓
Test
  ↓
Remediate if needed
  ↓
Test again
```

---

# Step 15 — Run all existing test suites

Only after the integration tests pass:

### Backend

```bash
python -m pytest apps/backend -v
```

### Repo scanner

```bash
python -m pytest services/repo-scanner -v
```

### Docker tester

```bash
python -m pytest services/docker-tester -v
```

Then run the full repository test suite if one exists:

```bash
python -m pytest -v
```

Remember to use:

```text
.venv
```

not the system Python.

---

# Step 16 — Check Docker image availability

We previously encountered:

```text
python:3.11-slim
```

being unavailable locally.

Before declaring Docker tester production-ready, verify:

```bash
docker images
```

and make sure the images required by the tests are available or can be pulled automatically.

Ideally, the system should not silently fail simply because an expected base image hasn't been pulled yet.

---

# Step 17 — Review the changes on `rohan`

Once all tests pass:

```bash
git status
```

Then:

```bash
git diff
```

and:

```bash
git log --oneline --decorate -10
```

We should specifically review the changes made for:

```text
SandboxProvider.attach()
DockerSandboxProvider.attach()
SandboxTools provider handling
list_files(".") fix
RemediationAgent integration
```

---

# Step 18 — Only then prepare the merge

Do **not** merge yet.

First establish a final state like:

```text
Backend tests                  PASS
Repo scanner tests             PASS
Docker tester tests            PASS
SandboxTools integration       PASS
run_analyzer integration       PASS
Remediation agent integration  PASS
Remediation retry logic        PASS
Unfixable-error handling       PASS
Security isolation test        PASS
End-to-end GitHub test         PASS
```

Then we can review:

```text
rohan
  ↓
Rinav
```

and decide whether it is ready to merge.

---

# The immediate next action

Don't do all 18 steps at once.

We're currently here:

```text
                    CURRENT
                       │
                       ▼
             SandboxTools ✅
                       │
                       ▼
             run_analyzer ⏳
                       │
                       ▼
             RemediationAgent
                       │
                       ▼
          Real remediation loop
                       │
                       ▼
             Docker Tester E2E
                       │
                       ▼
              GitHub E2E
                       │
                       ▼
                   MERGE
```

### So the **very next task** is:

**Test `SandboxTools.run_analyzer()` against a real sandbox.**

That is the one missing piece between the sandbox layer we've just validated and the actual remediation-agent integration.

Once that passes, we'll build the **single comprehensive real RemediationAgent test** rather than continuing with small isolated tests.
