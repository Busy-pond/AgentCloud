"""
Manual integration test: a Flask repo that crashes at startup.
The RunAgent must read the file, patch it, and get the app to stay up.

Usage (from the AgentCloud repo root):
    python tmp/test_run_agent_broken.py
"""
import logging
import sys

sys.path.insert(0, "tmp")
sys.path.insert(0, "services/repo-scanner")
sys.path.insert(0, "services/docker-tester/src")

from sandbox.manager import SandboxManager
from sandbox.config import SandboxConfig
from agent.run_agent import RunAgent
from test_run_agent import WORKSPACE_ROOT, seed_repository

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

# The NameError is at module level so the process crashes on startup.
# (A NameError inside a route handler only fires on request, so the
# server would stay up and the health window would pass.)
FILES = {
    "repository/app.py": """\
from flask import Flask
app = Flask(__name__)

greeting = message   # NameError: 'message' is not defined

@app.route("/")
def hello():
    return greeting, 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
""",
    "repository/requirements.txt": "flask==3.0.3\n",
}


def main() -> int:
    config = SandboxConfig(
        base_image="agentcloud-analyzer-sandbox",
        workspace_root=str(WORKSPACE_ROOT),
        memory_limit="512m",
        setup_commands=[],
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
        print("Error:", result.error_summary or "(none)")
        for s in result.build_steps:
            print(f"  [{s.exit_code}] {s.command[:80]}")
        if result.start_step:
            print(f"Start [{result.start_step.exit_code}]: {result.start_step.command}")
        print("\nAgent tool calls:")
        for t in agent._tool_log:
            print(f"  {t.sequence:>2}. {t.tool_name}({t.arguments}) -> {t.result_summary}")
        print("=" * 60)

        diff = manager.execute_in_sandbox(
            sandbox_id,
            ["/bin/sh", "-c", "cd /workspace/repository && git diff HEAD"],
        )
        if diff.stdout:
            print("\nAgent made these changes:")
            print(diff.stdout)
        else:
            print("\n(Agent made no changes)")
        return 0 if result.succeeded else 1
    finally:
        manager.destroy_sandbox(sandbox_id)
        print("Sandbox destroyed")


if __name__ == "__main__":
    sys.exit(main())
