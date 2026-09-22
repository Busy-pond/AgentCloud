from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
import secrets
import sys
from pathlib import Path

# Add repo-scanner to sys.path to import workspace and analyzer
repo_scanner_path = Path(__file__).parent.parent.parent / "services" / "repo-scanner"
sys.path.append(str(repo_scanner_path.resolve()))

from workspace.manager import WorkspaceManager
from analyzer.repository_analyzer import RepositoryAnalyzer
from github_clone import clone_private_repo

from config import settings
from github_auth import (
    get_installation_token,
    get_installation_repositories
)


app = FastAPI(title="AgentCloud Backend")

github_sessions = {}

@app.get("/")
def root():

    return {
        "service": "AgentCloud Backend",
        "status": "running"
    }


@app.get("/github/setup")
async def github_setup(installation_id: int,setup_action: str | None = None):

    try:

        # Verify that this installation actually
        # belongs to our GitHub App by attempting
        # to generate an installation token.

        await get_installation_token(
            installation_id
        )

        # Generate a temporary AgentCloud session ID.

        session_id = secrets.token_urlsafe(32)

        github_sessions[session_id] = {
            "installation_id": installation_id
        }

        # Redirect user back to Streamlit.

        redirect_url = (
            f"{settings.FRONTEND_URL}"
            f"?github_connected=true"
            f"&session_id={session_id}"
        )

        return RedirectResponse(
            url=redirect_url,
            status_code=302
        )

    except Exception as e:

        print(
            f"GitHub setup error: {e}"
        )

        error_url = (
            f"{settings.FRONTEND_URL}"
            f"?github_connected=false"
        )

        return RedirectResponse(
            url=error_url,
            status_code=302
        )


@app.get("/github/repositories")
async def github_repositories(
    session_id: str
):

    session = github_sessions.get(
        session_id
    )

    if not session:

        raise HTTPException(
            status_code=401,
            detail="Invalid or expired GitHub session"
        )

    installation_id = session[
        "installation_id"
    ]

    try:

        repositories = (
            await get_installation_repositories(
                installation_id
            )
        )

        formatted_repositories = []

        for repo in repositories:

            formatted_repositories.append({
                "id": repo["id"],
                "name": repo["name"],
                "full_name": repo["full_name"],
                "private": repo["private"],
                "html_url": repo["html_url"],
                "clone_url": repo["clone_url"],
                "default_branch": repo.get(
                    "default_branch"
                )
            })

        return {
            "repositories":
                formatted_repositories
        }

    except Exception as e:

        print(
            f"Repository discovery error: {e}"
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve GitHub repositories"
        )


@app.get("/github/token")
async def github_token(
    session_id: str
):

    session = github_sessions.get(
        session_id
    )

    if not session:

        raise HTTPException(
            status_code=401,
            detail="Invalid GitHub session"
        )

    installation_id = session[
        "installation_id"
    ]

    try:

        token_data = (
            await get_installation_token(
                installation_id
            )
        )

        return {
            "expires_at":
                token_data["expires_at"],
            "token_generated": True
        }

    except Exception as e:

        print(
            f"Token generation error: {e}"
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to generate GitHub token"
        )


class AnalyzeRequest(BaseModel):
    session_id: str
    repository_id: int


@app.post("/github/analyze")
async def analyze_repository(request: AnalyzeRequest):
    session = github_sessions.get(request.session_id)
    if not session:
        raise HTTPException(status_code=401, detail="Invalid GitHub session")
        
    installation_id = session["installation_id"]
    
    try:
        # Get repos to find the clone url
        repositories = await get_installation_repositories(installation_id)
        repo_to_analyze = next((r for r in repositories if r["id"] == request.repository_id), None)
        
        if not repo_to_analyze:
            raise HTTPException(status_code=404, detail="Repository not found in this installation")
            
        clone_url = repo_to_analyze["clone_url"]
        
        # Get token to clone
        token_data = await get_installation_token(installation_id)
        access_token = token_data["token"]
        
        # Create workspace and clone
        workspace_dir = WorkspaceManager.create_workspace()
        
        try:
            repo_dir = clone_private_repo(clone_url, workspace_dir / repo_to_analyze["name"], access_token)
            
            # Analyze
            analyzer = RepositoryAnalyzer(repo_dir)
            analysis_result = analyzer.analyze()
            
            return analysis_result.model_dump()
            
        finally:
            # Always clean up
            WorkspaceManager.cleanup(workspace_dir)

    except HTTPException:
        raise
    except Exception as e:
        print(f"Analysis error: {e}")
        raise HTTPException(status_code=500, detail="Failed to analyze repository")