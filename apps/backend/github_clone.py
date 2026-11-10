import subprocess
from pathlib import Path


def clone_private_repo(repo_url: str, destination: Path, access_token: str | dict):
    if isinstance(access_token, dict):
        token_str = access_token.get("token", "")
    else:
        token_str = str(access_token or "").strip()

    clean_url = repo_url.strip().rstrip("/")
    if token_str and clean_url.startswith("https://"):
        auth_url = clean_url.replace("https://", f"https://x-access-token:{token_str}@")
    else:
        auth_url = clean_url

    command = [
        "git",
        "clone",
        "--depth",
        "1",
        "--single-branch",
        auth_url,
        str(destination),
    ]

    result = subprocess.run(command, capture_output=True, text=True, timeout=120)

    if result.returncode != 0:
        raise RuntimeError(f"Failed to clone repository:\n{result.stderr}")

    return destination
