from __future__ import annotations

from datetime import datetime, timedelta, timezone

from affiliate_shared.auth import create_token, decode_token
from affiliate_shared.errors import ConflictError, UnauthorizedError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.security import (
    hash_password,
    hash_refresh_token,
    new_refresh_token,
    verify_password,
)
from app.models.user import User
from app.repositories.token_repo import RefreshTokenRepository
from app.repositories.user_repo import UserRepository
from app.schemas.auth import TokenPair


class AuthService:
    def __init__(self, session: AsyncSession, settings: Settings) -> None:
        self.session = session
        self.settings = settings
        self.users = UserRepository(session)
        self.tokens = RefreshTokenRepository(session)

    async def register(self, *, email: str, password: str, role: str) -> User:
        if await self.users.get_by_email(email):
            raise ConflictError("email_already_registered")
        user = await self.users.create(
            email=email, password_hash=hash_password(password), role=role
        )
        await self.session.commit()
        return user

    async def login(self, *, email: str, password: str) -> tuple[User, TokenPair]:
        user = await self.users.get_by_email(email)
        if not user or not verify_password(password, user.password_hash):
            raise UnauthorizedError("invalid_credentials")
        if not user.is_active:
            raise UnauthorizedError("inactive_user")
        pair = await self._issue_tokens(user)
        return user, pair

    async def refresh(self, refresh_token: str) -> TokenPair:
        digest = hash_refresh_token(refresh_token)
        record = await self.tokens.get_active(digest)
        if not record:
            raise UnauthorizedError("invalid_refresh_token")
        # rotate: revoke old, issue new
        await self.tokens.revoke(record.id)
        user = await self.users.get_by_id(record.user_id)
        if not user or not user.is_active:
            await self.session.commit()
            raise UnauthorizedError("invalid_user")
        pair = await self._issue_tokens(user)
        return pair

    async def logout(self, refresh_token: str) -> None:
        digest = hash_refresh_token(refresh_token)
        record = await self.tokens.get_active(digest)
        if record:
            await self.tokens.revoke(record.id)
            await self.session.commit()

    async def verify_access(self, access_token: str):
        return decode_token(access_token, self.settings.jwt_secret, self.settings.jwt_algorithm)

    async def _issue_tokens(self, user: User) -> TokenPair:
        access = create_token(
            subject=str(user.id),
            role=user.role,
            secret=self.settings.jwt_secret,
            algorithm=self.settings.jwt_algorithm,
            ttl_seconds=self.settings.jwt_access_ttl_seconds,
            token_type="access",
        )
        raw_refresh, digest = new_refresh_token()
        expires_at = datetime.now(timezone.utc) + timedelta(
            seconds=self.settings.jwt_refresh_ttl_seconds
        )
        await self.tokens.create(user_id=user.id, token_hash=digest, expires_at=expires_at)
        await self.session.commit()
        return TokenPair(
            access_token=access,
            refresh_token=raw_refresh,
            expires_in=self.settings.jwt_access_ttl_seconds,
        )
