import subprocess
from pathlib import Path

def clone_private_repo(repo_url: str, destination: Path, access_token: str):
    command = [
        "git", "-c", f"http.extraheader=Authorization: Bearer {access_token}", "clone", "--depth", "1", 
        "--single-branch", repo_url, str(destination)
    ]

    result = subprocess.run(command, capture_output=True, text=True, timeout=120)

    if result.returncode != 0:
        raise RuntimeError(f"Failed to clone repository:\n{result.stderr}")

    
    return destination
