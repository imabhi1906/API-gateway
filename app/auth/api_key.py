"""API key authentication for service-to-service calls."""

import secrets

from app.core.config import Settings
from app.core.exceptions import AuthenticationError


def verify_internal_api_key(key: str | None, settings: Settings) -> None:
    if not key or not secrets.compare_digest(key, settings.api_key_internal):
        raise AuthenticationError("Invalid API key")
