#!/usr/bin/env python3
"""
scripts/deploy_pair.py
----------------------
AgentCloud Dual-Repository Terminal Deployment Tool

Accepts a frontend AND a backend repository from the terminal, runs autonomous
AI-powered shell testing and repair inside isolated Docker sandboxes, prompts
the user to review and commit the diff, then destroys the sandboxes and deploys
both services as interconnected Docker containers exposed through Traefik and
the Cloudflare Tunnel.

Usage:
    ./agent/bin/python scripts/deploy_pair.py
    ./agent/bin/python scripts/deploy_pair.py \
        --backend  https://github.com/org/backend-repo \
        --frontend https://github.com/org/frontend-repo \
        --backend-slug  my-backend \
        --frontend-slug my-frontend

Environment variables read from .env (or already exported):
    GEMINI_API_KEY          Required for RunAgent
    DOCKER_TESTER_TOKEN     Bearer token for docker-tester service
    DOCKER_TESTER_URL       URL of docker-tester  (default http://localhost:9999)
    APPS_DOMAIN             Traefik/Cloudflare app routing domain
    APPS_PUBLIC_PORT        External port of Traefik (default 8080)
    SANDBOX_IMAGE           Docker image name for the sandbox
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import re
import sys
import time
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# Bootstrap sys.path so repo-scanner and docker-tester packages are importable
# ---------------------------------------------------------------------------
_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / "services" / "repo-scanner"))
sys.path.insert(0, str(_ROOT / "services" / "docker-tester" / "src"))

# Load .env early so env vars are available before imports that read them
def _load_env(path: Path) -> None:
    """Minimal .env loader — does not override already-set variables."""
    if not path.is_file():
        return
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = val

_load_env(_ROOT / ".env")
_load_env(_ROOT / "apps" / "backend" / ".env")

# ---------------------------------------------------------------------------
# Colour helpers
# ---------------------------------------------------------------------------
BOLD  = "\033[1m"
CYAN  = "\033[96m"
GREEN = "\033[92m"
YELLOW= "\033[93m"
RED   = "\033[91m"
DIM   = "\033[2m"
RESET = "\033[0m"


def _banner(title: str) -> None:
    bar = "=" * 70
    print(f"\n{BOLD}{CYAN}{bar}{RESET}")
    print(f"{BOLD}{CYAN}  {title}{RESET}")
    print(f"{BOLD}{CYAN}{bar}{RESET}")


def ok(msg: str)   -> None: print(f"  {GREEN}[✓]{RESET} {msg}")
def warn(msg: str) -> None: print(f"  {YELLOW}[!]{RESET} {msg}")
def fail(msg: str) -> None: print(f"  {RED}[✗]{RESET} {msg}")
def info(msg: str) -> None: print(f"  {DIM}→{RESET}  {msg}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="AgentCloud: test, repair, commit, and deploy two repos end-to-end."
    )
    p.add_argument("--backend",  dest="backend_url",
                   help="Backend repository URL or local path.")
    p.add_argument("--frontend", dest="frontend_url",
                   help="Frontend repository URL or local path.")
    p.add_argument("--backend-slug",  default="",
                   help="Short alphanumeric slug for the backend app (auto-derived if omitted).")
    p.add_argument("--frontend-slug", default="",
                   help="Short alphanumeric slug for the frontend app (auto-derived if omitted).")
    p.add_argument("--backend-port",  type=int, default=0,
                   help="Port the backend listens on (auto-detected if 0).")
    p.add_argument("--frontend-port", type=int, default=0,
                   help="Port the frontend listens on (auto-detected if 0).")
    p.add_argument("--skip-cleanup", action="store_true",
                   help="Keep sandbox containers alive for debugging.")
    p.add_argument("--verbose", action="store_true",
                   help="Enable INFO-level logging.")
    p.add_argument("--no-deploy", action="store_true",
                   help="Run sandbox tests only; skip the final container deployment.")
    p.add_argument("--git-token", default="",
                   help="GitHub personal access token for cloning private repos "
                        "(falls back to GITHUB_TOKEN env var).")
    return p.parse_args()


# ---------------------------------------------------------------------------
# Slug helper
# ---------------------------------------------------------------------------

def _slug(url: str, override: str) -> str:
    if override:
        return re.sub(r"[^a-z0-9-]", "-", override.lower()).strip("-")
    name = url.rstrip("/").rsplit("/", 1)[-1]
    name = re.sub(r"\.git$", "", name)
    return re.sub(r"[^a-z0-9-]", "-", name.lower()).strip("-")[:32] or "app"


def _app_public_url(slug: str) -> str:
    apps_domain = os.environ.get("APPS_DOMAIN", "localhost")
    apps_port = os.environ.get("APPS_PUBLIC_PORT", "")
    apps_scheme = os.environ.get("APPS_SCHEME", "http")
    routing_mode = os.environ.get("APPS_ROUTING_MODE", "subdomain").lower()
    port_suffix = f":{apps_port}" if apps_port else ""

    if routing_mode == "pathprefix":
        return f"{apps_scheme}://{apps_domain}{port_suffix}/apps/{slug}"
    return f"{apps_scheme}://{slug}.{apps_domain}{port_suffix}"


# ---------------------------------------------------------------------------
# Prerequisite check
# ---------------------------------------------------------------------------

def _check_prerequisites() -> None:
    _banner("STEP 0 — PREREQUISITES")

    import subprocess
    result = subprocess.run(["docker", "ps"], capture_output=True)
    if result.returncode != 0:
        fail("Docker daemon is not running. Start Docker and retry.")
        sys.exit(1)
    ok("Docker daemon is running.")

    image = os.environ.get("SANDBOX_IMAGE", "agentcloud-analyzer-sandbox:latest")
    result = subprocess.run(
        ["docker", "images", "-q", image.split(":")[0]], capture_output=True, text=True
    )
    if result.stdout.strip():
        ok(f"Sandbox image found: {image}")
    else:
        warn(f"Sandbox image '{image}' not found — will attempt to build it.")
        _build_sandbox_image()

    gemini_key = os.environ.get("GEMINI_API_KEY", "")
    if gemini_key:
        ok("GEMINI_API_KEY is set.")
    else:
        warn("GEMINI_API_KEY is not set — RunAgent will run in dry-run mode (no AI repair).")


def _build_sandbox_image() -> None:
    import subprocess
    info("Building agentcloud-analyzer-sandbox image …")
    result = subprocess.run(
        ["docker", "build", "-f", "Dockerfile.sandbox",
         "-t", "agentcloud-analyzer-sandbox:latest", "."],
        capture_output=True, text=True, cwd=str(_ROOT)
    )
    if result.returncode != 0:
        fail("Failed to build sandbox image:\n" + result.stderr[-2000:])
        sys.exit(1)
    ok("Sandbox image built successfully.")


# ---------------------------------------------------------------------------
# Sandbox provisioning & cloning
# ---------------------------------------------------------------------------

def _provision_and_clone(repo_url: str, github_token: str) -> tuple[Any, Any, str, str]:
    """
    Create a sandbox, clone the repo, return (manager, tools, sandbox_id, commit_sha).
    """
    from pathlib import Path as _Path
    from sandbox.config import SandboxConfig
    from sandbox.manager import SandboxManager
    from agent.sandbox_tools import SandboxTools

    workspace_root = _Path.home() / "agentcloud_sandboxes"
    workspace_root.mkdir(parents=True, exist_ok=True)

    image = os.environ.get("SANDBOX_IMAGE", "agentcloud-analyzer-sandbox:latest")
    config = SandboxConfig(
        base_image=image,
        workspace_root=str(workspace_root),
        memory_limit=os.environ.get("SANDBOX_MEMORY_LIMIT", "1g"),
        cpu_limit=float(os.environ.get("SANDBOX_CPU_LIMIT", "1.0")),
        setup_commands=[],
    )
    manager = SandboxManager(default_config=config)
    sandbox_id = manager.create_sandbox()
    info(f"Sandbox created: {sandbox_id}")

    tools = SandboxTools(sandbox_id)

    # Build the clone command — support public URLs and local paths
    if repo_url.startswith("http"):
        if github_token:
            clone_url = repo_url.replace("https://", f"https://x-access-token:{github_token}@")
        else:
            clone_url = repo_url
        clone_cmd = (
            f"git clone --depth 50 {clone_url!r} /workspace/repository && "
            f"git config --global --add safe.directory /workspace/repository"
        )
    else:
        # Local directory path: bind-mount content via cp
        clone_cmd = (
            f"cp -a {repo_url!r} /workspace/repository && "
            f"cd /workspace/repository && git init && git add -A && "
            f"git commit -m 'initial snapshot' --allow-empty"
        )

    res = tools._exec_shell(clone_cmd, timeout=240)
    if res.returncode != 0:
        manager.destroy_sandbox(sandbox_id)
        fail(f"Clone failed:\n{res.stderr[-2000:]}")
        sys.exit(1)

    commit_res = tools._exec_shell(
        "cd /workspace/repository && git rev-parse HEAD 2>/dev/null || echo 'unknown'"
    )
    commit_sha = commit_res.stdout.strip() or "unknown"
    ok(f"Cloned at commit: {commit_sha[:12]}")
    return manager, tools, sandbox_id, commit_sha


# ---------------------------------------------------------------------------
# RunAgent phase
# ---------------------------------------------------------------------------

def _run_agent_phase(sandbox_id: str) -> Any:
    """Run the full RunAgent loop. Returns a RunResult."""
    from agent.run_agent import RunAgent

    info("Starting RunAgent (analyse → build → start → health check → repair) …")
    agent = RunAgent(sandbox_id)
    result = agent.run()
    return result, agent


# ---------------------------------------------------------------------------
# Interactive diff review & commit
# ---------------------------------------------------------------------------

def _diff_and_prompt(tools: Any, role: str) -> tuple[str, bool]:
    """Show the git diff and ask user whether to commit. Returns (diff, committed)."""
    _banner(f"REVIEW — {role.upper()} CHANGES")

    diff = tools.git_diff()
    if not diff.strip() or diff.strip() == "--- git status ---":
        ok("No changes were made by the agent.")
        return diff, False

    print(f"\n{BOLD}Agent-generated diff:{RESET}")
    print(diff)
    print()

    while True:
        answer = input(
            f"{BOLD}{YELLOW}Commit the above changes to {role}? [y/N/d]:{RESET} "
        ).strip().lower()
        if answer in ("y", "yes"):
            return diff, True
        if answer in ("n", "no", ""):
            warn("Changes discarded — sandbox will be destroyed without committing.")
            return diff, False
        if answer in ("d", "diff"):
            print(diff)


def _commit_changes(tools: Any, role: str, commit_sha: str) -> bool:
    """Stage all changes and commit them inside the sandbox workspace."""
    info("Staging and committing changes …")
    res = tools._exec_shell(
        "cd /workspace/repository && "
        "git config user.email 'agentcloud@deploy' && "
        "git config user.name 'AgentCloud' && "
        "git add -A && "
        "git diff --cached --quiet || "
        "git commit -m 'fix: autonomous repair by AgentCloud'"
    )
    if res.returncode != 0:
        warn(f"git commit returned non-zero:\n{res.stderr}")
        return False
    new_sha_res = tools._exec_shell("cd /workspace/repository && git rev-parse HEAD")
    new_sha = new_sha_res.stdout.strip()
    ok(f"Committed changes — new HEAD: {new_sha[:12]}")
    return True


# ---------------------------------------------------------------------------
# Docker image build (host-side)
# ---------------------------------------------------------------------------

def _find_workspace_root(sandbox_id: str) -> Path | None:
    """Find the checked-out repository path on the host for this sandbox."""
    base = Path.home() / "agentcloud_sandboxes"
    candidates = [
        base / sandbox_id / "repository",
        base / sandbox_id / "workspace" / "repository",
        base / sandbox_id,
    ]
    for p in candidates:
        if p.is_dir() and (p / ".git").exists():
            return p
        if p.is_dir() and (p / "Dockerfile").exists():
            return p

    # Fuzzy match by prefix
    matches = list(base.glob(f"{sandbox_id}*"))
    for m in matches:
        if (m / "repository").is_dir():
            return m / "repository"
        if m.is_dir():
            return m
    return None


def _ensure_dockerfile(sandbox_id: str, run_result: Any = None, tools: Any = None) -> None:
    """If no Dockerfile exists, synthesize a standard production Dockerfile."""
    workspace_root = _find_workspace_root(sandbox_id)
    has_dockerfile = False

    if tools:
        check = tools._exec_shell("test -f /workspace/repository/Dockerfile")
        has_dockerfile = (check.returncode == 0)
    elif workspace_root:
        has_dockerfile = (workspace_root / "Dockerfile").is_file()

    if has_dockerfile:
        return

    info("No Dockerfile found — generating production Dockerfile based on repo type …")

    is_node = False
    if tools:
        is_node = (tools._exec_shell("test -f /workspace/repository/package.json").returncode == 0)
    elif workspace_root:
        is_node = (workspace_root / "package.json").is_file()

    if is_node:
        content = """FROM node:20-alpine
WORKDIR /app
ENV NODE_ENV=production
ENV PORT=3000
ENV HOSTNAME="0.0.0.0"
COPY package*.json ./
RUN npm install --legacy-peer-deps || npm install
COPY . .
RUN if [ -f .env.production ]; then set -a && . ./.env.production && set +a; elif [ -f .env ]; then set -a && . ./.env && set +a; fi; \
    if grep -q '"build"' package.json; then npm run build; fi
EXPOSE 3000
CMD ["npm", "start"]
"""
    else:
        # Default Python
        start_cmd = '["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]'
        if run_result and getattr(run_result, "start_step", None):
            cmd_str = run_result.start_step.command or ""
            if cmd_str:
                parts = cmd_str.split()
                start_cmd = json.dumps(parts)

        content = f"""FROM python:3.11-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends curl build-essential && rm -rf /var/lib/apt/lists/*
COPY requirements*.txt ./
RUN if [ -f requirements.txt ]; then pip install --no-cache-dir -r requirements.txt; fi
COPY . .
ENV PORT=8000
EXPOSE 8000
CMD {start_cmd}
"""

    written = False
    # Primary: write inside sandbox container as root
    if tools:
        try:
            tools.write_file("Dockerfile", content)
            written = True
        except Exception as exc:
            warn(f"Failed to write Dockerfile via sandbox tools: {exc}")

    # Fallback: write from host (with root container bypass if PermissionError)
    if not written and workspace_root:
        try:
            (workspace_root / "Dockerfile").write_text(content)
            written = True
        except PermissionError:
            import subprocess, shlex
            subprocess.run(
                ["docker", "run", "--rm", "-v", f"{workspace_root}:/w", "alpine",
                 "sh", "-c", f"cat << 'EOF' > /w/Dockerfile\n{content}\nEOF"],
                capture_output=True,
            )
            written = True

    if written:
        ok("Generated production Dockerfile.")


def _build_image(sandbox_id: str, slug: str, run_result: Any = None, tools: Any = None) -> str:
    """
    Build a Docker image from the sandbox repository workspace with live streaming output.
    Returns the image tag.
    """
    import subprocess, hashlib, time as _t

    commit_hash = hashlib.sha256(f"{sandbox_id}:{_t.time()}".encode()).hexdigest()[:12]
    tag = f"agentcloud/app-{slug}:{commit_hash}"
    info(f"Preparing Docker image build: {tag}")

    workspace_root = _find_workspace_root(sandbox_id)
    if not workspace_root or not workspace_root.is_dir():
        warn(f"Could not locate workspace directory for sandbox {sandbox_id}")
        return tag

    _ensure_dockerfile(sandbox_id, run_result, tools=tools)

    print(f"\n{BOLD}{CYAN}--- Building Docker Image ({slug}) ---{RESET}")
    print(f"  {DIM}Context:{RESET} {workspace_root}")
    print(f"  {DIM}Tag:    {RESET} {tag}\n")

    try:
        proc = subprocess.Popen(
            ["docker", "build", "-t", tag, "."],
            cwd=str(workspace_root),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        if proc.stdout:
            for raw in proc.stdout:
                line = raw.rstrip()
                if line:
                    print(f"  {DIM}│{RESET} {line}")
        proc.wait()

        if proc.returncode == 0:
            ok(f"Docker image built successfully: {tag}")
            return tag
        else:
            fail(f"Docker build failed with exit code {proc.returncode}")
            return tag
    except Exception as exc:
        fail(f"Build exception: {exc}")
        return tag


# ---------------------------------------------------------------------------
# Container deployment (interconnected)
# ---------------------------------------------------------------------------

def _deploy_app(
    slug: str,
    image_tag: str,
    port: int,
    env: dict[str, str],
) -> dict[str, Any]:
    """
    Deploy app container on agentcloud-apps network.
    Checks docker-tester HTTP service if available, otherwise runs direct Docker deployment.
    """
    dt_url = os.environ.get("DOCKER_TESTER_URL", "http://localhost:9999")
    dt_token = os.environ.get("DOCKER_TESTER_TOKEN", "")
    public_url = _app_public_url(slug)

    # Check if docker-tester HTTP service is reachable
    dt_available = False
    try:
        import httpx
        r = httpx.get(f"{dt_url}/healthz", timeout=0.3)
        if r.status_code == 200:
            dt_available = True
    except Exception:
        dt_available = False

    if dt_available:
        try:
            import httpx
            headers = {"Authorization": f"Bearer {dt_token}"} if dt_token else {}
            payload = {
                "slug":          slug,
                "image":         image_tag,
                "port":          port,
                "env":           env,
                "deployment_id": slug,
            }
            resp = httpx.post(f"{dt_url}/deploy", json=payload, headers=headers, timeout=120)
            if resp.status_code == 200:
                data = resp.json()
                app_url = data.get("url", public_url)
                ok(f"Deployed '{slug}' via docker-tester → {app_url}")
                return {"slug": slug, "url": app_url, "deployed": True, "via": "docker-tester"}
        except Exception:
            pass

    # Direct host Docker deployment
    return _docker_run_fallback(slug, image_tag, port, env, public_url)


def _docker_run_fallback(
    slug: str,
    image_tag: str,
    port: int,
    env: dict[str, str],
    public_url: str,
) -> dict[str, Any]:
    """Direct docker run on agentcloud-apps network as a fallback."""
    import subprocess

    apps_network = os.environ.get("APPS_NETWORK", "agentcloud-apps")
    apps_domain = os.environ.get("APPS_DOMAIN", "localhost")
    routing_mode = os.environ.get("APPS_ROUTING_MODE", "subdomain").lower()

    # Ensure network exists
    subprocess.run(["docker", "network", "inspect", apps_network],
                   capture_output=True)
    subprocess.run(["docker", "network", "create", apps_network],
                   capture_output=True)

    # Remove stale container
    subprocess.run(["docker", "rm", "-f", f"app-{slug}"], capture_output=True)

    env_args: list[str] = []
    for k, v in env.items():
        env_args.extend(["-e", f"{k}={v}"])

    if routing_mode == "pathprefix":
        rule = f"Host(`{apps_domain}`) && PathPrefix(`/apps/{slug}`)"
        traefik_labels = [
            "--label", "traefik.enable=true",
            "--label", f"traefik.docker.network={apps_network}",
            "--label", f"traefik.http.routers.app-{slug}.rule={rule}",
            "--label", f"traefik.http.routers.app-{slug}.entrypoints=web",
            "--label", f"traefik.http.routers.app-{slug}.middlewares=app-{slug}-strip",
            "--label", f"traefik.http.middlewares.app-{slug}-strip.stripprefixregex.regex=^/apps/{slug}",
            "--label", f"traefik.http.services.app-{slug}.loadbalancer.server.port={port}",
        ]
    else:
        rule = f"Host(`{slug}.{apps_domain}`)"
        traefik_labels = [
            "--label", "traefik.enable=true",
            "--label", f"traefik.docker.network={apps_network}",
            "--label", f"traefik.http.routers.app-{slug}.rule={rule}",
            "--label", f"traefik.http.routers.app-{slug}.entrypoints=web",
            "--label", f"traefik.http.services.app-{slug}.loadbalancer.server.port={port}",
        ]

    agentcloud_labels = [
        "--label", "agentcloud.managed=true",
        "--label", "agentcloud.kind=app",
        "--label", f"agentcloud.app.slug={slug}",
        "--label", f"agentcloud.app.port={port}",
        "--label", f"agentcloud.deployment.id={slug}",
    ]

    cmd = [
        "docker", "run", "-d",
        "--name", f"app-{slug}",
        "--network", apps_network,
        "--restart", "unless-stopped",
        *agentcloud_labels,
        *traefik_labels,
        *env_args,
        image_tag,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode == 0:
        container_id = result.stdout.strip()[:12]
        ok(f"Container launched: app-{slug} ({container_id})")
        return {"slug": slug, "url": public_url, "deployed": True, "via": "docker-run"}
    else:
        fail(f"docker run failed:\n{result.stderr[-1500:]}")
        return {"slug": slug, "url": public_url, "deployed": False, "error": result.stderr}


def _ensure_postgres_db(db_name: str) -> None:
    """Ensure PostgreSQL & Redis containers are on agentcloud-apps and create app database."""
    import subprocess
    subprocess.run(["docker", "network", "connect", "agentcloud-apps", "agentcloud-postgres-1"],
                   capture_output=True)
    subprocess.run(["docker", "network", "connect", "agentcloud-apps", "agentcloud-redis-1"],
                   capture_output=True)
    pg_pass = os.environ.get("POSTGRES_PASSWORD", "AgentCloud123")
    cmd = [
        "docker", "run", "--rm", "--network", "agentcloud-apps",
        "-e", f"PGPASSWORD={pg_pass}",
        "postgres:16-alpine",
        "psql", "-h", "agentcloud-postgres-1", "-U", "agentcloud", "-d", "agentcloud",
        "-tc", f"SELECT 1 FROM pg_database WHERE datname = '{db_name}';",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if "1" not in res.stdout:
        info(f"Creating PostgreSQL database '{db_name}' …")
        subprocess.run([
            "docker", "run", "--rm", "--network", "agentcloud-apps",
            "-e", f"PGPASSWORD={pg_pass}",
            "postgres:16-alpine",
            "psql", "-h", "agentcloud-postgres-1", "-U", "agentcloud", "-d", "agentcloud",
            "-c", f"CREATE DATABASE {db_name};",
        ], capture_output=True)
        ok(f"Database '{db_name}' ready.")


# ---------------------------------------------------------------------------
# Health verification
# ---------------------------------------------------------------------------

def _wait_healthy(url: str, slug: str, port: int, timeout: int = 60) -> bool:
    """Poll the app until it responds on Traefik or in-network."""
    import urllib.request, urllib.error, subprocess

    apps_domain = os.environ.get("APPS_DOMAIN", "localhost")
    routing_mode = os.environ.get("APPS_ROUTING_MODE", "subdomain").lower()
    deadline = time.time() + timeout
    info(f"Waiting for {slug} to respond at {url} …")

    if routing_mode == "pathprefix":
        probe_path = f"/apps/{slug}/"
        host_hdr = apps_domain
    else:
        probe_path = "/"
        host_hdr = f"{slug}.{apps_domain}"

    while time.time() < deadline:
        # Probe 1: Traefik local port 8080 with Host header
        try:
            req = urllib.request.Request(
                f"http://localhost:8080{probe_path}",
                headers={"Host": host_hdr},
            )
            code = urllib.request.urlopen(req, timeout=2).status
            if code < 500:
                ok(f"{slug} is healthy via Traefik (HTTP {code})")
                return True
        except urllib.error.HTTPError as e:
            if e.code < 500:
                ok(f"{slug} is healthy via Traefik (HTTP {e.code})")
                return True
        except Exception:
            pass

        # Probe 2: In-container direct check on agentcloud-apps network
        check = subprocess.run(
            ["docker", "exec", f"app-{slug}", "sh", "-c",
             f"curl -s -o /dev/null -w '%{{http_code}}' http://localhost:{port}/ 2>/dev/null || "
             f"wget -qO- http://localhost:{port}/ >/dev/null && echo 200 || echo 000"],
            capture_output=True, text=True
        )
        out = check.stdout.strip()
        if out in ("200", "301", "302", "404"):
            ok(f"{slug} is healthy inside container (HTTP {out})")
            return True

        # Probe 3: Public URL
        try:
            code = urllib.request.urlopen(url, timeout=2).status
            if code < 500:
                ok(f"{slug} is healthy on public URL (HTTP {code})")
                return True
        except urllib.error.HTTPError as e:
            if e.code < 500:
                ok(f"{slug} is healthy on public URL (HTTP {e.code})")
                return True
        except Exception:
            pass

        time.sleep(2)

    warn(f"{slug} did not respond within {timeout}s — check container logs.")
    return False


# ---------------------------------------------------------------------------
# Final summary
# ---------------------------------------------------------------------------

def _print_summary(
    backend_slug: str,
    frontend_slug: str,
    backend_result: dict,
    frontend_result: dict,
    backend_healthy: bool,
    frontend_healthy: bool,
) -> None:
    _banner("DEPLOYMENT SUMMARY")

    apps_domain = os.environ.get("APPS_DOMAIN", "localhost")
    apps_port   = os.environ.get("APPS_PUBLIC_PORT", "8080")
    apps_scheme = os.environ.get("APPS_SCHEME", "http")

    rows = [
        ("Backend",  backend_slug,  backend_result.get("url", ""),  backend_healthy),
        ("Frontend", frontend_slug, frontend_result.get("url", ""), frontend_healthy),
    ]

    for role, slug, url, healthy in rows:
        status = f"{GREEN}HEALTHY{RESET}" if healthy else f"{YELLOW}CHECK LOGS{RESET}"
        print(f"  {BOLD}{role:<10}{RESET} app-{slug:<20} {url:<50} [{status}]")

    print()
    t_port = apps_port or "8080"
    print(f"  {DIM}Traefik:    http://localhost:{t_port}/{RESET}")
    print(f"  {DIM}Cloudflare: Routes configured via Cloudflare Tunnel dashboard{RESET}")
    print()
    if backend_healthy and frontend_healthy:
        print(f"  {BOLD}{GREEN}★  Both services are live and interconnected.{RESET}")
    else:
        print(f"  {BOLD}{YELLOW}⚠  One or more services may need attention.{RESET}")
        print(f"     docker logs app-{backend_slug}")
        print(f"     docker logs app-{frontend_slug}")
    print()


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> int:
    args = _parse_args()

    if args.verbose:
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        )
    else:
        logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")

    print(f"\n{BOLD}{'=' * 70}{RESET}")
    print(f"{BOLD}  AgentCloud — Dual Repository Deployment Tool{RESET}")
    print(f"{BOLD}{'=' * 70}{RESET}")

    # ── 0. Prerequisites ────────────────────────────────────────────────────
    _check_prerequisites()

    # ── Gather repository URLs ───────────────────────────────────────────────
    _banner("STEP 1 — REPOSITORY INPUT")

    backend_url = args.backend_url or input(
        f"\n{BOLD}  Backend  repository URL or path: {RESET}"
    ).strip()
    frontend_url = args.frontend_url or input(
        f"{BOLD}  Frontend repository URL or path: {RESET}"
    ).strip()

    if not backend_url or not frontend_url:
        fail("Both backend and frontend URLs are required.")
        return 1

    backend_slug  = _slug(backend_url,  args.backend_slug)
    frontend_slug = _slug(frontend_url, args.frontend_slug)
    github_token  = args.git_token or os.environ.get("GITHUB_TOKEN", "")

    print()
    info(f"Backend  slug : {backend_slug}")
    info(f"Frontend slug : {frontend_slug}")

    # ─────────────────────────────────────────────────────────────────────────
    # Phase 1: BACKEND Sandbox
    # ─────────────────────────────────────────────────────────────────────────
    _banner("PHASE 1 — BACKEND: Sandbox Test & AI Repair")

    be_manager = be_tools = be_sandbox_id = be_commit_sha = None
    be_port = args.backend_port or 8000
    be_image_tag = ""
    be_committed = False

    try:
        be_manager, be_tools, be_sandbox_id, be_commit_sha = _provision_and_clone(
            backend_url, github_token
        )

        be_result, be_agent = _run_agent_phase(be_sandbox_id)

        if be_result.health_ok:
            ok("Backend passed health check.")
        else:
            warn(f"Backend health check not confirmed: {be_result.error_summary or 'see logs'}")

        # Auto-detect port from RunAgent discovery
        if be_result.start_step and args.backend_port == 0:
            disc = getattr(be_result, "discovery", {}) or {}
            plan = disc.get("plan") or {}
            detected_port = plan.get("port") or 8000
            be_port = int(detected_port)
            info(f"Auto-detected backend port: {be_port}")

        # Ensure Dockerfile exists before review and unlock permissions
        _ensure_dockerfile(be_sandbox_id, be_result, tools=be_tools)
        be_tools._exec_shell("chmod -R a+rwX /workspace/repository 2>/dev/null || true")

        # --- User review & commit ---
        be_diff, be_committed = _diff_and_prompt(be_tools, "backend")
        if be_committed:
            _commit_changes(be_tools, "backend", be_commit_sha)

        # --- Build image (before destroying sandbox) ---
        if not args.no_deploy:
            be_image_tag = _build_image(be_sandbox_id, backend_slug, be_result, tools=be_tools)

    finally:
        # Destroy backend sandbox
        if be_manager and be_sandbox_id and not args.skip_cleanup:
            _banner("Destroying backend sandbox …")
            try:
                be_manager.destroy_sandbox(be_sandbox_id)
                ok(f"Backend sandbox '{be_sandbox_id}' destroyed.")
            except Exception as exc:
                warn(f"Could not destroy backend sandbox: {exc}")
        elif args.skip_cleanup and be_sandbox_id:
            info(f"--skip-cleanup: backend sandbox '{be_sandbox_id}' kept alive.")

    # ─────────────────────────────────────────────────────────────────────────
    # Phase 2: FRONTEND Sandbox
    # ─────────────────────────────────────────────────────────────────────────
    _banner("PHASE 2 — FRONTEND: Sandbox Test & AI Repair")

    apps_domain = os.environ.get("APPS_DOMAIN", "localhost")
    apps_port   = os.environ.get("APPS_PUBLIC_PORT", "8080")
    apps_scheme = os.environ.get("APPS_SCHEME", "http")

    # Compute backend's internal (container-to-container) and public URLs
    be_internal_url = f"http://app-{backend_slug}:{be_port}"
    be_public_url   = _app_public_url(backend_slug)
    fe_public_url   = _app_public_url(frontend_slug)

    fe_manager = fe_tools = fe_sandbox_id = fe_commit_sha = None
    fe_port = args.frontend_port or 3000
    fe_image_tag = ""
    fe_committed = False

    try:
        fe_manager, fe_tools, fe_sandbox_id, fe_commit_sha = _provision_and_clone(
            frontend_url, github_token
        )

        # Inject backend connection variables into the sandbox environment
        # before running the agent so the agent can use them in config files
        info("Injecting backend connection config into sandbox …")
        _inject_backend_config(fe_tools, be_internal_url, be_public_url, backend_slug)

        fe_result, fe_agent = _run_agent_phase(fe_sandbox_id)

        if fe_result.health_ok:
            ok("Frontend passed health check.")
        else:
            warn(f"Frontend health check not confirmed: {fe_result.error_summary or 'see logs'}")

        if fe_result.start_step and args.frontend_port == 0:
            disc = getattr(fe_result, "discovery", {}) or {}
            plan = disc.get("plan") or {}
            detected_port = plan.get("port") or 3000
            fe_port = int(detected_port)
            info(f"Auto-detected frontend port: {fe_port}")

        # Ensure Dockerfile exists before review and unlock permissions
        _ensure_dockerfile(fe_sandbox_id, fe_result, tools=fe_tools)
        fe_tools._exec_shell("chmod -R a+rwX /workspace/repository 2>/dev/null || true")

        fe_diff, fe_committed = _diff_and_prompt(fe_tools, "frontend")
        if fe_committed:
            _commit_changes(fe_tools, "frontend", fe_commit_sha)

        if not args.no_deploy:
            fe_image_tag = _build_image(fe_sandbox_id, frontend_slug, fe_result, tools=fe_tools)

    finally:
        if fe_manager and fe_sandbox_id and not args.skip_cleanup:
            _banner("Destroying frontend sandbox …")
            try:
                fe_manager.destroy_sandbox(fe_sandbox_id)
                ok(f"Frontend sandbox '{fe_sandbox_id}' destroyed.")
            except Exception as exc:
                warn(f"Could not destroy frontend sandbox: {exc}")
        elif args.skip_cleanup and fe_sandbox_id:
            info(f"--skip-cleanup: frontend sandbox '{fe_sandbox_id}' kept alive.")

    # ─────────────────────────────────────────────────────────────────────────
    # Phase 3: DEPLOY — Interconnected containers
    # ─────────────────────────────────────────────────────────────────────────
    if args.no_deploy:
        _banner("SKIPPING DEPLOYMENT (--no-deploy)")
        ok("Sandbox phases complete. No containers deployed.")
        return 0

    _banner("PHASE 3 — INTERCONNECTED DEPLOYMENT")

    db_name = backend_slug.replace("-", "_")
    _ensure_postgres_db(db_name)
    pg_pass = os.environ.get("POSTGRES_PASSWORD", "AgentCloud123")

    # Backend env — CORS should allow the frontend domain
    be_env = {
        "PORT": str(be_port),
        "BACKEND_CORS_ORIGINS": f"{be_public_url},{fe_public_url}",
        "CORS_ORIGINS": f"{be_public_url},{fe_public_url}",
        "POSTGRES_HOST": "agentcloud-postgres-1",
        "POSTGRES_PORT": "5432",
        "POSTGRES_USER": "agentcloud",
        "POSTGRES_PASSWORD": pg_pass,
        "POSTGRES_DB": db_name,
        "DATABASE_URL": f"postgresql://agentcloud:{pg_pass}@agentcloud-postgres-1:5432/{db_name}",
        "SECRET_KEY": "agentcloud-app-secret-key",
        "JWT_SECRET": "agentcloud-app-secret-key",
        "REDIS_URL": "redis://agentcloud-redis-1:6379/0",
    }
    # Strip empty values
    be_env = {k: v for k, v in be_env.items() if v}

    info(f"Deploying backend ({backend_slug}) on port {be_port} …")
    be_deploy_result = _deploy_app(backend_slug, be_image_tag, be_port, be_env)

    # Frontend env — points to the backend
    fe_env = {
        "PORT": str(fe_port),
        # Next.js / Vite / CRA / Angular env var conventions
        "NEXT_PUBLIC_API_URL": be_public_url,
        "NEXT_PUBLIC_GRAPHQL_URL": f"{be_public_url}/graphql",
        "GRAPHQL_URL": f"{be_public_url}/graphql",
        "VITE_API_URL": be_public_url,
        "REACT_APP_API_URL": be_public_url,
        "API_URL": be_public_url,
        # Server-side (SSR) uses internal Docker network URL
        "BACKEND_URL": be_internal_url,
        "INTERNAL_API_URL": be_internal_url,
    }

    info(f"Deploying frontend ({frontend_slug}) on port {fe_port} …")
    fe_deploy_result = _deploy_app(frontend_slug, fe_image_tag, fe_port, fe_env)

    # ── Health checks ────────────────────────────────────────────────────────
    _banner("STEP 4 — HEALTH VERIFICATION")
    be_healthy = _wait_healthy(be_deploy_result.get("url", ""), backend_slug, be_port)
    fe_healthy = _wait_healthy(fe_deploy_result.get("url", ""), frontend_slug, fe_port)

    _print_summary(
        backend_slug, frontend_slug,
        be_deploy_result, fe_deploy_result,
        be_healthy, fe_healthy,
    )

    return 0 if (be_healthy and fe_healthy) else 1


# ---------------------------------------------------------------------------
# Helper: inject backend connection variables into the frontend sandbox
# ---------------------------------------------------------------------------

def _inject_backend_config(
    tools: Any,
    be_internal_url: str,
    be_public_url: str,
    backend_slug: str,
) -> None:
    """
    Write / merge a .env file inside the frontend sandbox so the RunAgent
    discovers the correct backend URLs when it analyses the project.
    """
    env_vars = {
        "NEXT_PUBLIC_API_URL": be_public_url,
        "NEXT_PUBLIC_GRAPHQL_URL": f"{be_public_url}/graphql",
        "GRAPHQL_URL": f"{be_public_url}/graphql",
        "VITE_API_URL": be_public_url,
        "REACT_APP_API_URL": be_public_url,
        "API_URL": be_public_url,
        "BACKEND_URL": be_internal_url,
        "INTERNAL_API_URL": be_internal_url,
    }

    # Read any existing .env.local or .env
    existing = ""
    for fname in (".env.production", ".env.local", ".env"):
        try:
            res = tools._exec_shell(f"cat /workspace/repository/{fname} 2>/dev/null || true")
            if res.stdout:
                existing = res.stdout
                break
        except Exception:
            pass

    new_lines = [f"# --- Injected by AgentCloud deploy_pair.py ---"]
    existing_keys = {
        line.split("=")[0].strip()
        for line in (existing or "").splitlines()
        if "=" in line and not line.startswith("#")
    }
    for k, v in env_vars.items():
        if k not in existing_keys:
            new_lines.append(f"{k}={v}")

    new_lines.append("# --- End AgentCloud injection ---")
    injection = "\n".join(new_lines) + "\n"

    # Write cleanly to .env, .env.production, and .env.local
    for env_target in (".env", ".env.production", ".env.local"):
        tools._exec_shell(
            f"cat << 'EOF' >> /workspace/repository/{env_target}\n{injection}EOF"
        )
    info("Backend env vars injected into frontend sandbox (.env, .env.production, .env.local).")


if __name__ == "__main__":
    sys.exit(main())

