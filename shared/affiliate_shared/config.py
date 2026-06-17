"""12-Factor configuration via Pydantic BaseSettings.

Each service subclasses BaseServiceSettings and adds its own fields.
Values are populated from environment variables.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class BaseServiceSettings(BaseSettings):
    """Settings shared by every service."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Identity
    service_name: str = "affiliate-service"
    environment: Literal["development", "staging", "production"] = "development"
    log_level: str = "INFO"

    # JWT (shared secret across services so each can verify access tokens)
    jwt_secret: str = Field(default="dev-secret-change-me-32-characters-long")
    jwt_algorithm: str = "HS256"
    jwt_access_ttl_seconds: int = 900
    jwt_refresh_ttl_seconds: int = 60 * 60 * 24 * 30

    # Internal service-to-service auth
    internal_api_key: str = "internal-svc-key-change-me"

    # Infra (most services need at least one of these)
    redis_url: str = "redis://redis:6379/0"
    kafka_bootstrap_servers: str = "redpanda:9092"
    kafka_client_id: str = "affiliate-platform"

    # Topics
    topic_clicks: str = "clicks.v1"
    topic_conversions: str = "conversions.v1"
    topic_applications: str = "applications.v1"
    topic_dlq_suffix: str = ".dlq"

    # Telemetry
    otel_exporter_otlp_endpoint: str = "http://otel-collector:4318"
    otel_service_name: str = "affiliate-service"
    otel_traces_sampler: str = "parentbased_always_on"
    otel_enabled: bool = True

    # Cross-service URLs (only used where needed)
    tracking_service_url: str = "http://tracking-service:8003"
    campaign_service_url: str = "http://campaign-service:8002"
    auth_service_url: str = "http://auth-service:8001"
    public_tracking_domain: str = "http://localhost:8003"


@lru_cache(maxsize=1)
def get_base_settings() -> BaseServiceSettings:
    return BaseServiceSettings()
