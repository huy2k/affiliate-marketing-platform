from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_email(self, email: str) -> User | None:
        stmt = select(User).where(User.email == email.lower())
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def get_by_id(self, user_id: UUID) -> User | None:
        return await self.session.get(User, user_id)

    async def get_by_api_key(self, api_key: str) -> User | None:
        stmt = select(User).where(User.api_key == api_key)
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def get_all(self, role: str | None = None) -> list[User]:
        stmt = select(User)
        if role:
            stmt = stmt.where(User.role == role)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def create(self, *, email: str, password_hash: str, role: str, is_active: bool = True) -> User:
        user = User(email=email.lower(), password_hash=password_hash, role=role, is_active=is_active)
        self.session.add(user)
        await self.session.flush()
        return user

    async def update_status(self, user_id: UUID, is_active: bool) -> User | None:
        user = await self.get_by_id(user_id)
        if user:
            user.is_active = is_active
            await self.session.flush()
        return user

    async def update_api_key(self, user_id: UUID, api_key: str | None) -> User | None:
        user = await self.get_by_id(user_id)
        if user:
            user.api_key = api_key
            await self.session.flush()
        return user

    async def delete(self, user_id: UUID) -> bool:
        user = await self.get_by_id(user_id)
        if user:
            await self.session.delete(user)
            await self.session.flush()
            return True
        return False
