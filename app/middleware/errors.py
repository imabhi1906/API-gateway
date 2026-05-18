"""
Global error handling middleware.

Why: Consistent JSON error shape for clients; domain exceptions map to HTTP codes.
Unexpected errors return 500 without leaking stack traces in production.
"""

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.core.config import get_settings
from app.core.exceptions import GatewayError
from app.core.logging import get_logger

logger = get_logger(__name__)


class ErrorHandlingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        try:
            return await call_next(request)
        except GatewayError as exc:
            return JSONResponse(
                status_code=exc.status_code,
                content={
                    "code": exc.code,
                    "message": exc.message,
                    "details": exc.details,
                },
            )
        except Exception as exc:
            settings = get_settings()
            logger.exception("unhandled_exception", path=request.url.path)
            detail = str(exc) if settings.debug else "Internal server error"
            return JSONResponse(
                status_code=500,
                content={"code": "internal_error", "message": detail},
            )
