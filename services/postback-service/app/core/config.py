from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="allow")

    SERVICE_NAME: str = "postback-service"
    HOST: str = "0.0.0.0"
    PORT: int = 8004

    # PostgreSQL
    DATABASE_URL: str = "postgresql+asyncpg://user:password@localhost:5432/affiliate_postback"

    # Redis (for idempotency)
    REDIS_URL: str = "redis://localhost:6379/1"
    IDEMPOTENCY_TTL: int = 86400  # 24 hours

    # Kafka
    KAFKA_BOOTSTRAP_SERVERS: str = "localhost:9092"
    KAFKA_CONVERSION_TOPIC: str = "conversions"
    KAFKA_PRODUCER_MAX_RETRIES: int = 3

    # JWT
    JWT_SECRET_KEY: str = "dev-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"

    # Observability
    OTEL_EXPORTER_OTLP_ENDPOINT: str = "http://localhost:4317"
    ENABLE_TRACING: bool = True

    # Services
    AUTH_SERVICE_URL: str = "http://localhost:8001"


settings = Settings()
