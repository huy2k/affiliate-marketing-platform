from typing import Annotated
from fastapi import APIRouter, Depends, Request, Response, HTTPException, Query
from fastapi.responses import RedirectResponse
import httpx
import structlog
from app.core.config import settings
from app.core.deps import get_current_user
from app.services.tracking_service import TrackingService
from app.schemas.tracking import (
    TrackingLinkRequest,
    TrackingLinkResponse,
    ClickStatsResponse,
)
from datetime import datetime

logger = structlog.get_logger()
router = APIRouter()


@router.get("/click")
async def handle_click(
    request: Request,
    pub_id: Annotated[int, Query(description="Publisher ID")],
    camp_id: Annotated[int, Query(description="Campaign ID")],
    tid: Annotated[str, Query(description="Tracking token")],
    tracking_service: Annotated[TrackingService, Depends()],
):
    """
    Handle click redirect.

    This is the main tracking endpoint that:
    1. Validates the tracking parameters
    2. Records the click event
    3. Redirects user to advertiser landing page
    """
    # Extract request metadata
    ip = request.client.host if request.client else "unknown"
    user_agent = request.headers.get("user-agent", "unknown")
    referer = request.headers.get("referer")

    # Validate tracking token
    is_valid = await tracking_service.validate_tracking_token(tid, pub_id, camp_id)
    if not is_valid:
        logger.warning(
            "invalid_tracking_token",
            publisher_id=pub_id,
            campaign_id=camp_id,
            tracking_token=tid,
        )
        raise HTTPException(status_code=400, detail="Invalid tracking token")

    # Record click (async via Kafka)
    try:
        click_id, click_event = await tracking_service.record_click(
            publisher_id=pub_id,
            campaign_id=camp_id,
            tracking_token=tid,
            ip=ip,
            user_agent=user_agent,
            referer=referer,
        )
        logger.info(
            "click_recorded",
            click_id=click_id,
            publisher_id=pub_id,
            campaign_id=camp_id,
        )
    except Exception as e:
        logger.error("failed_to_record_click", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to record click")

    # Fetch campaign landing page URL from campaign-service
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{settings.CAMPAIGN_SERVICE_URL}/api/v1/campaigns/{camp_id}",
                timeout=2.0,
            )
            response.raise_for_status()
            campaign_data = response.json()
            landing_url = campaign_data.get("landing_url", "https://example.com")
    except Exception as e:
        logger.error("failed_to_fetch_campaign", campaign_id=camp_id, error=str(e))
        landing_url = "https://example.com"

    # Append click_id to landing URL
    separator = "&" if "?" in landing_url else "?"
    redirect_url = f"{landing_url}{separator}aff_sub={click_id}"

    # Redirect with 302 (temporary redirect)
    return RedirectResponse(url=redirect_url, status_code=302)


@router.post("/api/v1/tracking-links", response_model=TrackingLinkResponse)
async def generate_tracking_link(
    request: TrackingLinkRequest,
    tracking_service: Annotated[TrackingService, Depends()],
    current_user: Annotated[dict, Depends(get_current_user)],
):
    """
    Generate a tracking link for a publisher-campaign pair.

    Protected endpoint - requires authentication.
    """
    # Generate tracking token
    tracking_token = tracking_service.generate_tracking_token(
        request.publisher_id, request.campaign_id
    )

    # Cache the token
    await tracking_service.cache_tracking_token(
        tracking_token, request.publisher_id, request.campaign_id
    )

    # Build tracking URL
    base_url = f"http://{settings.HOST}:{settings.PORT}"
    tracking_url = (
        f"{base_url}/click?pub_id={request.publisher_id}"
        f"&camp_id={request.campaign_id}&tid={tracking_token}"
    )

    logger.info(
        "tracking_link_generated",
        publisher_id=request.publisher_id,
        campaign_id=request.campaign_id,
        tracking_token=tracking_token,
    )

    return TrackingLinkResponse(
        tracking_url=tracking_url,
        tracking_token=tracking_token,
        campaign_id=request.campaign_id,
        publisher_id=request.publisher_id,
        created_at=datetime.utcnow(),
    )


@router.get("/api/v1/clicks/{click_id}")
async def get_click(
    click_id: str,
    tracking_service: Annotated[TrackingService, Depends()],
    current_user: Annotated[dict, Depends(get_current_user)],
):
    """Get click data by click_id."""
    click_data = await tracking_service.get_click_by_id(click_id)
    if not click_data:
        raise HTTPException(status_code=404, detail="Click not found")
    return click_data


@router.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy", "service": "tracking-service"}
