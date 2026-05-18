"""
Configurable route registry — maps gateway paths to upstream services.

Why a registry instead of hardcoded routes:
- Add new microservice routes without touching proxy logic
- Central place for auth requirements and cache policies
- Mirrors how Kong/Envoy route tables work at a smaller scale
"""

from dataclasses import dataclass, field
from enum import StrEnum


class HttpMethod(StrEnum):
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    PATCH = "PATCH"
    DELETE = "DELETE"
    ANY = "ANY"


@dataclass(frozen=True)
class RouteDefinition:
    """Single gateway route → upstream service mapping."""

    path_prefix: str  # e.g. /api/v1/users
    service_name: str  # key in service_registry
    upstream_prefix: str  # path on upstream after strip
    methods: frozenset[HttpMethod] = field(default_factory=lambda: frozenset({HttpMethod.ANY}))
    auth_required: bool = True
    roles: frozenset[str] = field(default_factory=frozenset)
    cacheable: bool = False
    rate_limit_key: str | None = None  # custom bucket name


# Default route table — extend via config file in production
ROUTE_REGISTRY: list[RouteDefinition] = [
    # Auth service (public login/register proxied; gateway also has local auth)
    RouteDefinition(
        path_prefix="/api/v1/auth",
        service_name="auth",
        upstream_prefix="/api/v1",
        auth_required=False,
    ),
    # User service
    RouteDefinition(
        path_prefix="/api/v1/users",
        service_name="users",
        upstream_prefix="/api/v1/users",
        cacheable=True,
    ),
    RouteDefinition(
        path_prefix="/api/v1/profile",
        service_name="users",
        upstream_prefix="/api/v1/profile",
    ),
    # Courses
    RouteDefinition(
        path_prefix="/api/v1/courses",
        service_name="courses",
        upstream_prefix="/api/v1/courses",
        cacheable=True,
    ),
    # Payments — admin only for list
    RouteDefinition(
        path_prefix="/api/v1/payments",
        service_name="payments",
        upstream_prefix="/api/v1/payments",
        roles=frozenset({"admin", "user"}),
    ),
    # Notifications
    RouteDefinition(
        path_prefix="/api/v1/notifications",
        service_name="notifications",
        upstream_prefix="/api/v1/notifications",
    ),
]


def match_route(path: str, method: str) -> RouteDefinition | None:
    """Find the best matching route for an incoming request."""
    method_enum = HttpMethod(method.upper()) if method else HttpMethod.ANY
    best: RouteDefinition | None = None
    best_len = -1

    for route in ROUTE_REGISTRY:
        if not path.startswith(route.path_prefix):
            continue
        if route.methods != frozenset({HttpMethod.ANY}) and method_enum not in route.methods:
            continue
        if len(route.path_prefix) > best_len:
            best = route
            best_len = len(route.path_prefix)

    return best
