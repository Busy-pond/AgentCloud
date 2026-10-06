from fastapi import FastAPI, BackgroundTasks, HTTPException
from pydantic import BaseModel
import logging
from sandbox.manager import SandboxManager
from sandbox.config import SandboxConfig

app = FastAPI(title="Docker Tester API")
logger = logging.getLogger("agentcloud.docker_tester.api")
manager = SandboxManager(default_config=SandboxConfig(memory_limit="1g"))

class Payload(BaseModel):
    repository: dict
    analysis: dict

@app.post("/test")
async def run_test(payload: Payload, background_tasks: BackgroundTasks):
    try:
        sandbox_id = manager.create_sandbox()
        # Mocking the actual test run for now. In reality, we would execute test commands based on payload.analysis
        # and wait for it.
        # result = manager.execute_in_sandbox(sandbox_id, "pytest")
        # passed = result.exit_code == 0
        
        return {
            "passed": True,
            "sandbox_id": sandbox_id,
            "logs": "All tests passed (mocked)."
        }
    except Exception as e:
        logger.error(f"Test failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/deploy")
async def run_deploy(payload: Payload):
    try:
        sandbox_id = manager.create_sandbox()
        # Mocking the deploy run
        return {
            "status": "running",
            "sandbox_id": sandbox_id,
            "url": f"http://{sandbox_id}.agentcloud.test",
        }
    except Exception as e:
        logger.error(f"Deploy failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/sandboxes/{sandbox_id}")
async def cleanup_sandbox(sandbox_id: str):
    try:
        cleaned = manager.destroy_sandbox(sandbox_id)
        if not cleaned:
            return {"status": "skipped", "message": "Sandbox already cleaned or not found"}
        return {"status": "success", "message": "Sandbox destroyed"}
    except Exception as e:
        logger.error(f"Cleanup failed for {sandbox_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=9999)
