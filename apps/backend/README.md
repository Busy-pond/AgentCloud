# AgentCloud Backend API

The AgentCloud Backend (`apps/backend`) is a FastAPI-based web service that serves as the central control plane for the AgentCloud platform. It orchestrates user authentication, project and repository metadata persistence, GitHub integrations, codebase inspection, sandboxed AI remediation, and containerized deployment workflows.

---

## Features

- **JWT Authentication & User Management**: Secure user registration, login, profile management, and token refresh (`/api/auth`, `/api/users`).
- **Project & Repository Domain Management**: Full CRUD persistence for user projects, registered repositories, and metadata backed by PostgreSQL and SQLAlchemy (`/api/projects`, `/api/repositories`).
- **GitHub App Integration**: Handles OAuth flows, installation token minting, and access validation (`/github/setup`, `/github/repositories`, `/github/token`).
- **Sandboxed Repository Analysis**: Securely clones repositories into isolated Docker sandbox containers and executes the deep inspection engine (`/github/analyze`).
- **AI Remediation Engine**: Coordinates the Gemini/Groq LLM remediation agent inside sandboxes to automatically repair missing configs, Dockerfiles, and dependencies (`/remediate`).
- **Real-Time Sandbox Observability**: Live metrics, process tables, log event streams, timeline audit logs, and Server-Sent Events (SSE) streaming (`/sandboxes`).
- **Deployment Orchestration**: Asynchronous deployment state machine and lifecycle management (`/deployments`).

---

## Core Technologies & Stack

- **Framework**: [FastAPI](https://fastapi.tiangolo.com/) (Python 3.12, Uvicorn, Pydantic v2)
- **Database & ORM**: PostgreSQL via `asyncpg` + [SQLAlchemy 2.0 (async)](https://www.sqlalchemy.org/)
- **Migrations**: [Alembic](https://alembic.sqlalchemy.org/)
- **Authentication**: JWT (`pyjwt`), password hashing (`passlib`/`bcrypt`)
- **AI / LLM Providers**: Gemini API (`google-genai`), Groq API (`groq`), OpenAI SDK
- **Sandbox & Execution**: `services/docker-tester` (Docker SDK) and `services/repo-scanner`

---

## Backend Architecture Flow

```mermaid
graph TD
    A[Frontend Clients<br/>Next.js Web / Streamlit] -->|HTTP / SSE| B(FastAPI Backend :8000)
    B -->|User / Projects DB| DB[(PostgreSQL Database)]
    B -->|OAuth / Repos| C[GitHub API]
    B -->|Orchestrate Sandbox| D[Docker Tester Engine]
    D -->|Executes In Container| E[Docker Sandbox Container]
    E -->|Analyze / Remediate| F[AI Remediation & Scanner]
```

---

## API Endpoints Reference

### 1. Authentication (`/api/auth`)
| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/auth/register` | Register a new user account with email, username, and password. |
| `POST` | `/api/auth/login` | Authenticate credentials and receive access + refresh JWTs. |
| `POST` | `/api/auth/refresh` | Exchange a valid refresh token for a new access token. |
| `GET`  | `/api/auth/me` | Fetch authenticated user information. |

### 2. User Profile (`/api/users`)
| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET`   | `/api/users/me` | Get profile details for the currently logged-in user. |
| `PATCH` | `/api/users/me` | Update username, email, or password. |

### 3. Projects & Repositories (`/api/projects`, `/api/repositories`)
| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST`   | `/api/projects` | Create a new project. |
| `GET`    | `/api/projects` | List all projects belonging to the current user. |
| `GET`    | `/api/projects/{project_id}` | Retrieve details of a specific project. |
| `PATCH`  | `/api/projects/{project_id}` | Update project metadata or status. |
| `DELETE` | `/api/projects/{project_id}` | Delete a project and cascade-delete associated repositories. |
| `POST`   | `/api/projects/{project_id}/repositories` | Register a repository under a project. |
| `GET`    | `/api/projects/{project_id}/repositories` | List all repositories linked to a project. |
| `GET`    | `/api/repositories/{repository_id}` | Retrieve repository metadata. |
| `PATCH`  | `/api/repositories/{repository_id}` | Update repository settings or detected tech stack. |
| `DELETE` | `/api/repositories/{repository_id}` | Remove a repository from a project. |

### 4. GitHub Integration & Analysis (`/github`)
| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET`  | `/github/setup` | GitHub App callback handler validating installation IDs. |
| `GET`  | `/github/repositories` | List repositories accessible by the GitHub App installation. |
| `GET`  | `/github/token` | Mint an ephemeral installation token for git operations. |
| `POST` | `/github/analyze` | Clone repository inside an isolated sandbox and return `DeploymentReadinessAnalysis`. |

### 5. AI Remediation Engine (`/remediate`)
| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/remediate/{sandbox_id}` | Launch an asynchronous AI remediation job in the target sandbox. |
| `GET`  | `/remediate/{sandbox_id}/status` | Check remediation job status (`QUEUED`, `RUNNING`, `SUCCESS`, `FAILED`). |
| `GET`  | `/remediate/{sandbox_id}/result` | View executed tool calls, LLM reasoning, and generated artifacts. |
| `GET`  | `/remediate/{sandbox_id}/changes` | Retrieve git diff summary and file modifications applied in sandbox. |

### 6. Sandbox Observability (`/sandboxes`)
| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/sandboxes/{sandbox_id}` | Get current snapshot of sandbox state and configuration. |
| `GET` | `/sandboxes/{sandbox_id}/metrics` | Fetch real-time CPU, memory, and I/O metrics. |
| `GET` | `/sandboxes/{sandbox_id}/processes` | List active processes running inside the container. |
| `GET` | `/sandboxes/{sandbox_id}/logs` | Retrieve structured execution and container logs. |
| `GET` | `/sandboxes/{sandbox_id}/timeline` | Audit history of sandbox lifecycle state transitions. |
| `GET` | `/sandboxes/{sandbox_id}/security` | Security status and isolation compliance report. |
| `GET` | `/sandboxes/{sandbox_id}/events` | Server-Sent Events (SSE) live telemetry stream. |

### 7. Deployments (`/deployments`)
| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/deployments` | Trigger an asynchronous deployment workflow for a repository. |
| `GET`  | `/deployments/{deployment_id}` | Retrieve current status and logs of a deployment. |

---

## Getting Started

### Prerequisites

1. Python 3.12+ activated in your virtual environment:
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. Environment configuration:
   Create a `.env` file in the project root or `apps/backend/.env`:
   ```env
   DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/agentcloud
   JWT_SECRET_KEY=your-secure-jwt-secret-key
   GITHUB_APP_ID=your-github-app-id
   GITHUB_PRIVATE_KEY_PATH=/path/to/private-key.pem
   GROQ_API_KEY=your-groq-api-key
   # or GOOGLE_API_KEY=your-gemini-key
   ```

3. Database Migrations:
   Run database schema migrations using Alembic:
   ```bash
   alembic upgrade head
   ```

### Running the API locally

Start the backend server using Uvicorn:

```bash
uvicorn apps.backend.main:app --reload --port 8000
```
*(Or from within `apps/backend`: `uvicorn main:app --reload --port 8000`)*

The interactive OpenAPI/Swagger docs will be available at:
`http://localhost:8000/docs`
