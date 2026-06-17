"""Cross-service Kafka event schemas — single source of truth for payload contracts."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class ClickEvent(BaseModel):
    """Emitted by tracking-service to topic clicks.v1, consumed by event-worker."""

    click_id: UUID
    publisher_id: UUID
    campaign_id: UUID
    tracking_token: str
    ip: str
    user_agent: str
    referer: str | None = None
    timestamp: datetime
    correlation_id: str | None = None


class ConversionEvent(BaseModel):
    """Emitted by postback-service to topic conversions.v1, consumed by event-worker."""

    conversion_id: UUID
    click_id: UUID
    order_id: str
    amount: Decimal
    currency: str = Field(min_length=3, max_length=3)
    payout: Decimal | None = None  # may be computed by worker if absent
    status: Literal["approved", "pending", "rejected"] = "pending"
    timestamp: datetime
    idempotency_key: str
    correlation_id: str | None = None


class ApplicationEvent(BaseModel):
    """Emitted by campaign-service when a publisher applies to a campaign."""

    application_id: UUID
    publisher_id: UUID
    campaign_id: UUID
    status: Literal["approved", "pending", "rejected"]
    timestamp: datetime
    correlation_id: str | None = None
