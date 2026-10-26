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

| Feature | Component | Description |
|---------|-----------|-------------|
| **Auto-Startup Orchestration** | `apps/frontend/app.py` | Automatically checks health of backend (:8000) and services, launching background processes seamlessly if they are offline. |
| **Live Telemetry & Metrics** | `components/` & `services/backend_client.py` | Displays real-time CPU, memory, process counts, and container lifecycle events from the active sandbox. |
| **Deployment Readiness Inspector** | `pages_modules/overview.py` | Displays tech-stack breakdowns, blocking deployment issues, detected databases, and missing environment secrets. |
| **AI Remediation & Git Diff UI** | `components/git_status_card.py` | Visualizes the git diff and file edits produced by the Gemini AI agent operating inside the sandbox. |
| **Test Runner & Terminal Output** | `services/test_runner.py` | Runs project pytest suites directly with pass-rate graphs and live terminal output streaming. |
| **System Architecture Visualizer** | `components/architecture_diagram.py` | Renders dynamic Mermaid system architecture diagrams reflecting pipeline state. |

---

## Core Technologies

- **Framework**: [Streamlit](https://streamlit.io/)
- **Integration**: Python `requests` client connecting to FastAPI backend REST and SSE endpoints.
- **Visualizations**: Altair, Streamlit metric widgets, Mermaid markdown charts.

---

## Getting Started

### Prerequisites

Ensure you have your Python virtual environment activated:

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
