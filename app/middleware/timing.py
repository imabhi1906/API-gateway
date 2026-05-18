"""
Request timing middleware.

Why: Latency headers help clients and APM tools without parsing logs.
Also stores duration on request.state for structured logging.
"""

import time

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response


class TimingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        start = time.perf_counter()
        response = await call_next(request)
        duration_ms = (time.perf_counter() - start) * 1000
        request.state.duration_ms = duration_ms
        response.headers["X-Response-Time-Ms"] = f"{duration_ms:.2f}"
        return response
