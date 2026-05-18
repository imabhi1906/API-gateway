"""
Response caching with Redis.

Cache key = hash(method + path + query + selective headers).
Only GET requests are cached by default — safe for idempotent reads.
"""

import hashlib
import json
from typing import Any

from redis.asyncio import Redis

from app.core.config import Settings


class ResponseCache:
    def __init__(self, redis: Redis, settings: Settings) -> None:
        self._redis = redis
        self._default_ttl = settings.cache_default_ttl_seconds
        self._prefix = "cache:response:"

    def _build_key(self, method: str, path: str, query: str) -> str:
        raw = f"{method}:{path}:{query}"
        digest = hashlib.sha256(raw.encode()).hexdigest()[:32]
        return f"{self._prefix}{digest}"

    async def get(self, method: str, path: str, query: str) -> dict[str, Any] | None:
        key = self._build_key(method, path, query)
        data = await self._redis.get(key)
        if not data:
            return None
        return json.loads(data)

    async def set(
        self,
        method: str,
        path: str,
        query: str,
        payload: dict[str, Any],
        *,
        ttl: int | None = None,
    ) -> None:
        key = self._build_key(method, path, query)
        await self._redis.setex(key, ttl or self._default_ttl, json.dumps(payload))

    async def invalidate_prefix(self, path_prefix: str) -> int:
        """Best-effort invalidation — production would use cache tags."""
        # Simplified: not scanning all keys in demo; extend with SCAN in prod
        return 0
