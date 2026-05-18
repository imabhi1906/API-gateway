"""
FastAPI dependencies for auth — keeps route handlers declarative.

Usage:
    @router.get("/admin", dependencies=[Depends(require_roles("admin"))])
"""

from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status

from app.auth.api_key import verify_internal_api_key
from app.auth.jwt_handler import TokenPayload, decode_access_token
from app.core.config import Settings, get_settings


@dataclass
class CurrentUser:
    id: str
    email: str | None
    roles: list[str]


async def get_optional_user(
    authorization: Annotated[str | None, Header()] = None,
    settings: Settings = Depends(get_settings),
) -> CurrentUser | None:
    if not authorization or not authorization.lower().startswith("bearer "):
        return None
    token = authorization.split(" ", 1)[1]
    try:
        payload = decode_access_token(token, settings)
    except Exception:
        return None
    return CurrentUser(
        id=payload.sub,
        email=payload.email,
        roles=payload.roles,
    )


async def get_current_user(
    user: Annotated[CurrentUser | None, Depends(get_optional_user)],
) -> CurrentUser:
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def require_roles(*required_roles: str):
    """Factory for role-based access control dependency."""

    async def _check(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if not required_roles:
            return user
        if not any(role in user.roles for role in required_roles):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        return user

    return _check


async def get_internal_api_key(
    x_api_key: Annotated[str | None, Header(alias="X-API-Key")] = None,
    settings: Settings = Depends(get_settings),
) -> str:
    verify_internal_api_key(x_api_key, settings)
    return x_api_key or ""


async def get_token_payload(
    authorization: Annotated[str | None, Header()] = None,
    settings: Settings = Depends(get_settings),
) -> TokenPayload:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")
    token = authorization.split(" ", 1)[1]
    try:
        return decode_access_token(token, settings)
    except Exception as exc:
        raise HTTPException(status_code=401, detail="Invalid token") from exc
