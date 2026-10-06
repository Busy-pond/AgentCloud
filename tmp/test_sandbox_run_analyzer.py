import sys
import traceback
from pathlib import Path

sys.path.insert(0, "services/docker-tester/src")
sys.path.insert(0, "services/repo-scanner")

from sandbox.manager import SandboxManager
from agent.sandbox_tools import SandboxTools


from sandbox.config import SandboxConfig
WORKSPACE_ROOT = "/home/mldom/agentcloud_sandboxes"
Path(WORKSPACE_ROOT).mkdir(parents=True, exist_ok=True)
config = SandboxConfig(
    base_image="agentcloud-analyzer-sandbox",
    workspace_root=WORKSPACE_ROOT,
    setup_commands=[],  # image already has git
)
manager = SandboxManager(default_config=config)
sandbox_id = None


try:
    print("=" * 80)
    print("AGENTCLOUD REAL ANALYZER INTEGRATION TEST")
    print("=" * 80)

    # ------------------------------------------------------------------
    # 1. CREATE SANDBOX
    # ------------------------------------------------------------------
    print("\n[1] Creating sandbox...")

    sandbox_id = manager.create_sandbox()

    print(f"    Sandbox ID: {sandbox_id}")

    # ------------------------------------------------------------------
    # 2. UPLOAD DELIBERATELY BROKEN REPOSITORY
    # ------------------------------------------------------------------
    print("\n[2] Uploading test repository...")

    files = {
        "repository/app.py": (
            "def main():\n"
            "    print(message)\n"
            "\n"
            "if __name__ == '__main__':\n"
            "    main()\n"
        ),

        "repository/README.md": (
            "# AgentCloud Analyzer Test\n"
        ),
    }

    for path, content in files.items():
        manager.upload_file(
            sandbox_id,
            content,
            path,
        )

        print(f"    uploaded: {path}")

    # ------------------------------------------------------------------
    # 3. VERIFY REPOSITORY
    # ------------------------------------------------------------------
    print("\n[3] Verifying repository inside sandbox...")

    result = manager.execute_in_sandbox(
        sandbox_id,
        "find /workspace/repository -type f -print | sort",
    )

    print(result.stdout)

    assert result.exit_code == 0

    assert "/workspace/repository/app.py" in result.stdout
    assert "/workspace/repository/README.md" in result.stdout

    print("    PASS")

    # ------------------------------------------------------------------
    # 4. CREATE SANDBOXTOOLS
    # ------------------------------------------------------------------
    print("\n[4] Creating SandboxTools...")

    tools = SandboxTools(sandbox_id)

    print("    PASS")

    # ------------------------------------------------------------------
    # 5. VERIFY ANALYZER LOCATION
    # ------------------------------------------------------------------
    print("\n[5] Checking analyzer inside sandbox...")

    result = manager.execute_in_sandbox(
        sandbox_id,
        "ls -la /opt/agentcloud/analyzer/ 2>&1",
    )

    print(result.stdout)

    if result.stderr:
        print("stderr:")
        print(result.stderr)

    print(f"exit_code: {result.exit_code}")

    # ------------------------------------------------------------------
    # 6. RUN ANALYZER THROUGH SANDBOXTOOLS
    # ------------------------------------------------------------------
    print("\n[6] Running SandboxTools.run_analyzer()...")

    analyzer_result = tools.run_analyzer()

    print("\nAnalyzer result:")
    print("-" * 80)

    print(analyzer_result)

    print("-" * 80)

    # ------------------------------------------------------------------
    # 7. BASIC RESULT VALIDATION
    # ------------------------------------------------------------------
    print("\n[7] Validating analyzer response...")

    assert analyzer_result is not None

    assert isinstance(analyzer_result, dict), (
        f"Expected dict, got {type(analyzer_result)}"
    )

    print("    Result type: dict")

    print("\n    Result keys:")

    for key in analyzer_result.keys():
        print(f"      - {key}")

    print("\n    PASS")

    # ------------------------------------------------------------------
    # SUCCESS
    # ------------------------------------------------------------------
    print("\n" + "=" * 80)
    print("REAL ANALYZER INTEGRATION TEST PASSED")
    print("=" * 80)


except Exception:
    print("\n" + "=" * 80)
    print("REAL ANALYZER INTEGRATION TEST FAILED")
    print("=" * 80)

    traceback.print_exc()


finally:
    if sandbox_id:
        print("\nCleaning up sandbox...")

        try:
            manager.destroy_sandbox(sandbox_id)
            print("Sandbox destroyed.")
        except Exception:
            traceback.print_exc()