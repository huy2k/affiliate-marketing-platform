from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class PostbackRequest(BaseModel):
    """Postback request from advertiser."""

    click_id: str = Field(..., description="Click ID from affiliate link")
    order_id: str = Field(..., description="Advertiser's order ID")
    amount: float = Field(..., gt=0, description="Order amount")
    currency: str = Field(default="USD", description="Currency code")
    status: str = Field(default="success", description="Conversion status")
    idempotency_key: Optional[str] = Field(None, description="Idempotency key to prevent duplicates")


class ConversionResponse(BaseModel):
    """Response for conversion creation."""

    id: int
    click_id: str
    order_id: str
    publisher_id: str
    campaign_id: str
    status: str
    amount: float
    currency: str
    payout: Optional[float]
    created_at: datetime


class ConversionStatsResponse(BaseModel):
    """Conversion statistics response."""

    total_conversions: int
    total_amount: float
    total_payout: float
    approved_conversions: int
    pending_conversions: int
    rejected_conversions: int
