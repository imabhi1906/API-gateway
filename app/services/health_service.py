"""Health checks for gateway and upstream services."""

import time

import httpx

from app.core.config import Settings
from app.gateway.http_client import HttpClientManager
from app.schemas.gateway import ServiceHealthResponse


class HealthService:
    def __init__(self, settings: Settings, http: HttpClientManager) -> None:
        self._settings = settings
        self._http = http

    async def check_upstream(self, name: str, base_url: str) -> ServiceHealthResponse:
        start = time.perf_counter()
        try:
            response = await self._http.client.get(f"{base_url}/health", timeout=3.0)
            latency = (time.perf_counter() - start) * 1000
            status = "healthy" if response.status_code == 200 else "degraded"
            return ServiceHealthResponse(
                service=name,
                status=status,
                latency_ms=round(latency, 2),
            )
        except httpx.HTTPError as exc:
            return ServiceHealthResponse(
                service=name,
                status="unhealthy",
                error=str(exc),
            )

    async def check_all_services(self) -> list[ServiceHealthResponse]:
        results = []
        for name, url in self._settings.service_registry.items():
            results.append(await self.check_upstream(name, url))
        return results
