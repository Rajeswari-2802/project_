"""
Login tokens (JWT).

After a correct email + password, the backend gives the browser a signed
token. The browser sends it with every request in the header:

    Authorization: Bearer <token>

The token holds the user id and an expiry time, signed with SECRET_KEY,
so it cannot be edited without the backend noticing.
"""

from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt

from config.settings import settings

ALGORITHM = "HS256"


def create_access_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        "type": "access",
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str) -> Optional[int]:
    """Return the user id, or None if the token is invalid, edited or expired."""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.PyJWTError:
        return None
    if payload.get("type") != "access":
        return None
    try:
        return int(payload["sub"])
    except (KeyError, ValueError):
        return None
