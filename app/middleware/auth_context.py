"""
Optional auth context middleware.

Parses Bearer token when present and binds user_id to request.state
so rate limiting can apply per-user buckets before the route runs.
"""

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from app.auth.jwt_handler import decode_access_token
from app.core.config import get_settings


class AuthContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        auth = request.headers.get("Authorization", "")
        if auth.lower().startswith("bearer "):
            token = auth.split(" ", 1)[1]
            try:
                payload = decode_access_token(token, get_settings())
                request.state.user_id = payload.sub
                request.state.user_roles = payload.roles
            except Exception:
                pass
        return await call_next(request)
