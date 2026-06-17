from typing import Annotated
from fastapi import APIRouter, Depends, Request, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
import structlog
from app.db import get_db
from app.core.deps import get_current_user
from app.repositories.conversion_repository import ConversionRepository
from app.services.postback_service import PostbackService
from app.schemas.postback import (
    PostbackRequest,
    ConversionResponse,
    ConversionStatsResponse,
)

logger = structlog.get_logger()
router = APIRouter(prefix="/api/v1")


@router.post("/postback", response_model=ConversionResponse)
async def receive_postback(
    request: Request,
    postback: PostbackRequest,
    postback_service: Annotated[PostbackService, Depends()],
):
    """
    Receive postback from advertiser.

    This endpoint is called by advertisers to report conversions.
    It supports idempotency to prevent duplicate processing.
    """
    ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")

    try:
        conversion = await postback_service.process_postback(postback, ip, user_agent)
        logger.info(
            "postback_processed",
            conversion_id=conversion.id,
            click_id=postback.click_id,
            order_id=postback.order_id,
        )
        return conversion
    except Exception as e:
        logger.error("postback_processing_failed", error=str(e), click_id=postback.click_id)
        raise HTTPException(status_code=500, detail="Failed to process postback")


@router.get("/conversions/{conversion_id}", response_model=ConversionResponse)
async def get_conversion(
    conversion_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[dict, Depends(get_current_user)],
):
    """Get conversion by ID."""
    repo = ConversionRepository(db)
    conversion = await repo.get_by_id(conversion_id)
    if not conversion:
        raise HTTPException(status_code=404, detail="Conversion not found")

    # Check authorization
    user_role = current_user.get("role")
    if user_role == "publisher" and conversion.publisher_id != current_user.get("user_id"):
        raise HTTPException(status_code=403, detail="Not authorized to view this conversion")

    return PostbackService(repo, None, None)._to_response(conversion)


@router.get("/publishers/{publisher_id}/stats", response_model=ConversionStatsResponse)
async def get_publisher_stats(
    publisher_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[dict, Depends(get_current_user)],
):
    """Get conversion statistics for a publisher."""
    user_role = current_user.get("role")
    if user_role == "publisher" and publisher_id != current_user.get("user_id"):
        raise HTTPException(status_code=403, detail="Not authorized")

    repo = ConversionRepository(db)
    stats = await repo.get_stats_by_publisher(publisher_id)
    return ConversionStatsResponse(**stats)


@router.patch("/conversions/{conversion_id}/status")
async def update_conversion_status(
    conversion_id: int,
    status: str,
    payout: float | None = None,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[dict, Depends(get_current_user)],
):
    """Update conversion status (admin only)."""
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")

    if status not in ["pending", "approved", "rejected"]:
        raise HTTPException(status_code=400, detail="Invalid status")

    repo = ConversionRepository(db)
    conversion = await repo.update_status(conversion_id, status, payout)
    if not conversion:
        raise HTTPException(status_code=404, detail="Conversion not found")

    logger.info("conversion_status_updated", conversion_id=conversion_id, status=status)
    return {"message": "Status updated", "conversion_id": conversion_id, "status": status}


@router.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy", "service": "postback-service"}
