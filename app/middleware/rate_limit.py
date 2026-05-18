"""
Rate limiting middleware — applied before expensive proxy work.

Why middleware: Rate limits are cross-cutting; every route benefits uniformly.
Redis client is read from app.state (available after lifespan startup).
"""

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.core.config import get_settings
from app.core.exceptions import RateLimitExceededError
from app.services.rate_limiter import RateLimiter

SKIP_PATHS = frozenset({"/health", "/metrics", "/docs", "/openapi.json", "/redoc"})


class RateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if request.url.path in SKIP_PATHS or request.url.path.startswith("/health"):
            return await call_next(request)

        settings = get_settings()
        redis = request.app.state.redis.get_client()
        limiter = RateLimiter(redis, settings)

        client_ip = request.client.host if request.client else "unknown"
        try:
            await limiter.check_ip(client_ip)
            user_id = getattr(request.state, "user_id", None)
            if user_id:
                await limiter.check_user(str(user_id))
        except RateLimitExceededError:
            return JSONResponse(
                status_code=429,
                content={"code": "rate_limit_exceeded", "message": "Too many requests"},
                headers={"Retry-After": "60"},
            )

        return await call_next(request)
