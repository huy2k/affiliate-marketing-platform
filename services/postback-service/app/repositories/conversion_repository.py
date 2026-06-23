from typing import Optional
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.conversion import Conversion
import structlog

logger = structlog.get_logger()


class ConversionRepository:
    """Repository for conversion data."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_conversion(
        self,
        click_id: str,
        order_id: str,
        publisher_id: int,
        campaign_id: int,
        tracking_token: str,
        amount: float,
        currency: str,
        status: str,
        payout: Optional[float] = None,
        ip: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> Conversion:
        """Create a new conversion record."""
        conversion = Conversion(
            click_id=click_id,
            order_id=order_id,
            publisher_id=publisher_id,
            campaign_id=campaign_id,
            tracking_token=tracking_token,
            amount=amount,
            currency=currency,
            status=status,
            payout=payout,
            ip=ip,
            user_agent=user_agent,
        )
        self.db.add(conversion)
        await self.db.commit()
        await self.db.refresh(conversion)
        return conversion

    async def get_by_click_id(self, click_id: str) -> Optional[Conversion]:
        """Get conversion by click_id."""
        result = await self.db.execute(select(Conversion).where(Conversion.click_id == click_id))
        return result.scalars().first()

    async def get_by_id(self, conversion_id: int) -> Optional[Conversion]:
        """Get conversion by ID."""
        result = await self.db.execute(select(Conversion).where(Conversion.id == conversion_id))
        return result.scalars().first()

    async def update_status(self, conversion_id: int, status: str, payout: Optional[float] = None):
        """Update conversion status."""
        conversion = await self.get_by_id(conversion_id)
        if conversion:
            conversion.status = status
            if payout is not None:
                conversion.payout = payout
            await self.db.commit()
            await self.db.refresh(conversion)
        return conversion

    async def get_stats_by_publisher(self, publisher_id: int) -> dict:
        """Get conversion statistics for a publisher."""
        return await self.get_dashboard_stats(publisher_id=publisher_id)

    async def get_all_conversions(
        self,
        publisher_id: Optional[int] = None,
        campaign_id: Optional[int] = None,
        status: Optional[str] = None,
        limit: int = 100,
    ) -> list[Conversion]:
        """Get conversions with optional filters."""
        stmt = select(Conversion)
        if publisher_id is not None:
            stmt = stmt.where(Conversion.publisher_id == publisher_id)
        if campaign_id is not None:
            stmt = stmt.where(Conversion.campaign_id == campaign_id)
        if status is not None:
            stmt = stmt.where(Conversion.status == status)
        stmt = stmt.order_by(Conversion.created_at.desc()).limit(limit)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_dashboard_stats(
        self,
        publisher_id: Optional[int] = None,
        campaign_id: Optional[int] = None,
    ) -> dict:
        """Get summary statistics for dashboard."""
        stmt = select(
            func.count(Conversion.id).label("total_conversions"),
            func.sum(Conversion.amount).label("total_amount"),
            func.sum(Conversion.payout).label("total_payout"),
            func.count(Conversion.id).filter(Conversion.status == "approved").label("approved"),
            func.count(Conversion.id).filter(Conversion.status == "pending").label("pending"),
            func.count(Conversion.id).filter(Conversion.status == "rejected").label("rejected"),
        )
        if publisher_id is not None:
            stmt = stmt.where(Conversion.publisher_id == publisher_id)
        if campaign_id is not None:
            stmt = stmt.where(Conversion.campaign_id == campaign_id)

        result = await self.db.execute(stmt)
        row = result.first()
        return {
            "total_conversions": row.total_conversions or 0,
            "total_amount": float(row.total_amount or 0) if row.total_amount else 0.0,
            "total_payout": float(row.total_payout or 0) if row.total_payout else 0.0,
            "approved_conversions": row.approved or 0,
            "pending_conversions": row.pending or 0,
            "rejected_conversions": row.rejected or 0,
        }
