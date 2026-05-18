import pytest
from fakeredis.aioredis import FakeRedis

from app.core.config import get_settings
from app.core.exceptions import CircuitOpenError
from app.gateway.circuit_breaker import CircuitBreaker

get_settings.cache_clear()


@pytest.mark.asyncio
async def test_circuit_opens_after_failures() -> None:
    settings = get_settings()
    redis = FakeRedis(decode_responses=True)
    cb = CircuitBreaker(redis, settings)
    service = "users"

    for _ in range(settings.circuit_breaker_failure_threshold):
        await cb.record_failure(service)

    with pytest.raises(CircuitOpenError):
        await cb.before_call(service)
