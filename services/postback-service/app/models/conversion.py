from datetime import datetime
from typing import Optional
from sqlalchemy import String, Integer, Numeric, DateTime, Index
from sqlalchemy.orm import Mapped, mapped_column
from app.db import Base


class Conversion(Base):
    """Conversion model for tracking conversions."""

    __tablename__ = "conversions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    click_id: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    order_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    publisher_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    campaign_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    tracking_token: Mapped[str] = mapped_column(String(255), nullable=False)

    status: Mapped[str] = mapped_column(
        String(50), nullable=False, default="pending"
    )  # pending, approved, rejected
    amount: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(10), default="USD")
    payout: Mapped[float] = mapped_column(Numeric(10, 2), nullable=True)

    ip: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    user_agent: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    __table_args__ = (
        Index("ix_conversions_publisher_campaign", "publisher_id", "campaign_id"),
        Index("ix_conversions_status_created", "status", "created_at"),
    )
