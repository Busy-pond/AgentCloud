import asyncio
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from deployment_services import AgentCloudDeploymentServices

class TestDeploymentServicesPhases(unittest.TestCase):
    def setUp(self):
        # We use a dummy token and URL for integration testing the services
        self.services = AgentCloudDeploymentServices(
            access_token="fake_token_for_test",
            docker_tester_url="http://localhost:9999"
        )
        self.repository = {
            "name": "test-repo",
            "clone_url": "https://github.com/agentcloud/test-repo.git"
        }

    @patch("deployment_services.clone_private_repo")
    @patch("deployment_services.RepositoryAnalyzer")
    def test_phase1_scanning(self, MockAnalyzer, mock_clone):
        """Integration test for Phase 1: Repository Scanning"""
        # Set up mocks for clone and analysis
        mock_clone.return_value = Path("/tmp/mock-repo")
        
        mock_analyzer_instance = MagicMock()
        mock_analyzer_instance.analyze.return_value.model_dump.return_value = {
            "framework": "fastapi",
            "has_dockerfile": True
        }
        MockAnalyzer.return_value = mock_analyzer_instance

        # Run Phase 1
        analysis = asyncio.run(self.services.scan(self.repository))
        
        # Verify Phase 1 succeeded and returned expected structure
        self.assertEqual(analysis["framework"], "fastapi")
        self.assertTrue(analysis["has_dockerfile"])
        mock_clone.assert_called_once()
        MockAnalyzer.assert_called_once_with(Path("/tmp/mock-repo"))

    @patch("deployment_services.urlopen")
    def test_phase2_testing(self, mock_urlopen):
        """Integration test for Phase 2: Docker Tester execution"""
        import json
        
        # Mock the HTTP response from the Docker Tester service
        mock_response = MagicMock()
        mock_response.read.return_value = json.dumps({"passed": True, "logs": "All tests passed"}).encode()
        
        # Context manager support for urlopen
        mock_urlopen.return_value.__enter__.return_value = mock_response
        
        analysis = {"framework": "fastapi", "has_dockerfile": True}

        # Run Phase 2
        test_result = asyncio.run(self.services.test(self.repository, analysis))
        
        # Verify Phase 2 succeeded
        self.assertTrue(test_result["passed"])
        self.assertEqual(test_result["logs"], "All tests passed")
        mock_urlopen.assert_called_once()
        
        # Verify it hit the right endpoint
        request_obj = mock_urlopen.call_args[0][0]
        self.assertEqual(request_obj.full_url, "http://localhost:9999/test")
        self.assertEqual(request_obj.method, "POST")

    @patch("deployment_services.urlopen")
    def test_phase3_deployment(self, mock_urlopen):
        """Integration test for Phase 3: Deployment execution"""
        import json
        
        # Mock the HTTP response from the Docker Tester service for the deployment endpoint
        mock_response = MagicMock()
        mock_response.read.return_value = json.dumps({
            "status": "running",
            "url": "http://sandbox.agentcloud.test",
            "container_id": "test-container-123"
        }).encode()
        
        mock_urlopen.return_value.__enter__.return_value = mock_response
        
        analysis = {"framework": "fastapi", "has_dockerfile": True}

        # Run Phase 3
        deploy_result = asyncio.run(self.services.deploy(self.repository, analysis))
        
        # Verify Phase 3 succeeded
        self.assertEqual(deploy_result["status"], "running")
        self.assertEqual(deploy_result["url"], "http://sandbox.agentcloud.test")
        mock_urlopen.assert_called_once()
        
        # Verify it hit the deploy endpoint
        request_obj = mock_urlopen.call_args[0][0]
        self.assertEqual(request_obj.full_url, "http://localhost:9999/deploy")
        self.assertEqual(request_obj.method, "POST")

if __name__ == "__main__":
    unittest.main()
