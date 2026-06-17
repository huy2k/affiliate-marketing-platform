import pytest
import pytest_asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from redis.asyncio import Redis
from aiokafka import AIOKafkaProducer
from app.core.config import settings


@pytest_asyncio.fixture
async def mongo_client():
    """MongoDB test client."""
    client = AsyncIOMotorClient(settings.MONGODB_URL)
    yield client
    client.close()


@pytest_asyncio.fixture
async def redis_client():
    """Redis test client."""
    client = Redis.from_url(settings.REDIS_URL, decode_responses=True)
    yield client
    await client.aclose()


@pytest.fixture
def mock_kafka_producer():
    """Mock Kafka producer for testing."""

    class MockProducer:
        async def send_and_wait(self, topic: str, value: bytes):
            return None

    return MockProducer()
