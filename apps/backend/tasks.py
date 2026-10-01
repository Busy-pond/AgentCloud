from celery.utils.log import get_task_logger
from worker import celery_app
import time
from config import settings

from deployment import DeploymentStore, DeploymentState
from deployment_services import AgentCloudDeploymentServices
import asyncio

logger = get_task_logger(__name__)

# Note: In a real distributed system, DeploymentStore should be backed by Postgres (Member 3's job).
# For now, we instantiate it here to allow testing the orchestrator.
celery_store = DeploymentStore()


@celery_app.task(bind=True, name="run_deployment_pipeline")
def run_deployment_pipeline(self, deployment_id: str, repository: dict, access_token: str):
    """
    Entry point for the deployment pipeline.
    This orchestrates the different phases: Scanning, Testing, and Deployment.
    """
    logger.info(f"Starting deployment pipeline for deployment_id: {deployment_id}")
    
    # Initialize services
    celery_services = AgentCloudDeploymentServices(access_token, getattr(settings, "DOCKER_TESTER_URL", None))
    
    # We must seed the local in-memory store since it's not shared with FastAPI yet.
    deployment = celery_store.create(repository)
    celery_store._deployments[deployment_id] = deployment
    deployment.id = deployment_id

    try:
        # Phase 3.1: Scanning
        celery_store.transition(deployment_id, DeploymentState.SCANNING)
        analysis = asyncio.run(celery_services.scan(repository))
        celery_store.transition(deployment_id, DeploymentState.CONFIGURATION_READY, analysis=analysis)

        # Phase 3.2: Testing
        celery_store.transition(deployment_id, DeploymentState.TESTING)
        test_result = asyncio.run(celery_services.test(repository, analysis))
        
        sandbox_id = test_result.get("sandbox_id")
        if sandbox_id:
            celery_store.transition(deployment_id, DeploymentState.TESTING, sandbox_id=sandbox_id)
        
        if not test_result.get("passed", False):
            reason = test_result.get("error") or "Docker test service reported a failed test run"
            celery_store.transition(deployment_id, DeploymentState.FAILED, test_result=test_result, error=reason)
            return {"status": "FAILED", "deployment_id": deployment_id}
            
        celery_store.transition(deployment_id, DeploymentState.PASSED, test_result=test_result)

        # Phase 4: Final Deployment Execution
        celery_store.transition(deployment_id, DeploymentState.DEPLOYING)
        deployment_result = asyncio.run(celery_services.deploy(repository, analysis))
        
        deploy_sandbox_id = deployment_result.get("sandbox_id")
        if deploy_sandbox_id:
            celery_store.transition(deployment_id, DeploymentState.DEPLOYING, sandbox_id=deploy_sandbox_id)
        
        # Phase 4.2: Runtime Communication wiring (assumed to be handled inside deploy())
        celery_store.transition(deployment_id, DeploymentState.RUNNING, deployment_result=deployment_result)

    except Exception as exc:
        logger.error(f"Deployment failed: {exc}", exc_info=True)
        # Phase 5.1: Write error log and transition safely to ERROR
        current = celery_store.get(deployment_id)
        if current and current.state not in {DeploymentState.ERROR, DeploymentState.FAILED, DeploymentState.RUNNING}:
            celery_store.transition(deployment_id, DeploymentState.ERROR, error=str(exc))
            
        # Ensure cleanup is triggered
        try:
            current = celery_store.get(deployment_id)
            if current and current.sandbox_id:
                asyncio.run(celery_services.cleanup_sandbox(current.sandbox_id))
        except Exception as cleanup_exc:
            logger.error(f"Failed to cleanup sandbox resources: {cleanup_exc}")
            
    finally:
        deployment_record = celery_store.get(deployment_id)
        final_state = deployment_record.state if deployment_record else "UNKNOWN"
        logger.info(f"Deployment {deployment_id} ended with state: {final_state}")
        return {"status": final_state, "deployment_id": deployment_id}
