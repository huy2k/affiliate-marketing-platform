from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Annotated

from affiliate_shared.auth import TokenPayload, jwt_dependency
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.db import get_session_factory


async def get_db_session() -> AsyncIterator[AsyncSession]:
    factory = get_session_factory()
    session = factory()
    try:
        yield session
    finally:
        await session.close()


def get_current_user_dep():
    settings = get_settings()
    return jwt_dependency(settings.jwt_secret, settings.jwt_algorithm)


CurrentUser = Annotated[TokenPayload, Depends(get_current_user_dep())]
DbSession = Annotated[AsyncSession, Depends(get_db_session)]
SettingsDep = Annotated[Settings, Depends(get_settings)]
