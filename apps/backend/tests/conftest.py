import sys
from pathlib import Path

import pytest

backend_dir = Path(__file__).resolve().parents[1]
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

repo_scanner_dir = Path(__file__).resolve().parents[3] / "services" / "repo-scanner"
if str(repo_scanner_dir) not in sys.path:
    sys.path.insert(0, str(repo_scanner_dir))

import events  # noqa: E402


@pytest.fixture(autouse=True)
def _no_redis(monkeypatch):
    """Unit tests never talk to Redis; publishing is best effort anyway."""
    monkeypatch.setattr(events, "publish_deployment_event", lambda *a, **k: None)
    import deployment
    import deployment_store_sql

    monkeypatch.setattr(deployment, "publish_deployment_event", lambda *a, **k: None)
    monkeypatch.setattr(deployment_store_sql, "publish_deployment_event", lambda *a, **k: None)
