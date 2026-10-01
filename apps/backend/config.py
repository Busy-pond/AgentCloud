import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    GITHUB_APP_ID = os.getenv("GITHUB_APP_ID")
    GITHUB_APP_NAME = os.getenv("GITHUB_APP_NAME")
    GITHUB_PRIVATE_KEY_PATH = os.getenv("GITHUB_PRIVATE_KEY_PATH")
    GITHUB_API_URL = os.getenv("GITHUB_API_URL", "https://api.github.com")
    GITHUB_API_VERSION = os.getenv("GITHUB_API_VERSION", "2022-11-28")
    BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")
    FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:8501")
    REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    DOCKER_TESTER_URL = os.getenv("DOCKER_TESTER_URL")
    SANDBOX_IMAGE = os.getenv("SANDBOX_IMAGE", "agentcloud-analyzer-sandbox:latest")
    # AI Remediation Agent
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")

settings = Settings()