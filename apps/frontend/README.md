# AgentCloud Frontend (Streamlit Dashboard)

The AgentCloud Streamlit Dashboard (`apps/frontend`) is an interactive analytics, testing, and observability console for the AgentCloud platform. It allows developers to monitor live execution pipelines, view sandbox telemetry, inspect AI remediation diffs, and trigger manual test suites.

---

## Core Interaction Flow

```mermaid
sequenceDiagram
    participant U as User
    participant F as Streamlit Frontend (:8501)
    participant B as FastAPI Backend (:8000)
    participant S as Docker Sandbox
    
    U->>F: Open Dashboard
    F->>B: Auto-verify / Auto-start Backend & Docker Tester
    U->>F: Select Repository & Trigger Analysis
    F->>B: POST /github/analyze
    B->>S: Run deep inspection in container
    S-->>B: Return DeploymentReadinessAnalysis
    B-->>F: Display Readiness, Issues & Architecture
    U->>F: Trigger AI Remediation
    F->>B: POST /remediate/{sandbox_id}
    F->>B: Poll /remediate/{sandbox_id}/changes & /sandboxes/{id}/logs
    B-->>F: Display Git Diff, Metrics & Live Logs
```

---

## Features

- **GitHub OAuth Flow**: Allows users to securely connect their GitHub account and authorize the AgentCloud GitHub App to access specific repositories.
- **Repository Management**: Fetches and displays a list of authorized repositories (public and private) from the connected GitHub account.
- **Deploy and manage apps** (`pages_modules/deployments.py`): start a deployment, watch the live pipeline timeline, review and approve the AI agent's diff, enter secrets (password inputs), read build/test/app logs, open the live URL, and Stop / Start / Redeploy / Delete.
- **Codebase Analysis**: Provides a one-click UI to trigger static analysis on selected repositories. The frontend communicates with the backend API to securely clone, scan, and display detailed tech-stack architecture data in real-time.

---

## Core Technologies

- **Framework**: [Streamlit](https://streamlit.io/)
- **Integration**: Python `requests` client connecting to FastAPI backend REST and SSE endpoints.
- **Visualizations**: Altair, Streamlit metric widgets, Mermaid markdown charts.

---

## Getting Started

### Prerequisites

Install `requirements.txt`. Configuration comes from the environment:

| Variable | Default | Meaning |
| --- | --- | --- |
| `BACKEND_URL` | `http://localhost:8000` | API URL used server-side by Streamlit (compose: `http://backend:8000`) |
| `PUBLIC_BACKEND_URL` | `BACKEND_URL` | API URL as the browser sees it (the GitHub connect link) |
| `GITHUB_APP_INSTALL_URL` | — | Direct install page (fallback display only; connecting goes through the backend for CSRF state) |

Sessions: after GitHub redirects back with a single-use `login_code`, the app exchanges it at
`POST /auth/session` and keeps the bearer token in server-side session state only.

### Running the App locally

Run the Streamlit application using the following command:

```bash
source .venv/bin/activate
pip install -r apps/frontend/requirements.txt
```

### Running the App Locally

Run the Streamlit application using:

```bash
streamlit run apps/frontend/app.py
```

*(or from `apps/frontend`: `streamlit run app.py` or `streamlit run streamlit_app.py`)*

The dashboard will open automatically in your browser at `http://localhost:8501`. If the backend API is not yet running, the application can automatically start it in the background.
