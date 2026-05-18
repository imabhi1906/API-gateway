from typing import Any

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    version: str
    environment: str


class ServiceHealthResponse(BaseModel):
    service: str
    status: str
    latency_ms: float | None = None
    error: str | None = None


class ProxyResponse(BaseModel):
    """Optional wrapper when gateway returns JSON directly."""

    data: Any
