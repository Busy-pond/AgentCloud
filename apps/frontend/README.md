# AgentCloud Frontend

The AgentCloud Frontend (`apps/frontend`) is a [Streamlit](https://streamlit.io/)-based web application that provides the user interface for interacting with the AgentCloud platform.

---

## Core Interaction Flow

```mermaid
sequenceDiagram
    participant U as User
    participant F as Streamlit Frontend
    participant B as FastAPI Backend
    
    U->>F: Authenticate via GitHub
    F->>B: GET /github/setup
    B-->>F: Session ID
    U->>F: View Repositories
    F->>B: GET /github/repositories
    B-->>F: Repo List
    U->>F: Click Analyze
    F->>B: POST /github/analyze
    B-->>F: Architecture JSON Data
```

## Features

| Feature | Component | Description |
|---------|-----------|-------------|
| **GitHub OAuth Flow** | Authentication | Allows users to securely connect their GitHub account and authorize the AgentCloud GitHub App to access specific repositories. |
| **Repository Management** | Dashboard | Fetches and displays a list of authorized repositories (public and private) from the connected GitHub account. |
| **Codebase Analysis** | One-Click UI | Provides a one-click UI to trigger static analysis on selected repositories. The frontend communicates with the backend API to securely clone, scan, and display detailed tech-stack architecture data in real-time. |

---

## Core Technologies

- **Framework**: Streamlit
- **API Integration**: Python `requests` library to communicate with the FastAPI backend.

---

## Getting Started

### Prerequisites

Ensure you have your Python virtual environment activated and Streamlit installed. The backend API must be running on `http://localhost:8000` for the frontend to function correctly.

### Running the App locally

Run the Streamlit application using the following command:

```bash
streamlit run streamlit_app.py
```

The application will automatically open in your default web browser (typically at `http://localhost:8501`).
