import httpx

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

    async with httpx.AsyncClient(timeout=30.0) as client:

        response = await client.post(
            url,
            headers=headers,
        )

    if response.status_code >= 400:
        print("GitHub installation token request failed")
        print("Status:", response.status_code)
        print("Response:", response.text)

    response.raise_for_status()

    return response.json()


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

    async with httpx.AsyncClient(timeout=30.0) as client:

        response = await client.get(
            url,
            headers=headers,
            params=params,
        )

    if response.status_code >= 400:
        print("GitHub repository request failed")
        print("Status:", response.status_code)
        print("Response:", response.text)

    response.raise_for_status()

    data = response.json()

    return data.get("repositories", [])