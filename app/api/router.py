"""Aggregate all API routers."""

from fastapi import APIRouter

from app.api.v1 import auth, gateway, health, internal

api_router = APIRouter()
api_router.include_router(health.router, tags=["Health"])
api_router.include_router(auth.router, prefix="/api/v1", tags=["Auth"])
api_router.include_router(gateway.router, tags=["Gateway Proxy"])
api_router.include_router(internal.router, prefix="/internal", tags=["Internal"])
