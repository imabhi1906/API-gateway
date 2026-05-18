"""
Request/response logging middleware.

Why: Central access logs with method, path, status, duration.
Runs after timing middleware so duration_ms is available.
"""

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from app.core.logging import get_logger

logger = get_logger("access")


class LoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        response = await call_next(request)
        duration = getattr(request.state, "duration_ms", None)
        logger.info(
            "http_request",
            method=request.method,
            path=request.url.path,
            status=response.status_code,
            duration_ms=duration,
            client=request.client.host if request.client else None,
        )
        return response
