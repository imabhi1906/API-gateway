"""
Catch-all proxy router — forwards /api/v1/* to upstream microservices.

Placed last in the app so explicit gateway routes (auth, health) take precedence.
"""

from fastapi import APIRouter, Depends, Request, Response

from app.auth.dependencies import CurrentUser, get_optional_user
from app.core.exceptions import AuthorizationError
from app.gateway.proxy import GatewayProxyService
from app.gateway.route_registry import match_route
from app.utils.dependencies import get_gateway_proxy

router = APIRouter()


@router.api_route(
    "/api/v1/{path:path}",
    methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"],
    include_in_schema=True,
)
async def proxy_to_services(
    request: Request,
    proxy: GatewayProxyService = Depends(get_gateway_proxy),
    user: CurrentUser | None = Depends(get_optional_user),
) -> Response:
    route = match_route(request.url.path, request.method)

    if route and route.auth_required and not user:
        raise AuthorizationError("Authentication required")

    if route and route.roles and user and not any(role in user.roles for role in route.roles):
        raise AuthorizationError("Insufficient permissions for this resource")

    return await proxy.forward(
        request,
        user_id=user.id if user else None,
        roles=user.roles if user else None,
    )
