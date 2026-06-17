from __future__ import annotations

from uuid import UUID

from affiliate_shared.errors import NotFoundError
from affiliate_shared.schemas import ApiResponse, ok
from fastapi import APIRouter, status

from app.core.deps import CurrentUser, DbSession, SettingsDep
from app.repositories.user_repo import UserRepository
from app.schemas.auth import (
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenPair,
    UserPublic,
)
from app.services.auth_service import AuthService

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=ApiResponse[UserPublic],
    status_code=status.HTTP_201_CREATED,
)
async def register(
    payload: RegisterRequest, session: DbSession, settings: SettingsDep
) -> ApiResponse[UserPublic]:
    svc = AuthService(session, settings)
    user = await svc.register(
        email=payload.email, password=payload.password, role=payload.role
    )
    return ok(
        UserPublic(id=user.id, email=user.email, role=user.role, is_active=user.is_active)
    )


@router.post("/login", response_model=ApiResponse[TokenPair])
async def login(
    payload: LoginRequest, session: DbSession, settings: SettingsDep
) -> ApiResponse[TokenPair]:
    svc = AuthService(session, settings)
    _, pair = await svc.login(email=payload.email, password=payload.password)
    return ok(pair)


@router.post("/refresh", response_model=ApiResponse[TokenPair])
async def refresh(
    payload: RefreshRequest, session: DbSession, settings: SettingsDep
) -> ApiResponse[TokenPair]:
    svc = AuthService(session, settings)
    pair = await svc.refresh(payload.refresh_token)
    return ok(pair)


@router.post("/logout", response_model=ApiResponse[dict])
async def logout(
    payload: RefreshRequest, session: DbSession, settings: SettingsDep
) -> ApiResponse[dict]:
    svc = AuthService(session, settings)
    await svc.logout(payload.refresh_token)
    return ok({"logged_out": True})


@router.get("/me", response_model=ApiResponse[UserPublic])
async def me(current: CurrentUser, session: DbSession) -> ApiResponse[UserPublic]:
    repo = UserRepository(session)
    user = await repo.get_by_id(UUID(current.sub))
    if not user:
        raise NotFoundError("user_not_found")
    return ok(
        UserPublic(id=user.id, email=user.email, role=user.role, is_active=user.is_active)
    )
