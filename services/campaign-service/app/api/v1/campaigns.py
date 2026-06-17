from __future__ import annotations

from uuid import UUID

from affiliate_shared.errors import ForbiddenError
from affiliate_shared.schemas import ApiResponse, ok
from fastapi import APIRouter, Query, status

from app.core.deps import CurrentUser, DbSession, SettingsDep
from app.schemas.campaign import CampaignCreate, CampaignPublic, CampaignUpdate
from app.services.campaign_service import CampaignService

router = APIRouter(prefix="/api/v1/campaigns", tags=["campaigns"])


@router.post(
    "",
    response_model=ApiResponse[CampaignPublic],
    status_code=status.HTTP_201_CREATED,
)
async def create_campaign(
    payload: CampaignCreate,
    current: CurrentUser,
    session: DbSession,
    settings: SettingsDep,
) -> ApiResponse[CampaignPublic]:
    if current.role not in ("advertiser", "admin"):
        raise ForbiddenError("advertiser_role_required")

    svc = CampaignService(session, settings)
    campaign = await svc.create_campaign(
        advertiser_id=payload.advertiser_id,
        name=payload.name,
        description=payload.description,
        visibility=payload.visibility,
        payout_type=payload.payout_type,
        payout_value=payload.payout_value,
        currency=payload.currency,
        allowed_traffic_types=payload.allowed_traffic_types,
        geo_whitelist=payload.geo_whitelist,
        destination_url=payload.destination_url,
        daily_cap=payload.daily_cap,
        total_cap=payload.total_cap,
        starts_at=payload.starts_at,
        ends_at=payload.ends_at,
    )
    return ok(CampaignPublic.model_validate(campaign))


@router.get("", response_model=ApiResponse[list[CampaignPublic]])
async def list_campaigns(
    session: DbSession,
    settings: SettingsDep,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
) -> ApiResponse[list[CampaignPublic]]:
    svc = CampaignService(session, settings)
    campaigns = await svc.list_active_campaigns(limit=limit, offset=offset)
    return ok([CampaignPublic.model_validate(c) for c in campaigns])


@router.get("/{campaign_id}", response_model=ApiResponse[CampaignPublic])
async def get_campaign(
    campaign_id: UUID,
    session: DbSession,
    settings: SettingsDep,
) -> ApiResponse[CampaignPublic]:
    svc = CampaignService(session, settings)
    campaign = await svc.get_campaign(campaign_id)
    return ok(CampaignPublic.model_validate(campaign))


@router.patch("/{campaign_id}", response_model=ApiResponse[CampaignPublic])
async def update_campaign(
    campaign_id: UUID,
    payload: CampaignUpdate,
    current: CurrentUser,
    session: DbSession,
    settings: SettingsDep,
) -> ApiResponse[CampaignPublic]:
    if current.role not in ("advertiser", "admin"):
        raise ForbiddenError("advertiser_role_required")

    svc = CampaignService(session, settings)

    # Build update dict excluding None values
    update_data = payload.model_dump(exclude_none=True)

    campaign = await svc.update_campaign(
        campaign_id=campaign_id,
        advertiser_id=UUID(current.sub),
        **update_data,
    )
    return ok(CampaignPublic.model_validate(campaign))


@router.get("/advertiser/{advertiser_id}", response_model=ApiResponse[list[CampaignPublic]])
async def list_advertiser_campaigns(
    advertiser_id: UUID,
    current: CurrentUser,
    session: DbSession,
    settings: SettingsDep,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
) -> ApiResponse[list[CampaignPublic]]:
    if current.role not in ("advertiser", "admin") and str(advertiser_id) != current.sub:
        raise ForbiddenError("unauthorized_access")

    svc = CampaignService(session, settings)
    campaigns = await svc.list_campaigns_by_advertiser(
        advertiser_id=advertiser_id, limit=limit, offset=offset
    )
    return ok([CampaignPublic.model_validate(c) for c in campaigns])
