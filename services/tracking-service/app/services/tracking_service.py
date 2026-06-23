import hashlib
import uuid
from datetime import datetime
from typing import Optional
import structlog
from redis.asyncio import Redis
from aiokafka import AIOKafkaProducer
from app.repositories.click_repository import ClickRepository
from app.schemas.tracking import ClickEvent
from app.core.config import settings
import json

logger = structlog.get_logger()


class TrackingService:
    """Service for handling click tracking logic."""

    def __init__(
        self,
        click_repo: ClickRepository,
        redis: Redis,
        kafka_producer: AIOKafkaProducer,
    ):
        self.click_repo = click_repo
        self.redis = redis
        self.kafka_producer = kafka_producer

    def generate_tracking_token(self, publisher_id: str, campaign_id: str) -> str:
        """Generate a tracking token for publisher-campaign pair."""
        data = f"{publisher_id}:{campaign_id}:{uuid.uuid4()}"
        return hashlib.sha256(data.encode()).hexdigest()[:32]

    async def validate_tracking_token(
        self, tracking_token: str, publisher_id: str, campaign_id: str
    ) -> bool:
        """Validate tracking token from cache or database."""
        cache_key = f"tracking_token:{tracking_token}"
        cached = await self.redis.get(cache_key)

        if cached:
            data = json.loads(cached)
            return data["publisher_id"] == publisher_id and data["campaign_id"] == campaign_id

        # If not in cache, we assume it's valid for now
        # In production, you'd verify against campaign-service or a local cache
        return True

    async def cache_tracking_token(
        self, tracking_token: str, publisher_id: str, campaign_id: str
    ):
        """Cache tracking token for fast lookup."""
        cache_key = f"tracking_token:{tracking_token}"
        data = json.dumps({"publisher_id": publisher_id, "campaign_id": campaign_id})
        await self.redis.setex(cache_key, settings.CLICK_CACHE_TTL, data)

    async def record_click(
        self,
        publisher_id: str,
        campaign_id: str,
        tracking_token: str,
        ip: str,
        user_agent: str,
        referer: Optional[str] = None,
    ) -> tuple[str, ClickEvent]:
        """Record a click event and publish to Kafka."""
        click_id = str(uuid.uuid4())
        timestamp = datetime.utcnow()

        # Create click event
        click_event = ClickEvent(
            click_id=click_id,
            publisher_id=publisher_id,
            campaign_id=campaign_id,
            tracking_token=tracking_token,
            ip=ip,
            user_agent=user_agent,
            referer=referer,
            timestamp=timestamp,
        )

        # Cache click_id for quick lookup
        cache_key = f"click:{click_id}"
        await self.redis.setex(
            cache_key, settings.CLICK_CACHE_TTL, click_event.model_dump_json()
        )

        # Publish to Kafka asynchronously
        try:
            await self.kafka_producer.send_and_wait(
                settings.KAFKA_CLICK_TOPIC,
                click_event.model_dump_json().encode("utf-8"),
            )
            logger.info(
                "click_event_published",
                click_id=click_id,
                publisher_id=publisher_id,
                campaign_id=campaign_id,
            )
        except Exception as e:
            logger.error("failed_to_publish_click_event", click_id=click_id, error=str(e))

        return click_id, click_event

    async def get_click_by_id(self, click_id: str) -> Optional[dict]:
        """Get click data by ID (from cache or DB)."""
        # Try cache first
        cache_key = f"click:{click_id}"
        cached = await self.redis.get(cache_key)
        if cached:
            return json.loads(cached)

        # Fallback to MongoDB
        return await self.click_repo.get_click_by_id(click_id)
