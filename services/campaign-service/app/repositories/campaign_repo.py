from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.campaign import Campaign


class CampaignRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, campaign_id: UUID) -> Campaign | None:
        return await self.session.get(Campaign, campaign_id)

    async def list_active(self, limit: int = 100, offset: int = 0) -> list[Campaign]:
        stmt = (
            select(Campaign)
            .where(Campaign.status == "active", Campaign.is_active == True)
            .order_by(Campaign.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def list_by_advertiser(
        self, advertiser_id: UUID, limit: int = 100, offset: int = 0
    ) -> list[Campaign]:
        stmt = (
            select(Campaign)
            .where(Campaign.advertiser_id == advertiser_id)
            .order_by(Campaign.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def create(self, **kwargs) -> Campaign:
        campaign = Campaign(**kwargs)
        self.session.add(campaign)
        await self.session.flush()
        return campaign

    async def update(self, campaign: Campaign, **kwargs) -> Campaign:
        for key, value in kwargs.items():
            if hasattr(campaign, key):
                setattr(campaign, key, value)
        await self.session.flush()
        return campaign
