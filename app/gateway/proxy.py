"""
Gateway proxy service — forwards requests to upstream microservices.

This is the core of the gateway: routes stay thin; all forwarding logic lives here.
"""

from typing import Any

import httpx
from fastapi import Request, Response
from fastapi.responses import JSONResponse

from app.cache.response_cache import ResponseCache
from app.core.config import Settings
from app.core.exceptions import UpstreamServiceError
from app.core.logging import get_logger
from app.gateway.circuit_breaker import CircuitBreaker
from app.gateway.http_client import HttpClientManager
from app.gateway.retry import with_retry
from app.gateway.route_registry import RouteDefinition, match_route

logger = get_logger(__name__)

HOP_BY_HOP_HEADERS = frozenset(
    {
        "connection",
        "keep-alive",
        "proxy-authenticate",
        "proxy-authorization",
        "te",
        "trailers",
        "transfer-encoding",
        "upgrade",
        "host",
        "content-length",
    }
)


class GatewayProxyService:
    def __init__(
        self,
        settings: Settings,
        http: HttpClientManager,
        circuit_breaker: CircuitBreaker,
        response_cache: ResponseCache,
    ) -> None:
        self._settings = settings
        self._http = http
        self._circuit = circuit_breaker
        self._cache = response_cache
        self._registry = settings.service_registry

    def resolve_upstream_url(self, route: RouteDefinition, path: str, query: str) -> str:
        base = self._registry[route.service_name]
        suffix = path[len(route.path_prefix) :] or ""
        upstream_path = f"{route.upstream_prefix}{suffix}"
        url = f"{base}{upstream_path}"
        if query:
            url = f"{url}?{query}"
        return url

    def _filter_headers(self, headers: dict[str, str]) -> dict[str, str]:
        return {k: v for k, v in headers.items() if k.lower() not in HOP_BY_HOP_HEADERS}

    async def forward(
        self,
        request: Request,
        *,
        user_id: str | None = None,
        roles: list[str] | None = None,
    ) -> Response:
        path = request.url.path
        method = request.method
        query = str(request.url.query) if request.url.query else ""

        route = match_route(path, method)
        if not route:
            return JSONResponse(
                status_code=404,
                content={"code": "route_not_found", "message": f"No route for {path}"},
            )

        if route.cacheable and method == "GET":
            cached = await self._cache.get(method, path, query)
            if cached:
                return JSONResponse(
                    status_code=cached["status_code"],
                    content=cached.get("body"),
                    headers=cached.get("headers", {}),
                )

        await self._circuit.before_call(route.service_name)
        upstream_url = self.resolve_upstream_url(route, path, query)

        body = await request.body()
        headers = self._filter_headers(dict(request.headers))
        headers["X-Forwarded-For"] = request.client.host if request.client else "unknown"
        if user_id:
            headers["X-User-Id"] = user_id
        if roles:
            headers["X-User-Roles"] = ",".join(roles)

        async def _do_request() -> httpx.Response:
            return await self._http.client.request(
                method=method,
                url=upstream_url,
                headers=headers,
                content=body if body else None,
            )

        try:
            upstream = await with_retry(_do_request, settings=self._settings)
        except httpx.HTTPError as exc:
            await self._circuit.record_failure(route.service_name)
            logger.error("upstream_request_failed", service=route.service_name, error=str(exc))
            raise UpstreamServiceError(f"Failed to reach {route.service_name}") from exc

        if upstream.status_code >= 500:
            await self._circuit.record_failure(route.service_name)
        else:
            await self._circuit.record_success(route.service_name)

        response_headers = {
            k: v
            for k, v in upstream.headers.items()
            if k.lower() not in HOP_BY_HOP_HEADERS
        }

        content_type = upstream.headers.get("content-type", "")
        if "application/json" in content_type:
            try:
                body_json: Any = upstream.json()
            except Exception:
                body_json = None
            response = JSONResponse(
                status_code=upstream.status_code,
                content=body_json,
                headers=response_headers,
            )
            if route.cacheable and method == "GET" and upstream.status_code == 200:
                await self._cache.set(
                    method,
                    path,
                    query,
                    {
                        "status_code": upstream.status_code,
                        "body": body_json,
                        "headers": dict(response_headers),
                    },
                )
            return response

        return Response(
            content=upstream.content,
            status_code=upstream.status_code,
            headers=response_headers,
            media_type=upstream.headers.get("content-type"),
        )
