"""
infrastructure_detector.py
--------------------------
Deep-inspects infrastructure files found during the existing docker scan
and extends the raw DockerInfo into structured InfrastructureInfo with:

  - Per-Dockerfile details: base image, multi-stage count, exposed ports,
    build args, healthcheck presence.
  - Per-compose file details: services, port mappings, named volumes,
    network definitions, dependency chains.
  - Nginx configuration detection and port extraction.
  - Procfile detection and dyno type parsing.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


# ---------------------------------------------------------------------------
# Regex helpers
# ---------------------------------------------------------------------------

_FROM_RE    = re.compile(r"^\s*FROM\s+([^\s]+)", re.IGNORECASE | re.MULTILINE)
_EXPOSE_RE  = re.compile(r"^\s*EXPOSE\s+([\d\s/]+)", re.IGNORECASE | re.MULTILINE)
_ARG_RE     = re.compile(r"^\s*ARG\s+([A-Za-z_][A-Za-z0-9_]*)", re.IGNORECASE | re.MULTILINE)
_HEALTH_RE  = re.compile(r"^\s*HEALTHCHECK\b", re.IGNORECASE | re.MULTILINE)

# docker-compose port mapping:  "3000:3000" or "3000"
_PORT_MAPPING_RE = re.compile(r"[\"\']?(\d{2,5})(?::(\d{2,5}))?[\"\']?")

# Nginx listen directives
_NGINX_LISTEN_RE = re.compile(r"listen\s+(\d{2,5})")

# Procfile dyno:  "web: uvicorn ..."
_PROCFILE_RE = re.compile(r"^([a-zA-Z_][a-zA-Z0-9_]*)\s*:\s*(.+)$", re.MULTILINE)


# ---------------------------------------------------------------------------
# Result dataclasses
# ---------------------------------------------------------------------------

@dataclass
class DockerfileDetail:
    path: str
    base_image: Optional[str] = None
    stages: int = 1                    # multi-stage build count
    exposed_ports: list[int] = field(default_factory=list)
    build_args: list[str] = field(default_factory=list)
    has_healthcheck: bool = False


@dataclass
class ComposeServiceDetail:
    name: str
    image: Optional[str] = None
    build_context: Optional[str] = None
    ports: list[str] = field(default_factory=list)     # "host:container"
    volumes: list[str] = field(default_factory=list)
    depends_on: list[str] = field(default_factory=list)
    environment_keys: list[str] = field(default_factory=list)


@dataclass
class ComposeDetail:
    path: str
    services: list[ComposeServiceDetail] = field(default_factory=list)
    named_volumes: list[str] = field(default_factory=list)
    networks: list[str] = field(default_factory=list)


@dataclass
class InfrastructureInfo:
    # Dockerfile presence / required status
    dockerfile_detected: bool = False
    dockerfile_status: str = "missing"     # "present" | "missing"
    dockerfile_required: bool = True
    dockerfiles: list[DockerfileDetail] = field(default_factory=list)

    # Docker Compose
    compose_detected: bool = False
    compose_status: str = "optional"       # "present" | "optional"
    compose_required: bool = False
    compose_files: list[ComposeDetail] = field(default_factory=list)

    # Nginx
    nginx_detected: bool = False
    nginx_ports: list[int] = field(default_factory=list)

    # Procfile (Heroku-style)
    procfile_detected: bool = False
    procfile_dyno_types: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Detector
# ---------------------------------------------------------------------------

class InfrastructureDetector:
    """
    Produce a detailed InfrastructureInfo from a repository root.

    Parameters
    ----------
    repo_root : Path
        Absolute path to the repository root.
    dockerfile_paths : list[str]
        Paths found by the existing _analyze_docker() scan.
    compose_paths : list[str]
        Paths found by the existing _analyze_docker() scan.
    """

    _SCAN_EXCLUDES: frozenset[str] = frozenset({
        "node_modules", ".venv", "venv", "env", ".git",
        "dist", "build", ".next", ".nuxt", "__pycache__",
        "coverage", ".pytest_cache", "target", "vendor",
    })

    def __init__(
        self,
        repo_root: Path,
        dockerfile_paths: list[str],
        compose_paths: list[str],
    ) -> None:
        self.repo_root = repo_root
        self.dockerfile_paths = dockerfile_paths
        self.compose_paths = compose_paths

    def detect(self) -> InfrastructureInfo:
        info = InfrastructureInfo()

        # ── Dockerfiles ──────────────────────────────────────────────────
        if self.dockerfile_paths:
            info.dockerfile_detected = True
            info.dockerfile_status = "present"
            for rel_path in self.dockerfile_paths:
                detail = self._parse_dockerfile(rel_path)
                info.dockerfiles.append(detail)
        else:
            info.dockerfile_detected = False
            info.dockerfile_status = "missing"
            info.dockerfile_required = True

        # ── Docker Compose ───────────────────────────────────────────────
        if self.compose_paths:
            info.compose_detected = True
            info.compose_status = "present"
            for rel_path in self.compose_paths:
                detail = self._parse_compose(rel_path)
                info.compose_files.append(detail)
        else:
            info.compose_detected = False
            info.compose_status = "optional"

        # ── Nginx ────────────────────────────────────────────────────────
        nginx_ports = self._scan_nginx_configs()
        if nginx_ports is not None:
            info.nginx_detected = True
            info.nginx_ports = nginx_ports

        # ── Procfile ─────────────────────────────────────────────────────
        procfile_dyno_types = self._parse_procfile()
        if procfile_dyno_types is not None:
            info.procfile_detected = True
            info.procfile_dyno_types = procfile_dyno_types

        return info

    # ------------------------------------------------------------------
    # Dockerfile parsing
    # ------------------------------------------------------------------

    def _parse_dockerfile(self, rel_path: str) -> DockerfileDetail:
        path = self.repo_root / rel_path
        detail = DockerfileDetail(path=rel_path)
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return detail

        from_matches = _FROM_RE.findall(text)
        if from_matches:
            detail.base_image = from_matches[0]
            # Multi-stage: more than one FROM
            detail.stages = len(from_matches)

        exposed = []
        for match in _EXPOSE_RE.finditer(text):
            for port_str in match.group(1).split():
                port_str = port_str.split("/")[0]  # strip /tcp
                try:
                    exposed.append(int(port_str))
                except ValueError:
                    pass
        detail.exposed_ports = exposed

        detail.build_args = _ARG_RE.findall(text)
        detail.has_healthcheck = bool(_HEALTH_RE.search(text))

        return detail

    # ------------------------------------------------------------------
    # Docker Compose parsing (YAML-free regex approach)
    # ------------------------------------------------------------------

    def _parse_compose(self, rel_path: str) -> ComposeDetail:
        path = self.repo_root / rel_path
        detail = ComposeDetail(path=rel_path)
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return detail

        # Extract service names (lines like "  service_name:")
        # Simplified: find top-level service-name keys under "services:"
        services_block_re = re.compile(
            r"^services\s*:\s*\n((?:[ \t]+\S.*\n?)*)", re.MULTILINE
        )
        service_name_re = re.compile(r"^  ([a-zA-Z][a-zA-Z0-9_-]*)\s*:", re.MULTILINE)

        services_match = services_block_re.search(text)
        if services_match:
            block = services_match.group(1)
            names = service_name_re.findall(block)
        else:
            # Fallback: find any top-level 2-space-indented key
            names = service_name_re.findall(text)

        for name in names:
            if name in ("volumes", "networks", "configs", "secrets", "version"):
                continue
            svc = ComposeServiceDetail(name=name)

            # Extract ports for this service (rough regex: collect "- PORT:PORT" lines)
            svc_block_re = re.compile(
                rf"  {re.escape(name)}\s*:\s*\n((?:    .*\n?)*)",
                re.MULTILINE,
            )
            svc_match = svc_block_re.search(text)
            if svc_match:
                svc_block = svc_match.group(1)
                # ports
                port_section = re.search(r"ports\s*:\s*\n((?:\s+-\s+.+\n?)+)", svc_block)
                if port_section:
                    for pm in _PORT_MAPPING_RE.finditer(port_section.group(1)):
                        host, container = pm.group(1), pm.group(2)
                        svc.ports.append(f"{host}:{container}" if container else host)
                # image
                img_m = re.search(r"image\s*:\s*(\S+)", svc_block)
                if img_m:
                    svc.image = img_m.group(1)
                # build
                build_m = re.search(r"build\s*:\s*(\S+)", svc_block)
                if build_m:
                    svc.build_context = build_m.group(1)
                # depends_on
                dep_section = re.search(r"depends_on\s*:\s*\n((?:\s+-\s+\S+\n?)+)", svc_block)
                if dep_section:
                    svc.depends_on = re.findall(r"-\s+(\S+)", dep_section.group(1))
                # environment keys
                env_section = re.search(r"environment\s*:\s*\n((?:\s+-\s+.+\n?)+)", svc_block)
                if env_section:
                    for ekm in re.finditer(r"-\s+([A-Z][A-Z0-9_]+)(?:\s*=|$)", env_section.group(1)):
                        svc.environment_keys.append(ekm.group(1))

            detail.services.append(svc)

        # Named volumes
        vol_block = re.search(r"^volumes\s*:\s*\n((?:  \S.*\n?)*)", text, re.MULTILINE)
        if vol_block:
            detail.named_volumes = re.findall(r"  ([a-zA-Z][a-zA-Z0-9_-]*)\s*:", vol_block.group(1))

        # Networks
        net_block = re.search(r"^networks\s*:\s*\n((?:  \S.*\n?)*)", text, re.MULTILINE)
        if net_block:
            detail.networks = re.findall(r"  ([a-zA-Z][a-zA-Z0-9_-]*)\s*:", net_block.group(1))

        return detail

    # ------------------------------------------------------------------
    # Nginx detection
    # ------------------------------------------------------------------

    def _scan_nginx_configs(self) -> Optional[list[int]]:
        nginx_ports: list[int] = []
        for path in self.repo_root.rglob("*.conf"):
            rel = path.relative_to(self.repo_root)
            if any(part in self._SCAN_EXCLUDES for part in rel.parts):
                continue
            try:
                text = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if "server_name" in text or "proxy_pass" in text or "location" in text:
                for m in _NGINX_LISTEN_RE.finditer(text):
                    try:
                        nginx_ports.append(int(m.group(1)))
                    except ValueError:
                        pass

        # Also check nginx/ and conf/ directories explicitly
        for nginx_dir_name in ("nginx", "conf", "config"):
            nginx_dir = self.repo_root / nginx_dir_name
            if nginx_dir.is_dir():
                for path in nginx_dir.rglob("*"):
                    if path.is_file() and path.suffix in (".conf", ".nginx", ""):
                        try:
                            text = path.read_text(encoding="utf-8", errors="replace")
                            for m in _NGINX_LISTEN_RE.finditer(text):
                                try:
                                    nginx_ports.append(int(m.group(1)))
                                except ValueError:
                                    pass
                        except OSError:
                            pass

        if nginx_ports:
            return sorted(set(nginx_ports))
        if (self.repo_root / "nginx.conf").is_file():
            return []
        return None

    # ------------------------------------------------------------------
    # Procfile detection
    # ------------------------------------------------------------------

    def _parse_procfile(self) -> Optional[list[str]]:
        procfile = self.repo_root / "Procfile"
        if not procfile.is_file():
            return None
        try:
            text = procfile.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return None

        dyno_types = [m.group(1) for m in _PROCFILE_RE.finditer(text)]
        return dyno_types if dyno_types else []
