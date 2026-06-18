from __future__ import annotations

import secrets
from datetime import datetime, timezone
from uuid import UUID

from affiliate_shared.errors import ConflictError, ForbiddenError, NotFoundError
from affiliate_shared.events import ApplicationEvent
from affiliate_shared.kafka import KafkaProducer
from affiliate_shared.logging import get_correlation_id, get_logger
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.models.campaign import Campaign
from app.models.publisher_campaign_mapping import PublisherCampaignMapping
from app.repositories.campaign_repo import CampaignRepository
from app.repositories.mapping_repo import MappingRepository

logger = get_logger(__name__)


class CampaignService:
    def __init__(
        self, session: AsyncSession, settings: Settings, kafka_producer: KafkaProducer | None = None
    ) -> None:
        self.session = session
        self.settings = settings
        self.campaigns = CampaignRepository(session)
        self.mappings = MappingRepository(session)
        self.kafka = kafka_producer

    async def create_campaign(self, *, advertiser_id: UUID, **kwargs) -> Campaign:
        campaign = await self.campaigns.create(advertiser_id=advertiser_id, **kwargs)
        await self.session.commit()
        await self.session.refresh(campaign)
        logger.info("campaign.created", campaign_id=str(campaign.id))
        return campaign

    async def get_campaign(self, campaign_id: UUID) -> Campaign:
        campaign = await self.campaigns.get_by_id(campaign_id)
        if not campaign:
            raise NotFoundError("campaign_not_found")
        return campaign

    async def list_active_campaigns(self, limit: int = 100, offset: int = 0) -> list[Campaign]:
        return await self.campaigns.list_active(limit=limit, offset=offset)

    async def list_campaigns_by_advertiser(
        self, advertiser_id: UUID, limit: int = 100, offset: int = 0
    ) -> list[Campaign]:
        return await self.campaigns.list_by_advertiser(advertiser_id, limit=limit, offset=offset)

    async def update_campaign(
        self, campaign_id: UUID, advertiser_id: UUID, **kwargs
    ) -> Campaign:
        campaign = await self.get_campaign(campaign_id)
        if campaign.advertiser_id != advertiser_id:
            raise ForbiddenError("not_campaign_owner")
        updated = await self.campaigns.update(campaign, **kwargs)
        await self.session.commit()
        await self.session.refresh(updated)
        logger.info("campaign.updated", campaign_id=str(campaign_id))
        return updated

    async def apply_to_campaign(
        self, publisher_id: UUID, campaign_id: UUID, note: str | None, website_url: str | None
    ) -> PublisherCampaignMapping:
        campaign = await self.get_campaign(campaign_id)
        if not campaign.is_active or campaign.status != "active":
            raise ForbiddenError("campaign_not_active")

        # Check for existing application
        existing = await self.mappings.get_by_publisher_and_campaign(publisher_id, campaign_id)
        if existing:
            raise ConflictError("application_already_exists")

        # Auto-approve if public, else pending
        auto_status = "approved" if campaign.visibility == "public" else "pending"
        tracking_token = self._generate_token() if auto_status == "approved" else None

        mapping = await self.mappings.create(
            publisher_id=publisher_id,
            campaign_id=campaign_id,
            status=auto_status,
            note=note,
            website_url=website_url,
            tracking_token=tracking_token,
            reviewed_at=datetime.now(timezone.utc) if auto_status == "approved" else None,
        )
        await self.session.commit()
        await self.session.refresh(mapping)
        logger.info(
            "application.created",
            application_id=str(mapping.id),
            status=auto_status,
        )

        # Emit event if approved
        if auto_status == "approved" and self.kafka:
            await self._emit_application_event(mapping)

        return mapping

    async def review_application(
        self, application_id: UUID, advertiser_id: UUID, status: str
    ) -> PublisherCampaignMapping:
        mapping = await self.mappings.get_by_id(application_id)
        if not mapping:
            raise NotFoundError("application_not_found")

        campaign = await self.get_campaign(mapping.campaign_id)
        if campaign.advertiser_id != advertiser_id:
            raise ForbiddenError("not_campaign_owner")

        if mapping.status != "pending":
            raise ConflictError("application_already_reviewed")

        # Issue tracking token if approved
        tracking_token = self._generate_token() if status == "approved" else None
        updated = await self.mappings.update(
            mapping,
            status=status,
            tracking_token=tracking_token,
            reviewed_at=datetime.now(timezone.utc),
        )
        await self.session.commit()
        await self.session.refresh(updated)
        logger.info("application.reviewed", application_id=str(application_id), status=status)

        # Emit event if approved
        if status == "approved" and self.kafka:
            await self._emit_application_event(updated)

        return updated

    async def get_publisher_applications(
        self, publisher_id: UUID, limit: int = 100, offset: int = 0
    ) -> list[PublisherCampaignMapping]:
        return await self.mappings.list_by_publisher(publisher_id, limit=limit, offset=offset)

    async def get_campaign_applications(
        self, campaign_id: UUID, advertiser_id: UUID, limit: int = 100, offset: int = 0
    ) -> list[PublisherCampaignMapping]:
        campaign = await self.get_campaign(campaign_id)
        if campaign.advertiser_id != advertiser_id:
            raise ForbiddenError("not_campaign_owner")
        return await self.mappings.list_by_campaign(campaign_id, limit=limit, offset=offset)

    def _generate_token(self) -> str:
        return secrets.token_urlsafe(32)

    async def _emit_application_event(self, mapping: PublisherCampaignMapping) -> None:
        if not self.kafka:
            return
        event = ApplicationEvent(
            application_id=mapping.id,
            publisher_id=mapping.publisher_id,
            campaign_id=mapping.campaign_id,
            status=mapping.status,
            timestamp=datetime.now(timezone.utc),
            correlation_id=get_correlation_id(),
        )
        await self.kafka.send(
            self.settings.topic_applications,
            event.model_dump(mode="json"),
            key=str(mapping.id),
        )
        logger.info(
            "event.published",
            topic=self.settings.topic_applications,
            application_id=str(mapping.id),
        )
