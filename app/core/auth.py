from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt.exceptions import PyJWKClientConnectionError, PyJWTError

from ...config import settings
from ..integrations.supabase_auth import verified_user

bearer = HTTPBearer(auto_error=False)


def current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> UUID:
    unauthorized = HTTPException(401, "Invalid or missing access token", headers={"WWW-Authenticate": "Bearer"})
    if credentials is None:
        raise unauthorized
    if not settings.supabase_url:
        raise HTTPException(503, "Authentication unavailable")
    issuer = f"{settings.supabase_url.rstrip('/')}/auth/v1"
    try:
        return verified_user(credentials.credentials, issuer)
    except PyJWKClientConnectionError:
        raise HTTPException(503, "Authentication unavailable") from None
    except (PyJWTError, ValueError):
        raise unauthorized from None
