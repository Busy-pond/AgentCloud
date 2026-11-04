"""Frontend configuration, read from the environment (no hard-coded hosts or app slugs)."""

import os

# Server-side URL Streamlit uses to call the API (inside compose: http://backend:8000).
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000").rstrip("/")
# URL of the API as the *browser* sees it (links that leave Streamlit, e.g. the GitHub connect flow).
PUBLIC_BACKEND_URL = os.getenv("PUBLIC_BACKEND_URL", BACKEND_URL).rstrip("/")
# Direct GitHub App install page; only shown as a fallback. The connect button goes through the
# backend so it can attach a CSRF state.
GITHUB_APP_INSTALL_URL = os.getenv("GITHUB_APP_INSTALL_URL", "")


def connect_github_url() -> str:
    return f"{PUBLIC_BACKEND_URL}/github/install"


def sign_in_url() -> str:
    return f"{PUBLIC_BACKEND_URL}/github/login"
