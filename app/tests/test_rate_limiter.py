import pytest
from fakeredis.aioredis import FakeRedis

from app.core.config import get_settings
from app.core.exceptions import RateLimitExceededError
from app.services.rate_limiter import RateLimiter

get_settings.cache_clear()


@pytest.mark.asyncio
async def test_ip_rate_limit() -> None:
    settings = get_settings()
    settings.rate_limit_per_minute_ip = 3
    redis = FakeRedis(decode_responses=True)
    limiter = RateLimiter(redis, settings)

    await limiter.check_ip("1.2.3.4")
    await limiter.check_ip("1.2.3.4")
    await limiter.check_ip("1.2.3.4")

    with pytest.raises(RateLimitExceededError):
        await limiter.check_ip("1.2.3.4")
