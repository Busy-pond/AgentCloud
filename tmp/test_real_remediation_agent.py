import sys
import os
import traceback
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from the backend where the key is stored
load_dotenv("apps/backend/.env")

sys.path.insert(0, "services/docker-tester/src")
sys.path.insert(0, "services/repo-scanner")

from sandbox.manager import SandboxManager
from sandbox.config import SandboxConfig
from agent.sandbox_tools import SandboxTools
from agent.remediation_agent import RemediationAgent
from agent.models import RemediationStatus

WORKSPACE_ROOT = "/home/mldom/agentcloud_sandboxes"
Path(WORKSPACE_ROOT).mkdir(parents=True, exist_ok=True)

def main():
    # Fail immediately if keys aren't actually loaded
    if not os.getenv("GROQ_API_KEY") and not os.getenv("GOOGLE_API_KEY") and not os.getenv("GEMINI_API_KEY"):
        print("ERROR: No LLM API key set. Cannot run real agent test.")
        sys.exit(1)

    config = SandboxConfig(
        base_image="agentcloud-analyzer-sandbox",
        workspace_root=WORKSPACE_ROOT,
        setup_commands=[],  # image already has git
    )
    manager = SandboxManager(default_config=config)
    sandbox_id = None

    try:
        print("=" * 80)
        print("AGENTCLOUD REAL GEMINI REMEDIATION TEST")
        print("=" * 80)

        print("\n[1] Creating sandbox...")
        sandbox_id = manager.create_sandbox()
        print(f"    Sandbox ID: {sandbox_id}")

        print("\n[2] Uploading intentionally broken repository...")
        manager.upload_file(
            sandbox_id,
            "def main():\n    print('Hello World')\n\nif __name__ == '__main__':\n    main()\n",
            "repository/app.py"
        )
        manager.upload_file(
            sandbox_id,
            "flask==3.0.0\n",
            "repository/requirements.txt"
        )

        tools = SandboxTools(sandbox_id)
        
        # Will pick up GROQ_API_KEY from environment
        agent = RemediationAgent(sandbox_id)

        print("\n[3] Running initial analyzer...")
        initial_analysis = tools.run_analyzer()
        issues = initial_analysis.get("readiness", {}).get("issues", [])
        
        issue_ids = [i.get("id") for i in issues]
        print(f"    Initial issues: {issue_ids}")
        assert "DOCKERFILE_MISSING" in issue_ids, "DOCKERFILE_MISSING not detected initially"
        
        print("\n[4] Running RemediationAgent with actual LLM...")
        result = agent.run(issues, initial_analysis, attempt=1)
        
        # Hard assertion: Test fails if it silently enters dry-run
        is_dry_run = any("[DRY-RUN]" in log.result_summary for log in result.tool_calls)
        assert not is_dry_run, "Agent fell back to dry-run mode! Test fails."

        print(f"\n[5] Agent completed with status: {result.status}")
        print("    Tool calls:")
        for log in result.tool_calls:
            print(f"      - {log.tool_name}: {log.result_summary}")

        print("\n[6] Verifying actual file changes...")
        try:
            dockerfile_content = tools.read_file("Dockerfile")
            print("    Dockerfile successfully created by agent.")
            print("    Content snippet:")
            print("\n".join(dockerfile_content.splitlines()[:5]))
        except Exception as e:
            raise AssertionError("Dockerfile was not created by the agent in the real sandbox.") from e

        print("\n[7] Running final analyzer check...")
        final_analysis = tools.run_analyzer()
        final_issues = final_analysis.get("readiness", {}).get("issues", [])
        final_issue_ids = [i.get("id") for i in final_issues]
        
        print(f"    Final issues: {final_issue_ids}")
        assert "DOCKERFILE_MISSING" not in final_issue_ids, "DOCKERFILE_MISSING is still present after agent remediation."

        print("\n" + "=" * 80)
        print("REAL GEMINI REMEDIATION TEST PASSED")
        print("=" * 80)

    except AssertionError as e:
        print("\n" + "=" * 80)
        print(f"ASSERTION FAILED: {e}")
        print("=" * 80)
        sys.exit(1)
    except Exception as e:
        print("\n" + "=" * 80)
        print("TEST ENCOUNTERED AN ERROR")
        print("=" * 80)
        traceback.print_exc()
        sys.exit(1)
    finally:
        if sandbox_id:
            print("\nCleaning up sandbox...")
            try:
                manager.destroy_sandbox(sandbox_id)
                print("Sandbox destroyed.")
            except Exception:
                traceback.print_exc()

if __name__ == "__main__":
    main()
