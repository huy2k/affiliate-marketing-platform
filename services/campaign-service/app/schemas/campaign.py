from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


class CampaignCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    advertiser_id: UUID
    visibility: Literal["public", "private"] = "public"
    payout_type: Literal["cpa", "cpl", "cpc", "revshare"] = "cpa"
    payout_value: Decimal = Field(ge=0)
    currency: str = Field(min_length=3, max_length=3, default="USD")
    allowed_traffic_types: str | None = None
    geo_whitelist: str | None = None
    destination_url: str = Field(min_length=1, max_length=2048)
    daily_cap: int | None = None
    total_cap: int | None = None
    starts_at: datetime | None = None
    ends_at: datetime | None = None


class CampaignUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    status: Literal["draft", "active", "paused", "ended"] | None = None
    visibility: Literal["public", "private"] | None = None
    payout_type: Literal["cpa", "cpl", "cpc", "revshare"] | None = None
    payout_value: Decimal | None = Field(None, ge=0)
    currency: str | None = Field(None, min_length=3, max_length=3)
    allowed_traffic_types: str | None = None
    geo_whitelist: str | None = None
    destination_url: str | None = None
    daily_cap: int | None = None
    total_cap: int | None = None
    is_active: bool | None = None
    starts_at: datetime | None = None
    ends_at: datetime | None = None


class CampaignPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    description: str | None
    advertiser_id: UUID
    status: str
    visibility: str
    payout_type: str
    payout_value: Decimal
    currency: str
    allowed_traffic_types: str | None
    geo_whitelist: str | None
    destination_url: str
    daily_cap: int | None
    total_cap: int | None
    is_active: bool
    starts_at: datetime | None
    ends_at: datetime | None
    created_at: datetime
    updated_at: datetime
