from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


class ApplicationCreate(BaseModel):
    publisher_id: UUID
    campaign_id: UUID
    note: str | None = None
    website_url: str | None = Field(None, max_length=2048)


class ApplicationUpdate(BaseModel):
    status: Literal["approved", "rejected"] | None = None
    note: str | None = None


class ApplicationPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    publisher_id: UUID
    campaign_id: UUID
    status: str
    note: str | None
    website_url: str | None
    tracking_token: str | None
    applied_at: datetime
    reviewed_at: datetime | None
    created_at: datetime
    updated_at: datetime
