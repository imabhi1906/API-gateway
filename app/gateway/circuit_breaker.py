"""
Circuit breaker — stops hammering failing upstream services.

States: CLOSED (normal) → OPEN (fail fast) → HALF_OPEN (probe).
Stored in Redis so all gateway instances share state.
"""

import time
from enum import StrEnum

from redis.asyncio import Redis

from app.core.config import Settings
from app.core.exceptions import CircuitOpenError


class CircuitState(StrEnum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


class CircuitBreaker:
    def __init__(self, redis: Redis, settings: Settings) -> None:
        self._redis = redis
        self._failure_threshold = settings.circuit_breaker_failure_threshold
        self._recovery_timeout = settings.circuit_breaker_recovery_timeout_seconds
        self._prefix = "circuit:"

    def _keys(self, service: str) -> tuple[str, str, str]:
        base = f"{self._prefix}{service}"
        return f"{base}:state", f"{base}:failures", f"{base}:opened_at"

    async def get_state(self, service: str) -> CircuitState:
        state_key, _, opened_key = self._keys(service)
        state = await self._redis.get(state_key)
        if state == CircuitState.OPEN.value:
            opened_at = await self._redis.get(opened_key)
            if opened_at and (time.time() - float(opened_at)) >= self._recovery_timeout:
                await self._redis.set(state_key, CircuitState.HALF_OPEN.value)
                return CircuitState.HALF_OPEN
            return CircuitState.OPEN
        if state == CircuitState.HALF_OPEN.value:
            return CircuitState.HALF_OPEN
        return CircuitState.CLOSED

    async def before_call(self, service: str) -> None:
        state = await self.get_state(service)
        if state == CircuitState.OPEN:
            raise CircuitOpenError(service)

    async def record_success(self, service: str) -> None:
        state_key, failures_key, opened_key = self._keys(service)
        await self._redis.set(state_key, CircuitState.CLOSED.value)
        await self._redis.delete(failures_key, opened_key)

    async def record_failure(self, service: str) -> None:
        state_key, failures_key, opened_key = self._keys(service)
        failures = await self._redis.incr(failures_key)
        await self._redis.expire(failures_key, self._recovery_timeout * 2)

        if failures >= self._failure_threshold:
            await self._redis.set(state_key, CircuitState.OPEN.value)
            await self._redis.set(opened_key, str(time.time()))
