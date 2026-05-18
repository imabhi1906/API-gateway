"""
Application settings loaded from environment variables.

Architecture: Single Settings class (Pydantic Settings) is the source of truth
for all configuration. Services read settings via dependency injection rather
than importing os.environ directly — this keeps config testable and explicit.
"""

from functools import lru_cache
from typing import Literal

from pydantic import Field, PostgresDsn, RedisDsn, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "API Gateway"
    app_env: Literal["development", "staging", "production"] = "development"
    debug: bool = False
    secret_key: str = Field(..., min_length=32)
    api_key_internal: str = Field(..., min_length=16)

    # Server
    host: str = "0.0.0.0"
    port: int = 8000

    # Database
    database_url: PostgresDsn

    # Redis
    redis_url: RedisDsn

    # JWT
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 15
    jwt_refresh_token_expire_days: int = 7

    # Security — stored as comma-separated strings in .env (beginner-friendly)
    cors_origins_raw: str = Field(
        default="http://localhost:3000",
        validation_alias="CORS_ORIGINS",
    )
    trusted_hosts_raw: str = Field(
        default="localhost,127.0.0.1",
        validation_alias="TRUSTED_HOSTS",
    )

    @computed_field  # type: ignore[prop-decorator]
    @property
    def cors_origins(self) -> list[str]:
        return [x.strip() for x in self.cors_origins_raw.split(",") if x.strip()]

    @computed_field  # type: ignore[prop-decorator]
    @property
    def trusted_hosts(self) -> list[str]:
        return [x.strip() for x in self.trusted_hosts_raw.split(",") if x.strip()]

    # Rate limiting
    rate_limit_per_minute_ip: int = 60
    rate_limit_per_minute_user: int = 120

    # Cache
    cache_default_ttl_seconds: int = 60

    # Circuit breaker
    circuit_breaker_failure_threshold: int = 5
    circuit_breaker_recovery_timeout_seconds: int = 30
    circuit_breaker_max_retries: int = 3

    # Service discovery — URLs map to mock microservices
    auth_service_url: str = "http://localhost:8001"
    user_service_url: str = "http://localhost:8002"
    course_service_url: str = "http://localhost:8003"
    payment_service_url: str = "http://localhost:8004"
    notification_service_url: str = "http://localhost:8005"

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def service_registry(self) -> dict[str, str]:
        """Environment-based service registry for dynamic routing."""
        return {
            "auth": str(self.auth_service_url).rstrip("/"),
            "users": str(self.user_service_url).rstrip("/"),
            "courses": str(self.course_service_url).rstrip("/"),
            "payments": str(self.payment_service_url).rstrip("/"),
            "notifications": str(self.notification_service_url).rstrip("/"),
        }


@lru_cache
def get_settings() -> Settings:
    """Cached settings instance — safe to call on every request."""
    return Settings()  # type: ignore[call-arg]
