import uuid
from datetime import datetime
from typing import Optional
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from app.models.click import ClickDocument
from app.core.config import settings
import structlog

logger = structlog.get_logger()


class ClickRepository:
    """Repository for click data in MongoDB."""

    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.collection = db[ClickDocument.collection_name()]

    async def create_indexes(self):
        """Create MongoDB indexes."""
        try:
            indexes = ClickDocument.create_indexes()
            for index_keys, index_options in indexes:
                await self.collection.create_index(index_keys, **index_options)
            logger.info("mongodb_indexes_created", collection=ClickDocument.collection_name())
        except Exception as e:
            logger.error("failed_to_create_indexes", error=str(e))

    async def insert_click(
        self,
        click_id: str,
        publisher_id: int,
        campaign_id: int,
        tracking_token: str,
        ip: str,
        user_agent: str,
        referer: Optional[str] = None,
        country: Optional[str] = None,
        device_type: Optional[str] = None,
    ) -> dict:
        """Insert a new click record."""
        doc = ClickDocument.create_document(
            click_id=click_id,
            publisher_id=publisher_id,
            campaign_id=campaign_id,
            tracking_token=tracking_token,
            ip=ip,
            user_agent=user_agent,
            referer=referer,
            country=country,
            device_type=device_type,
        )
        await self.collection.insert_one(doc)
        return doc

    async def get_click_by_id(self, click_id: str) -> Optional[dict]:
        """Get click by click_id."""
        return await self.collection.find_one({"click_id": click_id})

    async def count_clicks_by_publisher_campaign(
        self, publisher_id: int, campaign_id: int, start_date: Optional[datetime] = None
    ) -> int:
        """Count clicks for a publisher/campaign combination."""
        query = {"publisher_id": publisher_id, "campaign_id": campaign_id}
        if start_date:
            query["timestamp"] = {"$gte": start_date}
        return await self.collection.count_documents(query)

    async def get_clicks_by_campaign(
        self, campaign_id: int, limit: int = 100, skip: int = 0
    ) -> list[dict]:
        """Get clicks for a campaign."""
        cursor = (
            self.collection.find({"campaign_id": campaign_id})
            .sort("timestamp", -1)
            .skip(skip)
            .limit(limit)
        )
        return await cursor.to_list(length=limit)
