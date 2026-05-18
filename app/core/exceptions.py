"""Domain exceptions — mapped to HTTP responses by error middleware."""

from typing import Any


class GatewayError(Exception):
    """Base exception for gateway domain errors."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int = 500,
        code: str = "gateway_error",
        details: dict[str, Any] | None = None,
    ) -> None:
        self.message = message
        self.status_code = status_code
        self.code = code
        self.details = details or {}
        super().__init__(message)


class AuthenticationError(GatewayError):
    def __init__(self, message: str = "Authentication failed") -> None:
        super().__init__(message, status_code=401, code="authentication_error")


class AuthorizationError(GatewayError):
    def __init__(self, message: str = "Insufficient permissions") -> None:
        super().__init__(message, status_code=403, code="authorization_error")


class RateLimitExceededError(GatewayError):
    def __init__(self, message: str = "Rate limit exceeded") -> None:
        super().__init__(message, status_code=429, code="rate_limit_exceeded")


class ServiceUnavailableError(GatewayError):
    def __init__(self, message: str = "Upstream service unavailable") -> None:
        super().__init__(message, status_code=503, code="service_unavailable")


class CircuitOpenError(GatewayError):
    def __init__(self, service: str) -> None:
        super().__init__(
            f"Circuit breaker open for service: {service}",
            status_code=503,
            code="circuit_open",
            details={"service": service},
        )


class UpstreamServiceError(GatewayError):
    def __init__(self, message: str, *, status_code: int = 502) -> None:
        super().__init__(message, status_code=status_code, code="upstream_error")
