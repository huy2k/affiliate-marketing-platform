from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends
from redis.asyncio import Redis
from aiokafka import AIOKafkaProducer
from sqlalchemy.ext.asyncio import AsyncSession
import structlog
from affiliate_shared.logging import setup_logging
from affiliate_shared.metrics import setup_metrics
from affiliate_shared.telemetry import setup_telemetry
from app.core.config import settings
from app.db import engine, get_db, Base
from app.api.postback import router as postback_router
from app.repositories.conversion_repository import ConversionRepository
from app.services.postback_service import PostbackService

logger = structlog.get_logger()

# Global dependencies
redis_client: Redis | None = None
kafka_producer: AIOKafkaProducer | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    global redis_client, kafka_producer

    # Setup observability
    setup_logging(service_name=settings.SERVICE_NAME)
    setup_metrics(app)
    if settings.ENABLE_TRACING:
        setup_telemetry(
            service_name=settings.SERVICE_NAME,
            otlp_endpoint=settings.OTEL_EXPORTER_OTLP_ENDPOINT,
        )

    # Create database tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("database_tables_created")

    # Connect to Redis
    redis_client = Redis.from_url(settings.REDIS_URL, decode_responses=True)
    await redis_client.ping()
    logger.info("redis_connected")

    # Initialize Kafka producer
    kafka_producer = AIOKafkaProducer(
        bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
        max_request_size=10485760,  # 10MB
    )
    await kafka_producer.start()
    logger.info("kafka_producer_started")

    logger.info("postback_service_started")

    yield

    # Cleanup
    if kafka_producer:
        await kafka_producer.stop()
    if redis_client:
        await redis_client.aclose()
    await engine.dispose()
    logger.info("postback_service_stopped")


from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="Postback Service",
    description="Conversion tracking and postback handling service for affiliate platform",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(postback_router)


# Dependency injection
def get_redis() -> Redis:
    if not redis_client:
        raise RuntimeError("Redis not initialized")
    return redis_client


def get_kafka_producer() -> AIOKafkaProducer:
    if not kafka_producer:
        raise RuntimeError("Kafka producer not initialized")
    return kafka_producer


def get_postback_service(
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
    producer: AIOKafkaProducer = Depends(get_kafka_producer),
) -> PostbackService:
    conversion_repo = ConversionRepository(db)
    return PostbackService(conversion_repo, redis, producer)
