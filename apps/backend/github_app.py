# import time
# import jwt
# from config import settings

# def generate_app_jwt() -> str:
#     if settings.GITHUB_PRIVATE_KEY_PATH is None:
#         raise ValueError("GITHUB_PRIVATE_KEY_PATH must be set")
    
#     with open(settings.GITHUB_PRIVATE_KEY_PATH, "r") as f:
#         private_key = f.read()

#     now = int(time.time())
#     payload = {
#         "iat": now - 60,
#         "exp": now + (10 * 60),
#         "iss": settings.GITHUB_APP_ID,
#     }

#     token = jwt.encode(payload, private_key, algorithm="RS256")
#     return token

import time
from pathlib import Path

import jwt

from config import settings


def generate_app_jwt() -> str:
    """
    Generate a JWT used to authenticate as the GitHub App.

    GitHub requires:
    - RS256 signing
    - iss = GitHub App ID
    - iat slightly in the past to tolerate clock drift
    - exp <= 10 minutes from iat
    """

    # pyrefly: ignore [bad-argument-type]
    private_key_path = Path(settings.GITHUB_PRIVATE_KEY_PATH)

    # If the .env contains only a filename, resolve it relative
    # to the backend working directory.
    if not private_key_path.is_absolute():
        private_key_path = Path.cwd() / private_key_path

    if not private_key_path.exists():
        raise FileNotFoundError(
            f"GitHub App private key not found: {private_key_path}"
        )

    private_key = private_key_path.read_text(
        encoding="utf-8"
    )

    now = int(time.time())

    payload = {
        "iat": now - 60,
        "exp": now + 540,
        "iss": str(settings.GITHUB_APP_ID),
    }

    token = jwt.encode(
        payload,
        private_key,
        algorithm="RS256",
    )

    return token