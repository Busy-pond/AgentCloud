"""
test_sandbox.py
---------------
Smoke-test for the agentcloud-analyzer-sandbox image.

Steps:
  1. Create a sandbox using the custom image.
  2. Exec `ls /opt/agentcloud/analyzer` to verify the analyzer is baked in.
  3. Keep the container alive so you can inspect it manually.
  4. Destroy on Ctrl-C.

Run from docker-tester root:
    $env:PYTHONPATH="src"; py src/sandbox/test_sandbox.py
"""

import time
from sandbox import SandboxManager
from sandbox.config import SandboxConfig

def main():
    # ── Use the custom analyzer image ───────────────────────────────────────────
    config = SandboxConfig(base_image="agentcloud-analyzer-sandbox")
    manager = SandboxManager(default_config=config)

    print()
    print("Creating sandbox...")
    sandbox_id = manager.create_sandbox()

    print()
    print("=" * 60)
    print("SANDBOX IS RUNNING")
    print("=" * 60)
    print(f"Sandbox ID : {sandbox_id}")
    print(f"Image      : {config.base_image}")
    print()

    # ── Sanity-check: verify the analyzer is inside the container ───────────────
    print("── Verifying /opt/agentcloud/analyzer inside container ──")
    result = manager.execute_in_sandbox(
        sandbox_id,
        command=["ls", "-la", "/opt/agentcloud/analyzer"],
    )
    if result.exit_code == 0:
        print("✓ Analyzer files found:\n")
        print(result.stdout)
    else:
        print("✗ Could not list analyzer files!")
        print(result.stderr)

    print()
    print("── Verifying /workspace/repository exists ──")
    result2 = manager.execute_in_sandbox(
        sandbox_id,
        command=["ls", "-la", "/workspace"],
    )
    if result2.exit_code == 0:
        print("✓ Workspace:\n")
        print(result2.stdout)
    else:
        print("✗ Could not list /workspace!")
        print(result2.stderr)

    print()
    print("=" * 60)
    print("Inspect the running container manually:")
    print(f"  docker exec -it sbx-cnt-{sandbox_id} /bin/sh")
    print()
    print("Press Ctrl+C to destroy the sandbox.")
    print("=" * 60)

    try:
        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        print()
        print("Stopping sandbox...")

    finally:
        manager.destroy_sandbox(sandbox_id)
        print("Sandbox destroyed.")

if __name__ == "__main__":
    main()