from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="allow")

    SERVICE_NAME: str = "tracking-service"
    HOST: str = "0.0.0.0"
    PORT: int = 8003

    # MongoDB
    MONGODB_URL: str = "mongodb://localhost:27017"
    MONGODB_DB: str = "affiliate_tracking"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    CLICK_CACHE_TTL: int = 3600  # 1 hour

    # Kafka
    KAFKA_BOOTSTRAP_SERVERS: str = "localhost:9092"
    KAFKA_CLICK_TOPIC: str = "clicks"
    KAFKA_PRODUCER_MAX_RETRIES: int = 3

    # Campaign Service (for validation)
    CAMPAIGN_SERVICE_URL: str = "http://localhost:8002"

    # JWT (for protected endpoints)
    JWT_SECRET_KEY: str = "dev-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"

    # Observability
    OTEL_EXPORTER_OTLP_ENDPOINT: str = "http://localhost:4317"
    ENABLE_TRACING: bool = True


settings = Settings()
