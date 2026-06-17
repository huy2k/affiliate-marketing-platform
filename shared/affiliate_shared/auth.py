"""JWT auth utilities — issue + verify access/refresh tokens.

The shared secret is in env (`JWT_SECRET`). All services use this same secret to
verify access tokens, so they can authorize user requests without calling auth-service.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Annotated, Literal

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from pydantic import BaseModel

bearer_scheme = HTTPBearer(auto_error=False)


class TokenPayload(BaseModel):
    sub: str  # user_id
    role: Literal["publisher", "advertiser", "admin"] = "publisher"
    type: Literal["access", "refresh"] = "access"
    exp: int
    iat: int


def create_token(
    *,
    subject: str,
    role: str,
    secret: str,
    algorithm: str,
    ttl_seconds: int,
    token_type: Literal["access", "refresh"] = "access",
) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": subject,
        "role": role,
        "type": token_type,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=ttl_seconds)).timestamp()),
    }
    return jwt.encode(payload, secret, algorithm=algorithm)


def decode_token(token: str, secret: str, algorithm: str) -> TokenPayload:
    try:
        raw = jwt.decode(token, secret, algorithms=[algorithm])
        return TokenPayload(**raw)
    except (JWTError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="invalid_token",
        ) from exc


def jwt_dependency(secret: str, algorithm: str):
    """Returns a FastAPI dependency that resolves to TokenPayload (access tokens only)."""

    async def _dep(
        creds: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    ) -> TokenPayload:
        if creds is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="missing_token",
            )
        payload = decode_token(creds.credentials, secret, algorithm)
        if payload.type != "access":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="wrong_token_type",
            )
        return payload

    return _dep


def internal_key_dependency(expected_key: str):
    """Service-to-service auth via X-Internal-Key header."""

    async def _dep(x_internal_key: Annotated[str | None, Header()] = None) -> None:
        if not x_internal_key or x_internal_key != expected_key:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="invalid_internal_key",
            )

    return _dep
