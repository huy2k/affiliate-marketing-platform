from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, HttpUrl


class ClickEvent(BaseModel):
    """Click event data."""

    click_id: str
    publisher_id: str
    campaign_id: str
    tracking_token: str
    ip: str
    user_agent: str
    referer: Optional[str] = None
    timestamp: datetime
    country: Optional[str] = None
    device_type: Optional[str] = None


class TrackingLinkRequest(BaseModel):
    """Request to generate tracking link."""

    campaign_id: str
    publisher_id: str
    custom_params: Optional[dict] = Field(default_factory=dict)


class TrackingLinkResponse(BaseModel):
    """Generated tracking link response."""

    tracking_url: str
    tracking_token: str
    campaign_id: str
    publisher_id: str
    created_at: datetime


class ClickRedirectResponse(BaseModel):
    """Response for click redirect (used for testing)."""

    click_id: str
    redirect_url: str


class ClickStatsResponse(BaseModel):
    """Click statistics response."""

    total_clicks: int
    unique_clicks: int
    clicks_by_date: dict[str, int]
