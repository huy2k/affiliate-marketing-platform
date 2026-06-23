from __future__ import annotations

from uuid import UUID

from affiliate_shared.errors import NotFoundError, ForbiddenError, ConflictError, UnauthorizedError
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
    ApiKeyResponse,
    UserCreateRequest,
    UserStatusUpdateRequest,
    UserAdminResponse,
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


# API Key Management (advertiser only)
@router.get("/api-key", response_model=ApiResponse[ApiKeyResponse])
async def get_api_key(current: CurrentUser, session: DbSession) -> ApiResponse[ApiKeyResponse]:
    if current.role != "advertiser" and current.role != "admin":
        raise ForbiddenError("advertiser_role_required")
    repo = UserRepository(session)
    user = await repo.get_by_id(UUID(current.sub))
    if not user:
        raise NotFoundError("user_not_found")
    return ok(ApiKeyResponse(api_key=user.api_key))


@router.post("/api-key", response_model=ApiResponse[ApiKeyResponse])
async def generate_api_key(current: CurrentUser, session: DbSession) -> ApiResponse[ApiKeyResponse]:
    if current.role != "advertiser" and current.role != "admin":
        raise ForbiddenError("advertiser_role_required")
    repo = UserRepository(session)
    import secrets
    new_key = f"api_adv_{secrets.token_hex(24)}"
    user = await repo.update_api_key(UUID(current.sub), new_key)
    if not user:
        raise NotFoundError("user_not_found")
    await session.commit()
    return ok(ApiKeyResponse(api_key=user.api_key))


# API Key Validation (public or internal)
@router.get("/validate-api-key", response_model=ApiResponse[UserPublic])
async def validate_api_key(api_key: str, session: DbSession) -> ApiResponse[UserPublic]:
    repo = UserRepository(session)
    user = await repo.get_by_api_key(api_key)
    if not user or not user.is_active:
        raise UnauthorizedError("invalid_api_key")
    return ok(UserPublic(id=user.id, email=user.email, role=user.role, is_active=user.is_active))


# User Management (admin only)
@router.get("/users", response_model=ApiResponse[list[UserAdminResponse]])
async def list_users(current: CurrentUser, session: DbSession) -> ApiResponse[list[UserAdminResponse]]:
    if current.role != "admin":
        raise ForbiddenError("admin_access_required")
    repo = UserRepository(session)
    users = await repo.get_all()
    return ok([
        UserAdminResponse(id=u.id, email=u.email, role=u.role, is_active=u.is_active, api_key=u.api_key)
        for u in users
    ])


@router.post("/users", response_model=ApiResponse[UserAdminResponse])
async def admin_create_user(
    payload: UserCreateRequest, current: CurrentUser, session: DbSession
) -> ApiResponse[UserAdminResponse]:
    if current.role != "admin":
        raise ForbiddenError("admin_access_required")
    repo = UserRepository(session)
    if await repo.get_by_email(payload.email):
        raise ConflictError("email_already_registered")
    from app.core.security import hash_password
    user = await repo.create(
        email=payload.email,
        password_hash=hash_password(payload.password),
        role=payload.role,
        is_active=payload.is_active
    )
    await session.commit()
    return ok(UserAdminResponse(id=user.id, email=user.email, role=user.role, is_active=user.is_active, api_key=user.api_key))


@router.patch("/users/{user_id}/status", response_model=ApiResponse[UserAdminResponse])
async def update_user_status(
    user_id: UUID, payload: UserStatusUpdateRequest, current: CurrentUser, session: DbSession
) -> ApiResponse[UserAdminResponse]:
    if current.role != "admin":
        raise ForbiddenError("admin_access_required")
    repo = UserRepository(session)
    user = await repo.update_status(user_id, payload.is_active)
    if not user:
        raise NotFoundError("user_not_found")
    await session.commit()
    return ok(UserAdminResponse(id=user.id, email=user.email, role=user.role, is_active=user.is_active, api_key=user.api_key))


@router.delete("/users/{user_id}", response_model=ApiResponse[dict])
async def delete_user(user_id: UUID, current: CurrentUser, session: DbSession) -> ApiResponse[dict]:
    if current.role != "admin":
        raise ForbiddenError("admin_access_required")
    repo = UserRepository(session)
    success = await repo.delete(user_id)
    if not success:
        raise NotFoundError("user_not_found")
    await session.commit()
    return ok({"deleted": True})
