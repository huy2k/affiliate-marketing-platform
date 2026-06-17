from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.publisher_campaign_mapping import PublisherCampaignMapping


class MappingRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, mapping_id: UUID) -> PublisherCampaignMapping | None:
        return await self.session.get(PublisherCampaignMapping, mapping_id)

    async def get_by_publisher_and_campaign(
        self, publisher_id: UUID, campaign_id: UUID
    ) -> PublisherCampaignMapping | None:
        stmt = select(PublisherCampaignMapping).where(
            PublisherCampaignMapping.publisher_id == publisher_id,
            PublisherCampaignMapping.campaign_id == campaign_id,
        )
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def list_by_publisher(
        self, publisher_id: UUID, limit: int = 100, offset: int = 0
    ) -> list[PublisherCampaignMapping]:
        stmt = (
            select(PublisherCampaignMapping)
            .where(PublisherCampaignMapping.publisher_id == publisher_id)
            .order_by(PublisherCampaignMapping.applied_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def list_by_campaign(
        self, campaign_id: UUID, limit: int = 100, offset: int = 0
    ) -> list[PublisherCampaignMapping]:
        stmt = (
            select(PublisherCampaignMapping)
            .where(PublisherCampaignMapping.campaign_id == campaign_id)
            .order_by(PublisherCampaignMapping.applied_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def list_pending(self, limit: int = 100, offset: int = 0) -> list[PublisherCampaignMapping]:
        stmt = (
            select(PublisherCampaignMapping)
            .where(PublisherCampaignMapping.status == "pending")
            .order_by(PublisherCampaignMapping.applied_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def create(self, **kwargs) -> PublisherCampaignMapping:
        mapping = PublisherCampaignMapping(**kwargs)
        self.session.add(mapping)
        await self.session.flush()
        return mapping

    async def update(self, mapping: PublisherCampaignMapping, **kwargs) -> PublisherCampaignMapping:
        for key, value in kwargs.items():
            if hasattr(mapping, key):
                setattr(mapping, key, value)
        await self.session.flush()
        return mapping
