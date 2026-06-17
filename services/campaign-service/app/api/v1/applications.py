from __future__ import annotations

from uuid import UUID

from affiliate_shared.errors import ForbiddenError
from affiliate_shared.schemas import ApiResponse, ok
from fastapi import APIRouter, Query, status

from app.core.deps import CurrentUser, DbSession, SettingsDep
from app.schemas.application import ApplicationCreate, ApplicationPublic, ApplicationUpdate
from app.services.campaign_service import CampaignService

router = APIRouter(prefix="/api/v1/applications", tags=["applications"])


@router.post(
    "",
    response_model=ApiResponse[ApplicationPublic],
    status_code=status.HTTP_201_CREATED,
)
async def apply_to_campaign(
    payload: ApplicationCreate,
    current: CurrentUser,
    session: DbSession,
    settings: SettingsDep,
) -> ApiResponse[ApplicationPublic]:
    if current.role != "publisher" and current.role != "admin":
        raise ForbiddenError("publisher_role_required")

    # Publisher can only apply for themselves
    if str(payload.publisher_id) != current.sub and current.role != "admin":
        raise ForbiddenError("can_only_apply_for_self")

    svc = CampaignService(session, settings)
    mapping = await svc.apply_to_campaign(
        publisher_id=payload.publisher_id,
        campaign_id=payload.campaign_id,
        note=payload.note,
        website_url=payload.website_url,
    )
    return ok(ApplicationPublic.model_validate(mapping))


@router.get("/publisher/{publisher_id}", response_model=ApiResponse[list[ApplicationPublic]])
async def list_publisher_applications(
    publisher_id: UUID,
    current: CurrentUser,
    session: DbSession,
    settings: SettingsDep,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
) -> ApiResponse[list[ApplicationPublic]]:
    if str(publisher_id) != current.sub and current.role != "admin":
        raise ForbiddenError("unauthorized_access")

    svc = CampaignService(session, settings)
    applications = await svc.get_publisher_applications(
        publisher_id=publisher_id, limit=limit, offset=offset
    )
    return ok([ApplicationPublic.model_validate(a) for a in applications])


@router.get("/campaign/{campaign_id}", response_model=ApiResponse[list[ApplicationPublic]])
async def list_campaign_applications(
    campaign_id: UUID,
    current: CurrentUser,
    session: DbSession,
    settings: SettingsDep,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
) -> ApiResponse[list[ApplicationPublic]]:
    if current.role not in ("advertiser", "admin"):
        raise ForbiddenError("advertiser_role_required")

    svc = CampaignService(session, settings)
    applications = await svc.get_campaign_applications(
        campaign_id=campaign_id,
        advertiser_id=UUID(current.sub),
        limit=limit,
        offset=offset,
    )
    return ok([ApplicationPublic.model_validate(a) for a in applications])


@router.patch("/{application_id}", response_model=ApiResponse[ApplicationPublic])
async def review_application(
    application_id: UUID,
    payload: ApplicationUpdate,
    current: CurrentUser,
    session: DbSession,
    settings: SettingsDep,
) -> ApiResponse[ApplicationPublic]:
    if current.role not in ("advertiser", "admin"):
        raise ForbiddenError("advertiser_role_required")

    if not payload.status:
        raise ForbiddenError("status_required")

    svc = CampaignService(session, settings)
    mapping = await svc.review_application(
        application_id=application_id,
        advertiser_id=UUID(current.sub),
        status=payload.status,
    )
    return ok(ApplicationPublic.model_validate(mapping))
