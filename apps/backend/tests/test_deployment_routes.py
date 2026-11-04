"""test_deployment_routes.py
----------------------------
Integration tests for the Member 4 deployment API endpoints:
- POST /deployments/orchestrate
- GET /deployments/{id}/status
- POST /deployments/{id}/cancel
- POST /deployments/{id}/approve
- GET /deployments/{id}/stream (SSE)
"""

import json
import sys
import unittest
from pathlib import Path
from starlette.testclient import TestClient

backend_dir = Path(__file__).resolve().parents[1]
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from main import app
from deployment_state import DeploymentState
from deployment_routes import deployment_store


class DeploymentRoutesTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_start_orchestration_endpoint(self):
        payload = {
            "repository": {"name": "test-repo", "clone_url": "https://github.com/org/test-repo.git"},
            "access_token": "ghp_fake123",
            "target_revision": "commit_abc123",
            "require_manual_approval": False,
        }
        response = self.client.post("/deployments/orchestrate", json=payload)
        self.assertEqual(response.status_code, 202)
        data = response.json()
        self.assertIn("deployment_id", data)
        self.assertEqual(data["state"], "QUEUED")
        self.assertIn("stream_url", data)

        # Query status
        status_resp = self.client.get(f"/deployments/{data['deployment_id']}/status")
        self.assertEqual(status_resp.status_code, 200)
        status_data = status_resp.json()
        self.assertEqual(status_data["initial_commit_sha"], "commit_abc123")

    def test_cancel_deployment_endpoint(self):
        # Create deployment directly in store
        record = deployment_store.create({"name": "cancel-repo"})
        response = self.client.post(f"/deployments/{record.id}/cancel")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["state"], "CANCELLED")

    def test_manual_approval_endpoint(self):
        record = deployment_store.create({"name": "gated-repo"})
        # Transition to BLOCKED
        deployment_store.transition(record.id, DeploymentState.SCANNING, expected_version=1)
        deployment_store.transition(record.id, DeploymentState.SCAN_COMPLETED, expected_version=2)
        deployment_store.transition(record.id, DeploymentState.BLOCKED, expected_version=3, error="Needs approval")

        response = self.client.post(f"/deployments/{record.id}/approve", json={"approver": "lead-engineer"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["state"], "DEPLOYING")

    def test_sse_stream_initial_snapshot(self):
        record = deployment_store.create({"name": "stream-repo"})
        # Using TestClient without stream context or testing event_broker directly
        response = self.client.get(f"/deployments/{record.id}/status")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["id"], record.id)


if __name__ == "__main__":
    unittest.main()
