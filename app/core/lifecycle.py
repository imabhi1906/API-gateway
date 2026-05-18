"""
Application lifespan — startup/shutdown hooks.

Request lifecycle (high level):
1. Client → FastAPI
2. Middleware stack (correlation ID → timing → logging → errors)
3. Route handler or gateway proxy
4. Service layer → httpx upstream call
5. Response flows back through middleware
"""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.cache.redis_client import RedisManager
from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger
from app.db.session import DatabaseManager
from app.gateway.http_client import HttpClientManager

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    settings = get_settings()
    configure_logging(settings)

    db = DatabaseManager(settings)
    redis = RedisManager(settings)
    http = HttpClientManager()

    await db.connect()
    await redis.connect()
    await http.start()

    app.state.settings = settings
    app.state.db = db
    app.state.redis = redis
    app.state.http = http

    logger.info("gateway_started", app_name=settings.app_name, env=settings.app_env)

    yield

    await http.stop()
    await redis.disconnect()
    await db.disconnect()
    logger.info("gateway_stopped")
