"""Running built images: smoke tests on an internal network, long-lived app containers, and
the Traefik route table that publishes them at https://<slug>.<APPS_DOMAIN>.
"""

from __future__ import annotations

import concurrent.futures
import json
import logging
import re
import shutil
import time
import uuid
from pathlib import Path
from typing import Any, Callable, Iterator, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from sandbox.config import parse_memory_to_bytes
from settings import TesterSettings

logger = logging.getLogger("agentcloud.docker_tester.app_runtime")

SLUG_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,40}[a-z0-9])?$")
ENV_KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,127}$")
LABEL_KIND = "agentcloud.kind"
LABEL_SLUG = "agentcloud.app.slug"
LABEL_DEPLOYMENT = "agentcloud.deployment.id"
LABEL_PORT = "agentcloud.app.port"

# Runs inside the analyzer sandbox image (it has python). Exits 0 with {"port", "status"} as
# soon as any candidate port answers HTTP with a status below 500.
PROBE_SCRIPT = r"""
import json, sys, time, urllib.error, urllib.request
host, ports, deadline = sys.argv[1], json.loads(sys.argv[2]), time.time() + float(sys.argv[3])
while time.time() < deadline:
    for port in ports:
        try:
            code = urllib.request.urlopen(f"http://{host}:{port}/", timeout=2).status
        except urllib.error.HTTPError as exc:
            code = exc.code
        except Exception:
            continue
        if code < 500:
            print(json.dumps({"port": port, "status": code}))
            sys.exit(0)
    time.sleep(1)
sys.exit(1)
"""


class AppRuntimeConfig(BaseModel):
    """Limits and hardening for user app containers (separate from SandboxConfig)."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    cpu_limit: float = Field(default=0.5, gt=0.0)
    memory_limit: str | int = "512m"
    pids_limit: int = Field(default=256, gt=0)
    run_as_user: str | None = "10001:10001"
    restart_policy: Literal["unless-stopped", "no", "always", "on-failure"] = "unless-stopped"

    @field_validator("memory_limit")
    @classmethod
    def _valid_memory(cls, value: str | int) -> str | int:
        parse_memory_to_bytes(value)
        return value

    @classmethod
    def from_settings(cls, settings: TesterSettings, **overrides: Any) -> "AppRuntimeConfig":
        values = {
            "cpu_limit": settings.app_cpu_limit,
            "memory_limit": settings.app_memory_limit,
            "pids_limit": settings.app_pids_limit,
            "run_as_user": settings.app_run_as_user,
        }
        values.update(overrides)
        return cls(**values)

    def container_kwargs(self) -> dict[str, Any]:
        kwargs: dict[str, Any] = {
            "nano_cpus": int(self.cpu_limit * 1_000_000_000),
            "mem_limit": parse_memory_to_bytes(self.memory_limit),
            "pids_limit": self.pids_limit,
            "privileged": False,
            "security_opt": ["no-new-privileges:true"],
            "cap_drop": ["ALL"],
        }
        if self.run_as_user:
            kwargs["user"] = self.run_as_user
        if self.restart_policy != "no":
            kwargs["restart_policy"] = {"Name": self.restart_policy}
        return kwargs


def validate_env(env: dict[str, str] | None) -> dict[str, str]:
    env = env or {}
    for key, value in env.items():
        if not ENV_KEY_RE.match(key) or not isinstance(value, str):
            raise ValueError(f"Invalid environment variable name: {key!r}")
    return env


def validate_slug(slug: str) -> str:
    if not SLUG_RE.match(slug or ""):
        raise ValueError("slug must be lowercase letters, digits and dashes (max 42 chars)")
    return slug


def _remove_quietly(obj: Any) -> None:
    if obj is None:
        return
    try:
        obj.remove(force=True) if hasattr(obj, "kill") else obj.remove()
    except Exception:
        pass


class AppTester:
    """Starts the image on an isolated internal network and checks it actually serves."""

    def __init__(self, client_provider: Callable[[], Any], settings: TesterSettings) -> None:
        self._client_provider = client_provider
        self.settings = settings

    def run(
        self,
        *,
        image: str,
        env: dict[str, str] | None = None,
        port: int | None = None,
        exposed_ports: list[int] | None = None,
        test_command: str | None = None,
        deployment_id: str = "",
    ) -> dict[str, Any]:
        env = validate_env(env)
        candidates: list[int] = []
        for p in [port, *(exposed_ports or []), *self.settings.probe_ports]:
            if p and int(p) not in candidates:
                candidates.append(int(p))

        client = self._client_provider()
        run_id = uuid.uuid4().hex[:10]
        labels = {"agentcloud.managed": "true", LABEL_KIND: "test", LABEL_DEPLOYMENT: deployment_id}
        started = time.monotonic()
        network = app = probe = None
        logs = ""
        try:
            network = client.networks.create(
                f"agc-test-{run_id}", driver="bridge", internal=True, labels=labels
            )
            runtime = AppRuntimeConfig.from_settings(self.settings, restart_policy="no")
            app = client.containers.run(
                image,
                name=f"agc-test-{run_id}",
                detach=True,
                network=network.name,
                environment=env,
                labels=labels,
                **runtime.container_kwargs(),
            )
            probe = client.containers.run(
                self.settings.sandbox_image,
                command=["python", "-c", PROBE_SCRIPT, app.name, json.dumps(candidates), str(self.settings.test_timeout_seconds)],
                name=f"agc-probe-{run_id}",
                detach=True,
                network=network.name,
                labels={**labels, LABEL_KIND: "probe"},
                mem_limit=parse_memory_to_bytes("128m"),
                user="65534:65534",
                security_opt=["no-new-privileges:true"],
                cap_drop=["ALL"],
            )
            outcome = self._await_ready(app, probe)
            if outcome["passed"] and test_command:
                outcome = self._run_test_command(app, test_command, outcome)
            logs = self._logs(app)
            outcome.update({"logs": logs, "duration": round(time.monotonic() - started, 2)})
            return outcome
        except Exception as exc:
            logger.warning("app test errored", extra={"deployment_id": deployment_id, "error": str(exc)})
            return {
                "passed": False,
                "failure_reason": f"Could not start the container: {exc}",
                "logs": logs or self._logs(app),
                "duration": round(time.monotonic() - started, 2),
            }
        finally:
            _remove_quietly(probe)
            _remove_quietly(app)
            _remove_quietly(network)

    def _await_ready(self, app: Any, probe: Any) -> dict[str, Any]:
        deadline = time.monotonic() + self.settings.test_timeout_seconds + 5
        while time.monotonic() < deadline:
            app.reload()
            state = app.attrs.get("State", {})
            if app.status in {"exited", "dead"}:
                return {
                    "passed": False,
                    "failure_reason": f"Container exited with code {state.get('ExitCode')} during startup",
                }
            if (state.get("Health") or {}).get("Status") == "healthy":
                return {"passed": True, "port": None, "check": "healthcheck"}
            probe.reload()
            if probe.status == "exited":
                code = probe.attrs.get("State", {}).get("ExitCode")
                if code == 0:
                    found = json.loads(probe.logs(stdout=True, stderr=False).decode().strip().splitlines()[-1])
                    return {"passed": True, "port": found["port"], "http_status": found["status"], "check": "http"}
                return {"passed": False, "failure_reason": "The app never answered HTTP (<500) on any candidate port"}
            time.sleep(1)
        return {"passed": False, "failure_reason": f"No healthy response within {self.settings.test_timeout_seconds}s"}

    def _run_test_command(self, app: Any, command: str, outcome: dict[str, Any]) -> dict[str, Any]:
        executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
        future = executor.submit(app.exec_run, ["sh", "-c", command], demux=True)
        try:
            result = future.result(timeout=self.settings.test_timeout_seconds)
        except concurrent.futures.TimeoutError:
            return {**outcome, "passed": False, "failure_reason": "Test command timed out"}
        finally:
            executor.shutdown(wait=False, cancel_futures=True)
        stdout, stderr = result.output or (b"", b"")
        output = ((stdout or b"") + (stderr or b"")).decode("utf-8", errors="replace")[-20_000:]
        if result.exit_code != 0:
            return {**outcome, "passed": False, "failure_reason": f"Test command exited {result.exit_code}", "test_output": output}
        return {**outcome, "test_output": output}

    @staticmethod
    def _logs(container: Any) -> str:
        if container is None:
            return ""
        try:
            return container.logs(tail=300).decode("utf-8", errors="replace")
        except Exception:
            return ""


class AppDeployer:
    """Long-lived app containers named ``app-<slug>`` on the shared apps network."""

    def __init__(self, client_provider: Callable[[], Any], settings: TesterSettings) -> None:
        self._client_provider = client_provider
        self.settings = settings

    @property
    def client(self) -> Any:
        return self._client_provider()

    def router_labels(self, slug: str, port: int) -> dict[str, str]:
        """Build Traefik routing labels for a deployed app container.

        Supports two routing modes controlled by the ``APPS_ROUTING_MODE``
        environment variable (read at construction time via settings):
        - ``subdomain`` (default): ``Host(`<slug>.<apps_domain>`)``
        - ``pathprefix``:          ``Host(`<apps_domain>`) && PathPrefix(`/<slug>`)``

        The pathprefix mode is useful when Cloudflare Tunnel only has a single
        hostname (e.g., ``apps.agentcloud.kiitroboticsociety.in``) and wildcard
        subdomains are not configured.
        """
        import os as _os
        routing_mode = getattr(self.settings, "apps_routing_mode", _os.environ.get("APPS_ROUTING_MODE", "subdomain")).lower()
        name = f"app-{slug}"

        if routing_mode == "pathprefix":
            rule = f"Host(`{self.settings.apps_domain}`) && PathPrefix(`/apps/{slug}`)"
            # Strip the slug prefix before forwarding to the container
            strip_middleware = f"{name}-strip"
            labels = {
                "traefik.enable": "true",
                "traefik.docker.network": self.settings.apps_network,
                f"traefik.http.routers.{name}.rule": rule,
                f"traefik.http.routers.{name}.entrypoints": self.settings.apps_entrypoint,
                f"traefik.http.routers.{name}.middlewares": strip_middleware,
                f"traefik.http.middlewares.{strip_middleware}.stripprefixregex.regex": f"^/apps/{slug}",
                f"traefik.http.services.{name}.loadbalancer.server.port": str(port),
            }
        else:
            # subdomain mode (default)
            labels = {
                "traefik.enable": "true",
                "traefik.docker.network": self.settings.apps_network,
                f"traefik.http.routers.{name}.rule": f"Host(`{slug}.{self.settings.apps_domain}`)",
                f"traefik.http.routers.{name}.entrypoints": self.settings.apps_entrypoint,
                f"traefik.http.services.{name}.loadbalancer.server.port": str(port),
            }

        if self.settings.apps_cert_resolver:
            labels[f"traefik.http.routers.{name}.tls.certresolver"] = self.settings.apps_cert_resolver
        return labels

    def tenant_network_name(self, tenant_id: str | None) -> str:
        if not tenant_id:
            return self.settings.apps_network
        import hashlib
        digest = hashlib.sha256(tenant_id.encode("utf-8")).hexdigest()[:12]
        return f"agentcloud-tenant-{digest}"

    def ensure_network(self, network_name: str | None = None, *, tenant_id: str | None = None) -> str:
        target_net = network_name or self.tenant_network_name(tenant_id)
        try:
            self.client.networks.get(target_net)
        except Exception:
            labels = {"agentcloud.managed": "true"}
            if tenant_id:
                labels["agentcloud.tenant"] = tenant_id[:64]
            self.client.networks.create(
                target_net,
                driver="bridge",
                options={"com.docker.network.bridge.enable_icc": "true" if tenant_id else "false"},
                labels=labels,
            )
        return target_net

    def deploy(
        self,
        *,
        slug: str,
        image: str,
        port: int,
        env: dict[str, str] | None,
        deployment_id: str,
        tenant_id: str | None = None,
    ) -> dict[str, Any]:
        validate_slug(slug)
        env = validate_env(env)
        name = f"app-{slug}"
        target_network = self.ensure_network(tenant_id=tenant_id)
        existing = None
        try:
            existing = self.client.containers.get(name)
        except Exception:
            existing = None

        labels = {
            "agentcloud.managed": "true",
            LABEL_KIND: "app",
            LABEL_SLUG: slug,
            LABEL_DEPLOYMENT: deployment_id,
            LABEL_PORT: str(port),
            **self.router_labels(slug, port),
        }
        if tenant_id:
            labels["agentcloud.tenant"] = tenant_id[:64]

        # Blue/green zero-downtime replacement when a live revision already exists
        launch_name = f"{name}-next" if existing is not None else name
        if existing is not None:
            self._remove_container(launch_name)

        container = self.client.containers.run(
            image,
            name=launch_name,
            detach=True,
            network=target_network,
            environment=env,
            labels=labels,
            **AppRuntimeConfig.from_settings(self.settings).container_kwargs(),
        )

        if existing is not None:
            healthy = True
            if hasattr(container, "reload"):
                for _ in range(10):
                    try:
                        container.reload()
                        if getattr(container, "status", "running") in {"running", "created"}:
                            break
                    except Exception:
                        pass
                    time.sleep(0.2)
                if getattr(container, "status", "running") in {"exited", "dead"}:
                    healthy = False
            if not healthy:
                try:
                    container.remove(force=True)
                except Exception:
                    pass
                raise RuntimeError(f"Replacement container for '{slug}' failed startup check; kept previous revision live")
            self._remove_container(name)
            try:
                container.rename(name)
            except Exception:
                pass
        payload = {
            "url": self.settings.app_url(slug),
            "container_id": container.id,
            "container_name": name,
            "port": port,
        }
        if tenant_id:
            payload["network"] = target_network
        return payload

    def stop(self, slug: str) -> dict[str, Any]:
        container = self._get(slug)
        container.stop(timeout=10)
        return {"slug": slug, "status": "stopped"}

    def start(self, slug: str) -> dict[str, Any]:
        container = self._get(slug)
        container.start()
        return {"slug": slug, "status": "running"}

    def remove(self, slug: str, remove_image: bool = True) -> dict[str, Any]:
        validate_slug(slug)
        image = None
        try:
            container = self._get(slug)
            image = container.attrs.get("Config", {}).get("Image")
        except LookupError:
            container = None
        self._remove_container(f"app-{slug}")
        if remove_image and image and image.startswith("agentcloud/app-"):
            try:
                self.client.images.remove(image, force=True)
            except Exception:
                pass
        return {"slug": slug, "removed": container is not None}

    def logs(self, slug: str, tail: int = 200) -> str:
        return self._get(slug).logs(tail=max(1, min(tail, 5000)), timestamps=True).decode("utf-8", errors="replace")

    def follow_logs(self, slug: str, tail: int = 50) -> Iterator[bytes]:
        return self._get(slug).logs(stream=True, follow=True, tail=max(1, min(tail, 1000)), timestamps=True)

    def list_apps(self) -> list[dict[str, Any]]:
        apps = []
        for c in self.client.containers.list(all=True, filters={"label": [f"{LABEL_KIND}=app"]}):
            labels = c.labels or {}
            apps.append({
                "slug": labels.get(LABEL_SLUG),
                "deployment_id": labels.get(LABEL_DEPLOYMENT),
                "port": int(labels.get(LABEL_PORT) or 0),
                "container_id": c.id,
                "status": c.status,
                "url": self.settings.app_url(labels.get(LABEL_SLUG, "")),
            })
        return apps

    def traefik_dynamic_config(self) -> dict[str, Any]:
        """Route table polled by Traefik's HTTP provider, so Traefik needs no Docker socket.

        Honours ``APPS_ROUTING_MODE``:
        - ``subdomain``  → ``Host(`<slug>.<apps_domain>`)``
        - ``pathprefix`` → ``Host(`<apps_domain>`) && PathPrefix(`/<slug>`)``
          (adds a StripPrefixRegex middleware so the app never sees the slug prefix)
        """
        import os as _os
        routing_mode = getattr(self.settings, "apps_routing_mode", _os.environ.get("APPS_ROUTING_MODE", "subdomain")).lower()

        routers: dict[str, Any] = {}
        services: dict[str, Any] = {}
        middlewares: dict[str, Any] = {}

        running_apps = [a for a in self.list_apps() if a["status"] == "running" and a["slug"] and a["port"]]

        if routing_mode != "pathprefix":
            for app in running_apps:
                slug = app["slug"]
                name = f"app-{slug}"
                router: dict[str, Any] = {
                    "rule": f"Host(`{slug}.{self.settings.apps_domain}`)",
                    "service": name,
                    "entryPoints": [self.settings.apps_entrypoint],
                }
                if self.settings.apps_cert_resolver:
                    router["tls"] = {"certResolver": self.settings.apps_cert_resolver}
                routers[name] = router
                services[name] = {"loadBalancer": {"servers": [{"url": f"http://{name}:{app['port']}"}]}}
            return {"http": {"routers": routers, "services": services}}

        for app in running_apps:
            slug = app["slug"]
            name = f"app-{slug}"

            strip_mw = f"{name}-strip"
            path_rule = (
                f"(Host(`{self.settings.apps_domain}`) || Host(`localhost`) || Host(`127.0.0.1`)) && "
                f"(PathPrefix(`/apps/{slug}`) || PathPrefix(`/{slug}`))"
            )
            routers[f"{name}-path"] = {
                "rule": path_rule,
                "service": name,
                "entryPoints": [self.settings.apps_entrypoint],
                "middlewares": [strip_mw],
                "priority": 100,
            }
            middlewares[strip_mw] = {
                "stripPrefixRegex": {
                    "regex": [
                        f"^/apps/{slug}(-[a-z0-9]+)?",
                        f"^/{slug}(-[a-z0-9]+)?",
                    ]
                }
            }

            subdomain_rule = (
                f"Host(`{slug}.{self.settings.apps_domain}`) || "
                f"Host(`{slug}.apps.localhost`) || "
                f"Host(`{slug}.localhost`) || "
                f"HostRegexp(`^{slug}.*\\.{self.settings.apps_domain}$`) || "
                f"HostRegexp(`^{slug}.*\\.apps\\.localhost$`) || "
                f"HostRegexp(`^{slug}.*\\.localhost$`)"
            )
            routers[f"{name}-subdomain"] = {
                "rule": subdomain_rule,
                "service": name,
                "entryPoints": [self.settings.apps_entrypoint],
                "priority": 90,
            }

            if self.settings.apps_cert_resolver:
                routers[f"{name}-subdomain"]["tls"] = {"certResolver": self.settings.apps_cert_resolver}

            services[name] = {"loadBalancer": {"servers": [{"url": f"http://{name}:{app['port']}"}]}}

        # Also support alias / generic names like fastapi-service & ai-algo-backend pointing to backend
        backend_app = next((f"app-{a['slug']}" for a in running_apps if "backend" in a["slug"]), None)
        if backend_app:
            routers["fastapi-service-subdomain"] = {
                "rule": (
                    "Host(`fastapi-service.apps.localhost`) || "
                    "Host(`fastapi-service.localhost`) || "
                    "Host(`fastapi-service.agentcloud.kiitroboticsociety.in`) || "
                    "Host(`ai-algo-backend.apps.localhost`) || "
                    "Host(`ai-algo-backend.localhost`) || "
                    "HostRegexp(`^ai-algo-backend.*\\.apps\\.localhost$`) || "
                    "HostRegexp(`^ai-algo-backend.*\\.localhost$`)"
                ),
                "service": backend_app,
                "entryPoints": [self.settings.apps_entrypoint],
                "priority": 85,
            }

        # Dedicated route for AgentCloud control plane
        routers["agentcloud-control-plane"] = {
            "rule": f"(Host(`{self.settings.apps_domain}`) || Host(`localhost`)) && PathPrefix(`/agentcloud`)",
            "service": "platform-frontend",
            "entryPoints": [self.settings.apps_entrypoint],
            "priority": 50,
            "middlewares": ["agentcloud-strip"],
        }
        middlewares["agentcloud-strip"] = {
            "stripPrefixRegex": {"regex": ["^/agentcloud"]}
        }
        services["platform-frontend"] = {
            "loadBalancer": {"servers": [{"url": "http://frontend:8501"}]}
        }

        # Fallback router for the root domain and localhost:
        frontend_app = next((f"app-{a['slug']}" for a in running_apps if "frontend" in a["slug"]), None)
        fallback_service = frontend_app if frontend_app else (backend_app if backend_app else "platform-frontend")
        routers["root-fallback"] = {
            "rule": (
                f"Host(`{self.settings.apps_domain}`) || "
                f"Host(`localhost`) || "
                f"Host(`127.0.0.1`) || "
                f"HostRegexp(`^.+\\.apps\\.localhost$`) || "
                f"HostRegexp(`^.+\\.localhost$`)"
            ),
            "service": fallback_service,
            "entryPoints": [self.settings.apps_entrypoint],
            "priority": 1,
        }

        result: dict[str, Any] = {"http": {"routers": routers, "services": services}}
        if middlewares:
            result["http"]["middlewares"] = middlewares
        return result

    def _get(self, slug: str) -> Any:
        validate_slug(slug)
        try:
            return self.client.containers.get(f"app-{slug}")
        except Exception as exc:
            raise LookupError(f"App '{slug}' not found") from exc

    def _remove_container(self, name: str) -> None:
        try:
            self.client.containers.get(name).remove(force=True)
        except Exception:
            pass


def reconcile_orphans(client: Any, workspace_root: str | None) -> dict[str, Any]:
    """Startup cleanup: sandboxes, test and probe containers never outlive a docker-tester process.

    App containers are left alone (their restart policy keeps them up across reboots); the
    backend worker compares them with the database via ``GET /apps``.
    """
    removed_containers: list[str] = []
    for container in client.containers.list(all=True, filters={"label": ["agentcloud.managed=true"]}):
        labels = container.labels or {}
        if labels.get(LABEL_KIND) == "app":
            continue
        if labels.get("agentcloud.sandbox.id") or labels.get(LABEL_KIND) in {"test", "probe"}:
            try:
                container.remove(force=True)
                removed_containers.append(container.name)
            except Exception:
                pass

    removed_networks: list[str] = []
    for network in client.networks.list(filters={"label": ["agentcloud.managed=true"]}):
        if network.name.startswith(("sbx-net-", "agc-test-")):
            try:
                network.remove()
                removed_networks.append(network.name)
            except Exception:
                pass

    removed_dirs: list[str] = []
    if workspace_root:
        root = Path(workspace_root)
        if root.is_dir():
            for child in root.iterdir():
                if child.is_dir() and child.name.startswith("sbx-"):
                    shutil.rmtree(child, ignore_errors=True)
                    removed_dirs.append(child.name)

    apps = [c.name for c in client.containers.list(all=True, filters={"label": [f"{LABEL_KIND}=app"]})]
    return {
        "removed_containers": removed_containers,
        "removed_networks": removed_networks,
        "removed_workspaces": removed_dirs,
        "adopted_apps": apps,
    }
