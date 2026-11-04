"""
Manual integration test: put a known-good Flask repo into a sandbox,
run the RunAgent, observe the result.

Usage (from the AgentCloud repo root):
    python tmp/test_run_agent.py

The sandbox cannot see the host filesystem, so instead of `git clone
file://...` we upload the files into /workspace/repository and commit
them inside the container (git_diff() needs a HEAD to diff against).
"""
import logging
import sys
from pathlib import Path

sys.path.insert(0, "services/repo-scanner")
sys.path.insert(0, "services/docker-tester/src")

from sandbox.manager import SandboxManager
from sandbox.config import SandboxConfig
from agent.run_agent import RunAgent

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

WORKSPACE_ROOT = Path.home() / "agentcloud_sandboxes"
WORKSPACE_ROOT.mkdir(parents=True, exist_ok=True)

FILES = {
    "repository/app.py": """\
from flask import Flask
app = Flask(__name__)

@app.route("/")
def hello():
    return "Hello from AgentCloud!", 200

@app.route("/health")
def health():
    return {"status": "ok"}, 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
""",
    "repository/requirements.txt": "flask==3.0.3\n",
}


def seed_repository(manager: SandboxManager, sandbox_id: str, files: dict[str, str]) -> None:
    for path, content in files.items():
        manager.upload_file(sandbox_id, content, path)
    r = manager.execute_in_sandbox(
        sandbox_id,
        ["/bin/sh", "-c",
         # Uploaded files are owned by the host user; container runs as root.
         "git config --global --add safe.directory /workspace/repository && "
         "cd /workspace/repository && git init -q && "
         "git -c user.email=test@agentcloud -c user.name=test add -A && "
         "git -c user.email=test@agentcloud -c user.name=test commit -qm init"],
        timeout_seconds=30,
    )
    print(f"Seed exit={r.exit_code}")
    if r.exit_code != 0:
        raise RuntimeError(f"Seeding repository failed: {r.stderr}")


def main() -> int:
    config = SandboxConfig(
        base_image="agentcloud-analyzer-sandbox",
        workspace_root=str(WORKSPACE_ROOT),
        memory_limit="512m",
        setup_commands=[],  # image already has git
    )
    manager = SandboxManager(default_config=config)
    sandbox_id = manager.create_sandbox()
    print(f"Sandbox: {sandbox_id}")

    try:
        seed_repository(manager, sandbox_id, FILES)

        agent = RunAgent(sandbox_id)
        result = agent.run()

        print("\n" + "=" * 60)
        print("SUCCESS:", result.succeeded)
        print("Health OK:", result.health_ok)
        print("Error:", result.error_summary or "(none)")
        print("\nBuild steps:")
        for s in result.build_steps:
            print(f"  [{s.exit_code}] {s.command[:80]}")
            if not s.succeeded:
                print(f"       stderr: {s.stderr[:300]}")
        if result.start_step:
            print(f"\nStart [{result.start_step.exit_code}]: {result.start_step.command}")
        print(f"Agent tool calls: {len(agent._tool_log)}")
        print("=" * 60)
        return 0 if result.succeeded else 1
    finally:
        manager.destroy_sandbox(sandbox_id)
        print("Sandbox destroyed")


if __name__ == "__main__":
    sys.exit(main())
