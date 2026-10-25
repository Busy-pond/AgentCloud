from celery.utils.log import get_task_logger
from worker import celery_app
import asyncio
from typing import Optional
from config import settings

from deployment_state import DeploymentState
from deployment_routes import deployment_store
from deployment_events import event_broker
from adapters.service_adapters import RealAnalyzerAdapter, RealDockerTesterAdapter, RealAgentAdapter
from orchestrator import PipelineOrchestrator, OrchestratorConfig

logger = get_task_logger(__name__)


@celery_app.task(bind=True, name="run_deployment_pipeline")
def run_deployment_pipeline(
    self,
    deployment_id: str,
    repository: dict,
    access_token: str,
    target_revision: Optional[str] = None,
    require_manual_approval: bool = False,
):
    """
    Entry point for the deployment pipeline executed by Celery workers.
    Delegates to Member 4's PipelineOrchestrator with OCC concurrency safeguards,
    immutable artifact tracking, remediation loop, and pre-deployment gatekeeper.
    """
    logger.info(f"Starting Celery deployment pipeline for deployment_id: {deployment_id}")

    # Ensure record exists in store
    record = deployment_store.get(deployment_id)
    if not record:
        record = deployment_store.create(repository, initial_commit_sha=target_revision)
        record.id = deployment_id

    # Initialize adapters
    analyzer = RealAnalyzerAdapter(access_token=access_token)
    docker_tester_url = getattr(settings, "DOCKER_TESTER_URL", "http://localhost:8001")
    docker_service = RealDockerTesterAdapter(docker_tester_url=docker_tester_url)
    agent = RealAgentAdapter()

    orchestrator = PipelineOrchestrator(
        store=deployment_store,
        analyzer=analyzer,
        sandbox=docker_service,
        tester=docker_service,
        agent=agent,
        deployer=docker_service,
        config=OrchestratorConfig(require_manual_approval=require_manual_approval),
    )

    async def _run():
        await event_broker.publish(deployment_id, "STATE_CHANGED", {"state": DeploymentState.SCANNING})
        result = await orchestrator.execute(deployment_id)
        await event_broker.publish(
            deployment_id,
            "COMPLETED",
            {
                "state": result.state,
                "artifact_hash": result.approved_artifact_hash,
                "error": result.error,
            },
        )
        return {"status": result.state, "deployment_id": deployment_id, "artifact_hash": result.approved_artifact_hash}

    try:
        return asyncio.run(_run())
    except Exception as exc:
        logger.error(f"Celery deployment pipeline failed: {exc}", exc_info=True)
        return {"status": "ERROR", "deployment_id": deployment_id, "error": str(exc)}
