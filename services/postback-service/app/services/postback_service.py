from typing import Optional
import json
import structlog
import httpx
from redis.asyncio import Redis
from aiokafka import AIOKafkaProducer
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.conversion_repository import ConversionRepository
from app.schemas.postback import PostbackRequest, ConversionResponse
from app.core.config import settings

logger = structlog.get_logger()


class PostbackService:
    """Service for handling postback/conversion logic."""

    def __init__(
        self,
        conversion_repo: ConversionRepository,
        redis: Redis,
        kafka_producer: AIOKafkaProducer,
    ):
        self.conversion_repo = conversion_repo
        self.redis = redis
        self.kafka_producer = kafka_producer

    async def check_idempotency(self, idempotency_key: str) -> bool:
        """Check if request with this idempotency key already exists."""
        cache_key = f"idempotency:{idempotency_key}"
        exists = await self.redis.exists(cache_key)
        return bool(exists)

    async def set_idempotency(self, idempotency_key: str, conversion_id: int):
        """Set idempotency key in cache."""
        cache_key = f"idempotency:{idempotency_key}"
        await self.redis.setex(cache_key, settings.IDEMPOTENCY_TTL, str(conversion_id))

    async def get_click_data(self, click_id: str) -> Optional[dict]:
        """Fetch click data from tracking service or cache."""
        # Try Redis first
        cache_key = f"click:{click_id}"
        cached = await self.redis.get(cache_key)
        if cached:
            return json.loads(cached)

        # Fallback: call tracking service API
        try:
            async with httpx.AsyncClient() as client:
                # This would be the tracking service URL in production
                # For now, return None if not in cache
                return None
        except Exception as e:
            logger.error("failed_to_fetch_click_data", click_id=click_id, error=str(e))
            return None

    def calculate_payout(self, amount: float, commission_rate: float = 0.1) -> float:
        """Calculate publisher payout based on commission rate."""
        return round(amount * commission_rate, 2)

    async def process_postback(
        self, request: PostbackRequest, ip: Optional[str] = None, user_agent: Optional[str] = None
    ) -> ConversionResponse:
        """Process postback request and create conversion."""
        # Check idempotency
        if request.idempotency_key:
            if await self.check_idempotency(request.idempotency_key):
                logger.info("duplicate_postback_ignored", idempotency_key=request.idempotency_key)
                # Return existing conversion
                existing = await self.conversion_repo.get_by_click_id(request.click_id)
                if existing:
                    return self._to_response(existing)

        # Check if conversion already exists for this click_id
        existing = await self.conversion_repo.get_by_click_id(request.click_id)
        if existing:
            logger.warning("conversion_already_exists", click_id=request.click_id)
            return self._to_response(existing)

        # Get click data to find publisher_id and campaign_id
        click_data = await self.get_click_data(request.click_id)
        if not click_data:
            logger.error("click_data_not_found", click_id=request.click_id)
            # For demo purposes, use placeholder values
            publisher_id = "1"
            campaign_id = "1"
            tracking_token = "unknown"
        else:
            publisher_id = click_data["publisher_id"]
            campaign_id = click_data["campaign_id"]
            tracking_token = click_data["tracking_token"]

        # Calculate payout
        payout = self.calculate_payout(request.amount)

        # Create conversion
        conversion = await self.conversion_repo.create_conversion(
            click_id=request.click_id,
            order_id=request.order_id,
            publisher_id=publisher_id,
            campaign_id=campaign_id,
            tracking_token=tracking_token,
            amount=request.amount,
            currency=request.currency,
            status="pending",
            payout=payout,
            ip=ip,
            user_agent=user_agent,
        )

        # Set idempotency key if provided
        if request.idempotency_key:
            await self.set_idempotency(request.idempotency_key, conversion.id)

        # Publish to Kafka
        try:
            event = {
                "event_type": "conversion_created",
                "conversion_id": conversion.id,
                "click_id": conversion.click_id,
                "publisher_id": conversion.publisher_id,
                "campaign_id": conversion.campaign_id,
                "amount": float(conversion.amount),
                "payout": float(conversion.payout) if conversion.payout else None,
                "status": conversion.status,
            }
            await self.kafka_producer.send_and_wait(
                settings.KAFKA_CONVERSION_TOPIC, json.dumps(event).encode("utf-8")
            )
            logger.info("conversion_event_published", conversion_id=conversion.id)
        except Exception as e:
            logger.error("failed_to_publish_conversion_event", conversion_id=conversion.id, error=str(e))

        return self._to_response(conversion)

    def _to_response(self, conversion) -> ConversionResponse:
        """Convert conversion model to response."""
        return ConversionResponse(
            id=conversion.id,
            click_id=conversion.click_id,
            order_id=conversion.order_id,
            publisher_id=conversion.publisher_id,
            campaign_id=conversion.campaign_id,
            status=conversion.status,
            amount=float(conversion.amount),
            currency=conversion.currency,
            payout=float(conversion.payout) if conversion.payout else None,
            created_at=conversion.created_at,
        )
