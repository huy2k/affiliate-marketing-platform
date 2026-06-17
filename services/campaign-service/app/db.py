from __future__ import annotations

from functools import lru_cache

from affiliate_shared.db import make_engine, make_session_factory
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker

from app.core.config import get_settings


@lru_cache(maxsize=1)
def get_engine() -> AsyncEngine:
    settings = get_settings()
    return make_engine(settings.database_url)


@lru_cache(maxsize=1)
def get_session_factory() -> async_sessionmaker:
    return make_session_factory(get_engine())
