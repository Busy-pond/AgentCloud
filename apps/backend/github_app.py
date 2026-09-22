import time
import jwt
from config import settings

def generate_app_jwt() -> str:
    with open(settings.GITHUB_PRIVATE_KEY_PATH, "r") as f:
        private_key = f.read()

    now = int(time.time())
    payload = {
        "iat": now - 60,
        "exp": now + (10 * 60),
        "iss": settings.GITHUB_APP_ID,
    }

    token = jwt.encode(payload, private_key, algorithm="RS256")
    return token