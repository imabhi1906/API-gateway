"""
API Gateway entry point.

Middleware order (first added = outermost, runs first on request):
1. ErrorHandling — catch exceptions from inner layers
2. CorrelationId — assign request ID early
3. Timing — measure total duration
4. Logging — access log after response
5. SecurityHeaders — attach on response
6. RateLimit — reject before proxy work
7. CORS / TrustedHost — framework middleware

Then: route handlers → service layer → httpx upstream.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.api.router import api_router
from app.core.config import get_settings
from app.core.lifecycle import lifespan
from app.middleware.auth_context import AuthContextMiddleware
from app.middleware.correlation import CorrelationIdMiddleware
from app.middleware.errors import ErrorHandlingMiddleware
from app.middleware.logging import LoggingMiddleware
from app.middleware.rate_limit import RateLimitMiddleware
from app.middleware.security_headers import SecurityHeadersMiddleware
from app.middleware.timing import TimingMiddleware


def create_app() -> FastAPI:
    settings = get_settings()

    application = FastAPI(
        title=settings.app_name,
        description=(
            "Production-style API Gateway — routes requests to mock microservices "
            "with auth, rate limiting, circuit breaking, and caching."
        ),
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
        debug=settings.debug,
    )

    application.add_middleware(ErrorHandlingMiddleware)
    application.add_middleware(CorrelationIdMiddleware)
    application.add_middleware(AuthContextMiddleware)
    application.add_middleware(TimingMiddleware)
    application.add_middleware(LoggingMiddleware)
    application.add_middleware(SecurityHeadersMiddleware)
    application.add_middleware(RateLimitMiddleware)

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID", "X-Response-Time-Ms"],
    )

    if settings.is_production:
        application.add_middleware(
            TrustedHostMiddleware,
            allowed_hosts=settings.trusted_hosts,
        )

    application.include_router(api_router)
    return application


app = create_app()
