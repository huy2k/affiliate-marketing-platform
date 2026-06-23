from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends
from motor.motor_asyncio import AsyncIOMotorClient
from redis.asyncio import Redis
from aiokafka import AIOKafkaProducer
import structlog
from affiliate_shared.logging import setup_logging
from affiliate_shared.metrics import setup_metrics
from affiliate_shared.telemetry import setup_telemetry
from app.core.config import settings
from app.api.tracking import router as tracking_router
from app.repositories.click_repository import ClickRepository
from app.services.tracking_service import TrackingService

logger = structlog.get_logger()

# Global dependencies
mongo_client: AsyncIOMotorClient | None = None
redis_client: Redis | None = None
kafka_producer: AIOKafkaProducer | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    global mongo_client, redis_client, kafka_producer

    # Setup observability
    setup_logging(service_name=settings.SERVICE_NAME)
    setup_metrics(app)
    if settings.ENABLE_TRACING:
        setup_telemetry(
            service_name=settings.SERVICE_NAME,
            otlp_endpoint=settings.OTEL_EXPORTER_OTLP_ENDPOINT,
        )

    # Connect to MongoDB
    mongo_client = AsyncIOMotorClient(settings.MONGODB_URL)
    db = mongo_client[settings.MONGODB_DB]
    click_repo = ClickRepository(db)
    await click_repo.create_indexes()
    logger.info("mongodb_connected", database=settings.MONGODB_DB)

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

    logger.info("tracking_service_started")

    yield

    # Cleanup
    if kafka_producer:
        await kafka_producer.stop()
    if redis_client:
        await redis_client.aclose()
    if mongo_client:
        mongo_client.close()
    logger.info("tracking_service_stopped")


from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="Tracking Service",
    description="Click tracking and redirect service for affiliate platform",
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

app.include_router(tracking_router)


# Dependency injection
def get_mongo_db():
    if not mongo_client:
        raise RuntimeError("MongoDB not initialized")
    return mongo_client[settings.MONGODB_DB]


def get_click_repository(db=Depends(get_mongo_db)) -> ClickRepository:
    return ClickRepository(db)


def get_redis() -> Redis:
    if not redis_client:
        raise RuntimeError("Redis not initialized")
    return redis_client


def get_kafka_producer() -> AIOKafkaProducer:
    if not kafka_producer:
        raise RuntimeError("Kafka producer not initialized")
    return kafka_producer


def get_tracking_service(
    click_repo: ClickRepository = Depends(get_click_repository),
    redis: Redis = Depends(get_redis),
    producer: AIOKafkaProducer = Depends(get_kafka_producer),
) -> TrackingService:
    return TrackingService(click_repo, redis, producer)
