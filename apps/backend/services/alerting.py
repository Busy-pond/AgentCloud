"""Alert dispatcher, warning evaluator, metric retention, and LLM telemetry logging."""

from __future__ import annotations

import json
import logging
import smtplib
import time
from email.message import EmailMessage
from typing import Any
from urllib.request import Request, urlopen

from config import settings
from dependencies import get_database

try:
    from apps.backend.models.observability import AlertEvent, LlmUsageLog, MetricSample
except ImportError:
    from models.observability import AlertEvent, LlmUsageLog, MetricSample

logger = logging.getLogger("agentcloud.backend.alerting")

_ALERT_COOLDOWN_SECONDS = 60.0
_last_alert_at: dict[tuple[str, str], float] = {}


def send_webhook_alert(webhook_url: str, title: str, message: str, details: dict[str, Any] | None = None) -> bool:
    """Deliver JSON alert payload to Slack/Discord/generic webhook."""
    if not webhook_url:
        return False
    payload = {
        "text": f"[AgentCloud Alert] {title}: {message}",
        "title": title,
        "message": message,
        "details": details or {},
    }
    req = Request(
        webhook_url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(req, timeout=5.0) as resp:
            return 200 <= resp.status < 400
    except Exception as exc:
        logger.warning("Alert webhook delivery failed: %s", exc)
        return False


def send_email_alert(to_email: str, subject: str, body: str) -> bool:
    """Deliver SMTP email alert when SMTP_HOST is configured."""
    smtp_host = getattr(settings, "SMTP_HOST", "") or ""
    if not smtp_host or not to_email:
        return False
    msg = EmailMessage()
    msg["Subject"] = f"[AgentCloud] {subject}"
    msg["From"] = getattr(settings, "SMTP_FROM", "alerts@agentcloud.local")
    msg["To"] = to_email
    msg.set_content(body)
    try:
        smtp_port = int(getattr(settings, "SMTP_PORT", 587) or 587)
        with smtplib.SMTP(smtp_host, smtp_port, timeout=5.0) as server:
            server.send_message(msg)
        return True
    except Exception as exc:
        logger.warning("Email alert delivery failed: %s", exc)
        return False


def record_and_dispatch_alert(
    target_id: str,
    resource: str,
    message: str,
    *,
    current_value: float = 0.0,
    limit_value: float = 0.0,
    severity: str = "warning",
    database=None,
) -> AlertEvent | None:
    """Persist an AlertEvent and notify configured channels with cooldown deduplication."""
    now = time.monotonic()
    key = (target_id, resource)
    last = _last_alert_at.get(key)
    # monotonic() is relative to boot, so a missing entry must mean "never alerted" rather than 0.0
    if last is not None and (now - last) < _ALERT_COOLDOWN_SECONDS:
        return None
    _last_alert_at[key] = now

    ev = AlertEvent(
        target_id=target_id,
        resource=resource,
        severity=severity,
        message=message,
        current_value=current_value,
        limit_value=limit_value,
    )
    try:
        db = database or get_database()
        with db.session() as s:
            s.add(ev)
            s.commit()
            s.refresh(ev)
    except Exception as exc:
        logger.debug("Skipping alert DB persistence: %s", exc)

    webhook_url = getattr(settings, "ALERT_WEBHOOK_URL", "") or ""
    if webhook_url:
        send_webhook_alert(
            webhook_url,
            f"{severity.upper()} on {target_id} ({resource})",
            message,
            {"current": current_value, "limit": limit_value},
        )
    alert_email = getattr(settings, "ALERT_EMAIL_TO", "") or ""
    if alert_email:
        send_email_alert(alert_email, f"{severity.upper()}: {target_id} {resource}", message)

    return ev


def evaluate_and_record_sample(
    target_id: str,
    cpu_percent: float,
    memory_mb: float,
    pids: int,
    probe_latency_ms: float | None = None,
    probe_ok: bool = True,
    *,
    cpu_limit_pct: float = 85.0,
    memory_limit_mb: float = 512.0,
    database=None,
) -> list[AlertEvent]:
    """Persist a metric sample and emit alerts if thresholds are breached."""
    sample = MetricSample(
        target_id=target_id,
        cpu_percent=cpu_percent,
        memory_mb=memory_mb,
        pids=pids,
        probe_latency_ms=probe_latency_ms,
        probe_ok=probe_ok,
    )
    try:
        db = database or get_database()
        with db.session() as s:
            s.add(sample)
            s.commit()
    except Exception as exc:
        logger.debug("Skipping metric sample persistence: %s", exc)

    emitted: list[AlertEvent] = []
    if cpu_percent >= cpu_limit_pct:
        ev = record_and_dispatch_alert(
            target_id,
            "cpu",
            f"CPU saturation at {cpu_percent:.1f}% (>= {cpu_limit_pct:.0f}%)",
            current_value=cpu_percent,
            limit_value=cpu_limit_pct,
            database=database,
        )
        if ev:
            emitted.append(ev)

    mem_pct = (memory_mb / max(1.0, memory_limit_mb)) * 100.0
    if mem_pct >= 85.0:
        ev = record_and_dispatch_alert(
            target_id,
            "memory",
            f"Memory at {memory_mb:.1f} MB ({mem_pct:.1f}% >= 85%)",
            current_value=mem_pct,
            limit_value=85.0,
            database=database,
        )
        if ev:
            emitted.append(ev)

    if not probe_ok:
        ev = record_and_dispatch_alert(
            target_id,
            "health_probe",
            "HTTP health probe failed for live container",
            current_value=0.0,
            limit_value=200.0,
            severity="critical",
            database=database,
        )
        if ev:
            emitted.append(ev)

    return emitted


def record_llm_usage(
    deployment_id: str,
    model: str,
    prompt_tokens: int,
    completion_tokens: int,
    estimated_cost_usd: float,
    *,
    database=None,
) -> None:
    try:
        db = database or get_database()
        with db.session() as s:
            s.add(
                LlmUsageLog(
                    deployment_id=deployment_id,
                    model=model,
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens,
                    estimated_cost_usd=estimated_cost_usd,
                )
            )
            s.commit()
    except Exception as exc:
        logger.debug("Skipping LLM usage persistence: %s", exc)

