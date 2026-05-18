"""Factory dependencies for service layer injection."""

from fastapi import Depends, Request

from app.cache.response_cache import ResponseCache
from app.core.config import Settings, get_settings
from app.gateway.circuit_breaker import CircuitBreaker
from app.gateway.http_client import HttpClientManager
from app.gateway.proxy import GatewayProxyService
from app.services.health_service import HealthService
from app.services.rate_limiter import RateLimiter


def get_http_client(request: Request) -> HttpClientManager:
    return request.app.state.http


def get_redis_client(request: Request):
    return request.app.state.redis.get_client()


async def get_circuit_breaker(
    request: Request,
    settings: Settings = Depends(get_settings),
) -> CircuitBreaker:
    return CircuitBreaker(request.app.state.redis.get_client(), settings)


async def get_response_cache(
    request: Request,
    settings: Settings = Depends(get_settings),
) -> ResponseCache:
    return ResponseCache(request.app.state.redis.get_client(), settings)


async def get_gateway_proxy(
    request: Request,
    settings: Settings = Depends(get_settings),
    http: HttpClientManager = Depends(get_http_client),
    circuit: CircuitBreaker = Depends(get_circuit_breaker),
    cache: ResponseCache = Depends(get_response_cache),
) -> GatewayProxyService:
    return GatewayProxyService(settings, http, circuit, cache)


async def get_health_service(
    request: Request,
    settings: Settings = Depends(get_settings),
    http: HttpClientManager = Depends(get_http_client),
) -> HealthService:
    return HealthService(settings, http)


async def get_rate_limiter(
    request: Request,
    settings: Settings = Depends(get_settings),
) -> RateLimiter:
    return RateLimiter(request.app.state.redis.get_client(), settings)
