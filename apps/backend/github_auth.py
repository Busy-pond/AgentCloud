import requests
import asyncio
from typing import Any
import socket
import requests.packages.urllib3.util.connection as urllib3_cn

def allowed_gai_family():
    return socket.AF_INET
urllib3_cn.allowed_gai_family = allowed_gai_family

from config import settings
from github_app import generate_app_jwt


async def get_installation_token(
    installation_id: int,
) -> dict:

    jwt_token = generate_app_jwt()

    url = (
        f"{settings.GITHUB_API_URL}"
        f"/app/installations/{installation_id}"
        f"/access_tokens"
    )

    headers = {
        "Authorization": f"Bearer {jwt_token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": settings.GITHUB_API_VERSION,
    }

    def _fetch():
        res = requests.post(url, headers=headers, timeout=30.0)
        res.raise_for_status()
        return res.json()

    try:
        return await asyncio.to_thread(_fetch)
    except requests.RequestException as e:
        print("GitHub installation token request failed:", e)
        if hasattr(e, 'response') and e.response is not None:
            print("Status:", e.response.status_code)
            print("Response:", e.response.text)
        raise e


async def get_installation_repositories(
    installation_id: int,
) -> list:

    token_data = await get_installation_token(
        installation_id
    )

    access_token = token_data["token"]

    url = (
        f"{settings.GITHUB_API_URL}"
        f"/installation/repositories"
    )

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": settings.GITHUB_API_VERSION,
    }

    params = {
        "per_page": 100,
    }

    def _fetch():
        res = requests.get(url, headers=headers, params=params, timeout=30.0)
        res.raise_for_status()
        return res.json()

    try:
        data = await asyncio.to_thread(_fetch)
        return data.get("repositories", [])
    except requests.RequestException as e:
        print("GitHub repository request failed:", e)
        if hasattr(e, 'response') and e.response is not None:
            print("Status:", e.response.status_code)
            print("Response:", e.response.text)
        raise e