# AgentCloud Frontend

The AgentCloud Frontend (`apps/frontend`) is a [Streamlit](https://streamlit.io/)-based web application that provides the user interface for interacting with the AgentCloud platform.

---

## Features

- **GitHub OAuth Flow**: Allows users to securely connect their GitHub account and authorize the AgentCloud GitHub App to access specific repositories.
- **Repository Management**: Fetches and displays a list of authorized repositories (public and private) from the connected GitHub account.
- **Deploy and manage apps** (`pages_modules/deployments.py`): start a deployment, watch the live pipeline timeline, review and approve the AI agent's diff, enter secrets (password inputs), read build/test/app logs, open the live URL, and Stop / Start / Redeploy / Delete.
- **Codebase Analysis**: Provides a one-click UI to trigger static analysis on selected repositories. The frontend communicates with the backend API to securely clone, scan, and display detailed tech-stack architecture data in real-time.

---

## Core Technologies

- **Framework**: Streamlit
- **API Integration**: Python `requests` library to communicate with the FastAPI backend.

---

## Getting Started

### Prerequisites

Install `requirements.txt`. Configuration comes from the environment:

| Variable | Default | Meaning |
|---|---|---|
| `BACKEND_URL` | `http://localhost:8000` | API URL used server-side by Streamlit (compose: `http://backend:8000`) |
| `PUBLIC_BACKEND_URL` | `BACKEND_URL` | API URL as the browser sees it (the GitHub connect link) |
| `GITHUB_APP_INSTALL_URL` | — | Direct install page (fallback display only; connecting goes through the backend for CSRF state) |

Sessions: after GitHub redirects back with a single-use `login_code`, the app exchanges it at
`POST /auth/session` and keeps the bearer token in server-side session state only.

### Running the App locally

Run the Streamlit application using the following command:

```bash
streamlit run streamlit_app.py
```

The application will automatically open in your default web browser (typically at `http://localhost:8501`).
