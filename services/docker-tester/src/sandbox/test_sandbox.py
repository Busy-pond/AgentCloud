from sandbox import SandboxManager
import time


manager = SandboxManager()

sandbox_id = manager.create_sandbox()

print()
print("=" * 60)
print("SANDBOX IS RUNNING")
print("=" * 60)
print(f"Sandbox ID: {sandbox_id}")
print()
print("Open another terminal and run:")
print("  docker ps")
print()
print("Then inspect the container with:")
print(f"  docker ps --filter name={sandbox_id}")
print()
print("Press Ctrl+C here when you are finished inspecting.")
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