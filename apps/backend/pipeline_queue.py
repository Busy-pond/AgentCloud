"""Hands pipeline work to the Celery worker (or runs it in-process when PIPELINE_EXECUTOR=inline)."""

from __future__ import annotations

import asyncio
import logging
import threading

from config import settings

logger = logging.getLogger("agentcloud.backend.pipeline_queue")


class PipelineQueue:
    def __init__(self, executor: str = "celery") -> None:
        self.executor = executor

    def enqueue_run(self, deployment_id: str) -> None:
        """Only the deployment ID crosses the queue; the worker mints its own GitHub token."""
        if self.executor == "inline":
            threading.Thread(target=self._run_inline, args=(deployment_id,), daemon=True).start()
            return
        from worker import celery_app

        celery_app.send_task("run_deployment_pipeline", args=[deployment_id])

    @staticmethod
    def _run_inline(deployment_id: str) -> None:
        from dependencies import build_orchestrator

        try:
            asyncio.run(build_orchestrator().run(deployment_id))
        except Exception:
            logger.exception("inline pipeline failed", extra={"deployment_id": deployment_id})


_queue = PipelineQueue(settings.PIPELINE_EXECUTOR)


def get_pipeline_queue() -> PipelineQueue:
    return _queue
