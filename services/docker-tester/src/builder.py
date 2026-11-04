"""Image builds from a workspace's repository checkout."""

from __future__ import annotations

import concurrent.futures
import logging
import re
import time
from pathlib import Path, PurePosixPath
from typing import Any, Callable

from sandbox.config import parse_memory_to_bytes
from sandbox.observability.log_collector import LogCollector
from sandbox.observability.store import ObservabilityStore
from settings import TesterSettings

logger = logging.getLogger("agentcloud.docker_tester.builder")

_TAG_RE = re.compile(r"^agentcloud/app-[a-z0-9-]{1,64}:[a-z0-9._-]{1,64}$")
MAX_RETURNED_LOG_LINES = 400


class BuildRequestError(ValueError):
    pass


class ImageBuilder:
    def __init__(
        self,
        client_provider: Callable[[], Any],
        settings: TesterSettings,
        store: ObservabilityStore | None = None,
    ) -> None:
        self._client_provider = client_provider
        self.settings = settings
        self.store = store

    def build(
        self,
        *,
        repo_root: Path,
        context: str,
        dockerfile: str,
        tag: str,
        log_key: str,
        labels: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        """Build ``tag`` from ``repo_root/context`` with ``dockerfile`` (relative to the context).

        Never raises for a failed build: the result carries ``success`` and ``failure_reason``
        so the pipeline can move the deployment to FAILED with readable logs.
        """
        if not _TAG_RE.match(tag):
            raise BuildRequestError("tag must look like agentcloud/app-<id>:<sha>")
        context_dir = self._inside(repo_root, context or ".")
        dockerfile_path = self._inside(repo_root, str(PurePosixPath(context or ".") / dockerfile))
        if not dockerfile_path.is_file():
            return {
                "success": False,
                "failure_reason": f"No Dockerfile at '{PurePosixPath(context or '.') / dockerfile}'.",
                "logs": "",
                "duration": 0.0,
            }

        memory = parse_memory_to_bytes(self.settings.build_memory_limit)
        client = self._client_provider()
        lines: list[str] = []
        state: dict[str, Any] = {"error": None, "image_id": None}

        def _stream() -> None:
            for chunk in client.api.build(
                path=str(context_dir),
                dockerfile=dockerfile_path.relative_to(context_dir).as_posix(),
                tag=tag,
                rm=True,
                forcerm=True,
                pull=True,
                decode=True,
                labels={"agentcloud.managed": "true", **(labels or {})},
                container_limits={"memory": memory, "memswap": memory},
            ):
                text = chunk.get("stream")
                if text:
                    for line in text.rstrip().splitlines():
                        lines.append(line)
                        self._record(log_key, line, "stdout")
                if "error" in chunk or "errorDetail" in chunk:
                    message = chunk.get("error") or chunk.get("errorDetail", {}).get("message", "build error")
                    state["error"] = message.strip()
                    lines.append(message.strip())
                    self._record(log_key, message.strip(), "stderr")
                aux = chunk.get("aux")
                if isinstance(aux, dict) and aux.get("ID"):
                    state["image_id"] = aux["ID"]

        started = time.monotonic()
        executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
        future = executor.submit(_stream)
        try:
            future.result(timeout=self.settings.build_timeout_seconds)
        except concurrent.futures.TimeoutError:
            state["error"] = f"Build exceeded the {self.settings.build_timeout_seconds}s timeout"
        except Exception as exc:  # docker API errors (bad Dockerfile syntax, daemon issues)
            state["error"] = str(exc)
        finally:
            executor.shutdown(wait=False, cancel_futures=True)

        duration = round(time.monotonic() - started, 2)
        logs = "\n".join(lines[-MAX_RETURNED_LOG_LINES:])
        if state["error"]:
            return {"success": False, "failure_reason": state["error"], "logs": logs, "duration": duration}
        return {"success": True, "image": tag, "image_id": state["image_id"], "logs": logs, "duration": duration}

    def _record(self, log_key: str, line: str, stream: str) -> None:
        if self.store is None:
            return
        event = LogCollector.parse_log_line(log_key, line, stream=stream, service="build")
        self.store.record_logs(log_key, [event])

    @staticmethod
    def _inside(root: Path, relative: str) -> Path:
        rel = PurePosixPath(relative.replace("\\", "/"))
        if rel.is_absolute() or ".." in rel.parts:
            raise BuildRequestError(f"Path '{relative}' must be relative to the repository")
        resolved_root = root.resolve()
        target = (resolved_root / Path(*rel.parts)).resolve() if rel.parts else resolved_root
        try:
            target.relative_to(resolved_root)
        except ValueError as exc:
            raise BuildRequestError(f"Path '{relative}' escapes the repository") from exc
        return target
