import subprocess
from pathlib import Path


def clone_private_repo(repo_url: str, destination: Path, access_token: str):
    if repo_url.startswith("https://"):
        auth_url = repo_url.replace("https://", f"https://x-access-token:{access_token}@")
    else:
        auth_url = repo_url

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
