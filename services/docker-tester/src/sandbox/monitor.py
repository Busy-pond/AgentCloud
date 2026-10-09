"""
monitor.py
----------
Multi-sandbox live observability monitor for AgentCloud.
Watches all active sandbox containers simultaneously and displays
real-time CPU, Memory, PIDs, and threshold resource warnings.

Usage:
  From AgentCloud root (Bash):
      python services/docker-tester/src/sandbox/monitor.py

  From AgentCloud root (PowerShell):
      py services/docker-tester/src/sandbox/monitor.py

  From services/docker-tester directory:
      python src/sandbox/monitor.py
"""

import sys
import time
from pathlib import Path

# Automatically add services/docker-tester/src to sys.path so no manual PYTHONPATH is required
current_dir = Path(__file__).resolve().parent
src_dir = current_dir.parent
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

try:
    import docker
except ImportError:
    print("[!] Docker SDK not found. Install with: pip install docker")
    sys.exit(1)

from sandbox.observability.metrics_collector import MetricsCollector
from sandbox.observability.warning_engine import WarningEngine


def main():
    try:
        client = docker.from_env()
        client.ping()
    except Exception as e:
        print(f"[!] Could not connect to Docker daemon: {e}")
        print("    Ensure Docker Desktop / Docker daemon is running.")
        sys.exit(1)

    engine = WarningEngine()

    print("Starting AgentCloud Multi-Sandbox Monitor (Ctrl+C to exit)...")
    time.sleep(0.5)

    try:
        while True:
            # Query all active sandbox containers
            boxes = [
                c for c in client.containers.list(filters={"status": "running"})
                if c.name.startswith("sbx-cnt-")
            ]

            # Clear terminal screen (ANSI escape code works in Bash, PowerShell, and modern terminals)
            print("\033[H\033[J", end="")

            print("=" * 72)
            print(f" AGENTCLOUD OBSERVABILITY: {len(boxes)} ACTIVE SANDBOX(ES)")
            print(f" Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())}")
            print("=" * 72)

            if not boxes:
                print("\n  [i] No active sandboxes detected.")
                print("      Waiting for sandboxes to start (sbx-cnt-*)...")
                print("      Start a sandbox in another terminal using:")
                print("        py services/docker-tester/src/sandbox/test_sandbox.py\n")
            else:
                for c in boxes:
                    sid = c.name.replace("sbx-cnt-", "")
                    try:
                        m = MetricsCollector.collect_from_container(sid, c)
                        cpu = f"{m.cpu.percent:.1f}%" if m.cpu.percent is not None else "0.0%"
                        mem_mb = (m.memory.usage_bytes / (1024 * 1024)) if m.memory.usage_bytes else 0.0
                        mem_limit_mb = (m.memory.limit_bytes / (1024 * 1024)) if m.memory.limit_bytes else 0.0
                        mem = f"{mem_mb:.1f}MB"
                        pids = m.processes.count or 0
                        warns = engine.evaluate(m)
                        alert = f" [!] {warns[0].message}" if warns else ""

                        print(f"[{sid[:16]:<16}] CPU: {cpu:>6} | MEM: {mem:>8} / {mem_limit_mb:.0f}MB | PIDs: {pids:>3}{alert}")
                    except Exception as e:
                        print(f"[{sid[:16]:<16}] Telemetry error: {e}")

            print("=" * 72)
            print("Press Ctrl+C to stop monitoring.")
            time.sleep(1)

    except KeyboardInterrupt:
        print("\n\nMonitor stopped.")


if __name__ == "__main__":
    main()
