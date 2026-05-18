"""Internal endpoints — API key protected, for service-to-service ops."""

from fastapi import APIRouter, Depends

from app.auth.dependencies import get_internal_api_key
from app.core.config import Settings, get_settings

router = APIRouter()


@router.get("/registry", dependencies=[Depends(get_internal_api_key)])
async def service_registry(settings: Settings = Depends(get_settings)) -> dict[str, str]:
    """Expose service registry to internal tooling (not public)."""
    return settings.service_registry
