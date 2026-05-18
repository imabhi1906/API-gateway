"""Auth business logic — registration, login, token refresh."""

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.jwt_handler import decode_refresh_token
from app.auth.rbac import DEFAULT_USER_ROLES
from app.core.config import Settings
from app.core.exceptions import AuthenticationError, GatewayError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.refresh_token import RefreshToken
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse


class AuthService:
    def __init__(self, session: AsyncSession, settings: Settings) -> None:
        self._session = session
        self._settings = settings

    async def register(self, data: RegisterRequest) -> User:
        existing = await self._session.execute(select(User).where(User.email == data.email))
        if existing.scalar_one_or_none():
            raise GatewayError("Email already registered", status_code=409, code="conflict")

        user = User(
            email=data.email,
            hashed_password=hash_password(data.password),
            full_name=data.full_name,
            roles=list(DEFAULT_USER_ROLES),
        )
        self._session.add(user)
        await self._session.flush()
        return user

    async def login(self, data: LoginRequest) -> TokenResponse:
        result = await self._session.execute(select(User).where(User.email == data.email))
        user = result.scalar_one_or_none()
        if not user or not verify_password(data.password, user.hashed_password):
            raise AuthenticationError("Invalid email or password")
        if not user.is_active:
            raise AuthenticationError("Account disabled")

        return await self._issue_tokens(user)

    async def refresh(self, refresh_token: str) -> TokenResponse:
        payload = decode_refresh_token(refresh_token, self._settings)
        if not payload.jti:
            raise AuthenticationError("Invalid refresh token")

        result = await self._session.execute(
            select(RefreshToken).where(RefreshToken.jti == payload.jti)
        )
        stored = result.scalar_one_or_none()
        if not stored or stored.revoked_at:
            raise AuthenticationError("Refresh token revoked")

        claims = decode_token(refresh_token, self._settings)
        exp = claims.get("exp")
        if exp and datetime.fromtimestamp(exp, tz=UTC) < datetime.now(UTC):
            raise AuthenticationError("Refresh token expired")

        user_result = await self._session.execute(select(User).where(User.id == stored.user_id))
        user = user_result.scalar_one_or_none()
        if not user:
            raise AuthenticationError("User not found")

        stored.revoked_at = datetime.now(UTC)
        return await self._issue_tokens(user)

    async def _issue_tokens(self, user: User) -> TokenResponse:
        access = create_access_token(
            str(user.id),
            settings=self._settings,
            roles=user.roles,
        )
        refresh = create_refresh_token(str(user.id), settings=self._settings)
        refresh_claims = decode_token(refresh, self._settings)
        exp = refresh_claims["exp"]
        expires_at = datetime.fromtimestamp(exp, tz=UTC)

        self._session.add(
            RefreshToken(
                jti=refresh_claims["jti"],
                user_id=user.id,
                expires_at=expires_at,
            )
        )
        await self._session.flush()

        return TokenResponse(access_token=access, refresh_token=refresh)
