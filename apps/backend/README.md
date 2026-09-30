# AgentCloud Backend API

The AgentCloud Backend (`apps/backend`) is a FastAPI-based web service that serves as the central control plane for the AgentCloud platform. It orchestrates GitHub integrations, coordinates codebase analysis, and manages deployments by interacting with the underlying core services (`repo-scanner` and `docker-tester`).

---

## Features

- **GitHub App Integration**: Handles OAuth flows, retrieves installation tokens, and manages authorized repository access (`/github/setup`, `/github/repositories`).
- **Repository Analysis Orchestration**: Provides the `/github/analyze` endpoint which securely clones repositories into temporary workspaces and triggers the `repo-scanner` service to analyze the repository's tech stack and configuration.
- **Deployment Management**: Manages async deployment tasks and orchestrates sandbox containers using the `docker-tester` service (`/deployments`).
- **Background Tasks**: Uses FastAPI `BackgroundTasks` (with potential future Celery support) for long-running processes like sandbox executions.

---

## Core Technologies

- **Framework**: [FastAPI](https://fastapi.tiangolo.com/)
- **Integration**: GitHub Apps (PyGithub / Requests)
- **Dependencies**: Relies on `services/repo-scanner` and `services/docker-tester` for heavy lifting.

---

## API Endpoints

### GitHub Auth & Repositories
- `GET /github/setup`: Validates GitHub App installation and redirects to the frontend with a session ID.
- `GET /github/repositories`: Lists all repositories authorized for the connected GitHub App installation.
- `GET /github/token`: Generates an ephemeral GitHub installation access token for repository operations.

### Analysis & Deployments
- `POST /github/analyze`: Clones a selected repository into an isolated workspace and runs the structure/tech-stack analyzer. Returns a detailed `RepositoryAnalysis` JSON.
- `POST /deployments`: Triggers an async deployment process for a given repository.
- `GET /deployments/{deployment_id}`: Retrieves the status of a deployment.

---

## Getting Started

### Prerequisites
Make sure you have the virtual environment activated and the required dependencies installed (from the project root `requirements.txt`).

### Running the API locally

You can run the backend server using Uvicorn:

```bash
uvicorn main:app --reload --port 8000
```

The API will be available at `http://localhost:8000`. You can access the auto-generated Swagger UI documentation at `http://localhost:8000/docs`.
