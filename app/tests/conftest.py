"""Pytest fixtures — fakeredis and test settings."""

import os

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

# Set env before importing app
os.environ.setdefault("SECRET_KEY", "test-secret-key-minimum-32-characters-long")
os.environ.setdefault("API_KEY_INTERNAL", "test-internal-api-key")
os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://gateway:gateway@localhost:5432/gateway_db")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")

from app.core.config import get_settings

get_settings.cache_clear()


@pytest.fixture(autouse=True)
def _reload_settings() -> None:
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest_asyncio.fixture
async def client() -> AsyncClient:
    from app.main import app

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
