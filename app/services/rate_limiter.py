"""
Redis sliding-window rate limiter.

Separate buckets for IP (anonymous) and user ID (authenticated).
Uses INCR + EXPIRE — production teams often use Redis CELL or Lua scripts.
"""

from redis.asyncio import Redis

from app.core.config import Settings
from app.core.exceptions import RateLimitExceededError


class RateLimiter:
    def __init__(self, redis: Redis, settings: Settings) -> None:
        self._redis = redis
        self._ip_limit = settings.rate_limit_per_minute_ip
        self._user_limit = settings.rate_limit_per_minute_user
        self._window = 60

    def _key(self, scope: str, identifier: str) -> str:
        return f"ratelimit:{scope}:{identifier}"

    async def _check(self, key: str, limit: int) -> None:
        count = await self._redis.incr(key)
        if count == 1:
            await self._redis.expire(key, self._window)
        if count > limit:
            raise RateLimitExceededError()

    async def check_ip(self, ip: str) -> None:
        await self._check(self._key("ip", ip), self._ip_limit)

    async def check_user(self, user_id: str) -> None:
        await self._check(self._key("user", user_id), self._user_limit)
