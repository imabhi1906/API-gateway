"""JWT validation helpers — separate from token creation in core.security."""

from dataclasses import dataclass
from typing import Any

import jwt

from app.core.config import Settings
from app.core.exceptions import AuthenticationError


@dataclass
class TokenPayload:
    sub: str
    type: str
    roles: list[str]
    email: str | None = None
    jti: str | None = None


def decode_access_token(token: str, settings: Settings) -> TokenPayload:
    try:
        payload: dict[str, Any] = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.jwt_algorithm],
        )
    except jwt.PyJWTError as exc:
        raise AuthenticationError("Invalid or expired token") from exc

    if payload.get("type") != "access":
        raise AuthenticationError("Invalid token type")

    return TokenPayload(
        sub=str(payload["sub"]),
        type=payload["type"],
        roles=payload.get("roles") or [],
        email=payload.get("email"),
        jti=payload.get("jti"),
    )


def decode_refresh_token(token: str, settings: Settings) -> TokenPayload:
    try:
        payload: dict[str, Any] = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.jwt_algorithm],
        )
    except jwt.PyJWTError as exc:
        raise AuthenticationError("Invalid or expired refresh token") from exc

    if payload.get("type") != "refresh":
        raise AuthenticationError("Invalid token type")

    return TokenPayload(
        sub=str(payload["sub"]),
        type=payload["type"],
        roles=[],
        jti=payload.get("jti"),
    )
