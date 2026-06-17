from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, DateTime, Enum, Numeric, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Campaign(Base):
    __tablename__ = "campaigns"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # advertiser_id references auth-service user — stored as plain UUID, no FK across services
    advertiser_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)

    status: Mapped[str] = mapped_column(
        Enum("draft", "active", "paused", "ended", name="campaign_status"),
        nullable=False,
        default="draft",
        index=True,
    )
    visibility: Mapped[str] = mapped_column(
        Enum("public", "private", name="campaign_visibility"),
        nullable=False,
        default="public",
    )

    # payout
    payout_type: Mapped[str] = mapped_column(
        Enum("cpa", "cpl", "cpc", "revshare", name="payout_type"),
        nullable=False,
        default="cpa",
    )
    payout_value: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False, default=Decimal("0"))
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="USD")

    # traffic policy: JSON stored as text for simplicity; can migrate to JSONB later
    allowed_traffic_types: Mapped[str | None] = mapped_column(Text, nullable=True)  # comma-separated
    geo_whitelist: Mapped[str | None] = mapped_column(Text, nullable=True)

    destination_url: Mapped[str] = mapped_column(String(2048), nullable=False)

    daily_cap: Mapped[int | None] = mapped_column(nullable=True)
    total_cap: Mapped[int | None] = mapped_column(nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    starts_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )
