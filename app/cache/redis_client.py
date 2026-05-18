"""Redis connection manager — shared by cache and rate limiting."""

from redis.asyncio import Redis

from app.core.config import Settings


class RedisManager:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self.client: Redis | None = None

    async def connect(self) -> None:
        self.client = Redis.from_url(
            str(self._settings.redis_url),
            encoding="utf-8",
            decode_responses=True,
        )
        await self.client.ping()

    async def disconnect(self) -> None:
        if self.client:
            await self.client.aclose()

    def get_client(self) -> Redis:
        if not self.client:
            raise RuntimeError("Redis not connected")
        return self.client
