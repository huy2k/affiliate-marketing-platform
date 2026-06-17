from __future__ import annotations

from functools import lru_cache

from affiliate_shared.config import BaseServiceSettings


class Settings(BaseServiceSettings):
    service_name: str = "campaign-service"
    otel_service_name: str = "campaign-service"
    database_url: str = "postgresql+asyncpg://affiliate:affiliate@postgres:5432/campaign_db"

    # Kafka
    kafka_bootstrap_servers: str = "kafka:9092"
    kafka_campaign_topic: str = "campaign.events"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
