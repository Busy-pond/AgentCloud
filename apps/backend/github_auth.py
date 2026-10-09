import requests
import asyncio
from typing import Any
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from config import settings
from github_app import generate_app_jwt


def _session() -> requests.Session:
    # GitHub connectivity from this host is intermittent: fail fast and retry.
    retry = Retry(
        total=5,
        connect=5,
        read=2,
        backoff_factor=0.5,
        status_forcelist=(502, 503, 504),
        allowed_methods=None,
    )
    s = requests.Session()
    s.mount("https://", HTTPAdapter(max_retries=retry))
    return s


REQUEST_TIMEOUT = (5.0, 30.0)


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
        res = _session().post(url, headers=headers, timeout=REQUEST_TIMEOUT)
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
        res = _session().get(url, headers=headers, params=params, timeout=REQUEST_TIMEOUT)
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