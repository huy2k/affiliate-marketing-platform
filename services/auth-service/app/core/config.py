from __future__ import annotations

from functools import lru_cache

from affiliate_shared.config import BaseServiceSettings


class Settings(BaseServiceSettings):
    service_name: str = "auth-service"
    otel_service_name: str = "auth-service"
    database_url: str = "postgresql+asyncpg://affiliate:affiliate@postgres:5432/auth_db"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
