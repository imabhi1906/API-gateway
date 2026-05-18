from fastapi import APIRouter, Depends, Response
from fastapi.responses import PlainTextResponse

from app.core.config import Settings, get_settings
from app.monitoring.metrics import metrics_payload
from app.schemas.gateway import HealthResponse, ServiceHealthResponse
from app.services.health_service import HealthService
from app.utils.dependencies import get_health_service

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health(settings: Settings = Depends(get_settings)) -> HealthResponse:
    return HealthResponse(
        status="healthy",
        version="0.1.0",
        environment=settings.app_env,
    )


@router.get("/health/services", response_model=list[ServiceHealthResponse])
async def services_health(
    health_service: HealthService = Depends(get_health_service),
) -> list[ServiceHealthResponse]:
    return await health_service.check_all_services()


@router.get("/metrics")
async def metrics() -> Response:
    return PlainTextResponse(
        content=metrics_payload(),
        media_type="text/plain; version=0.0.4; charset=utf-8",
    )
