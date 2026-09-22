import asyncio
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from deployment import DeploymentOrchestrator, DeploymentState, DeploymentStore, InvalidStateTransition


class PassingServices:
    async def scan(self, repository):
        return {"framework": "fastapi"}

    async def test(self, repository, analysis):
        return {"passed": True, "logs": "all tests passed"}

    async def deploy(self, repository, analysis):
        return {"url": "http://deployment.example"}


class FailingTestServices(PassingServices):
    async def test(self, repository, analysis):
        return {"passed": False, "error": "container exited with 1"}


class BrokenScannerServices(PassingServices):
    async def scan(self, repository):
        raise RuntimeError("clone failed")


class DeploymentOrchestratorTests(unittest.TestCase):
    def setUp(self):
        self.store = DeploymentStore()
        self.deployment = self.store.create({"id": 1, "name": "demo", "clone_url": "https://example.test/demo.git"})

    def test_successful_workflow_reaches_running(self):
        result = asyncio.run(DeploymentOrchestrator(self.store, PassingServices()).run(self.deployment.id))

        self.assertEqual(result.state, DeploymentState.RUNNING)
        self.assertEqual([event["state"] for event in result.events], [
            DeploymentState.REPOSITORIES_UPLOADED,
            DeploymentState.SCANNING,
            DeploymentState.CONFIGURATION_READY,
            DeploymentState.TESTING,
            DeploymentState.PASSED,
            DeploymentState.DEPLOYING,
            DeploymentState.RUNNING,
        ])

    def test_failed_tests_are_persisted_and_propagated(self):
        result = asyncio.run(DeploymentOrchestrator(self.store, FailingTestServices()).run(self.deployment.id))

        self.assertEqual(result.state, DeploymentState.ERROR)
        self.assertEqual(result.error, "container exited with 1")
        self.assertEqual(result.test_result["passed"], False)
        self.assertEqual(result.events[-2]["state"], DeploymentState.FAILED)

    def test_service_exception_moves_workflow_to_error(self):
        result = asyncio.run(DeploymentOrchestrator(self.store, BrokenScannerServices()).run(self.deployment.id))

        self.assertEqual(result.state, DeploymentState.ERROR)
        self.assertEqual(result.error, "clone failed")

    def test_store_rejects_skipped_state_transition(self):
        with self.assertRaises(InvalidStateTransition):
            self.store.transition(self.deployment.id, DeploymentState.RUNNING)


if __name__ == "__main__":
    unittest.main()
