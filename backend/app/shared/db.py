"""Database engine and session factory. Repositories live in each context's infra/postgres."""

from collections.abc import AsyncIterator
from functools import lru_cache

from sqlalchemy.ext.asyncio import (
    AsyncConnection,
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.shared.settings import get_settings


@lru_cache
def get_engine() -> AsyncEngine:
    return create_async_engine(get_settings().database_url, pool_pre_ping=True)


def get_sessionmaker() -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(get_engine(), expire_on_commit=False)


async def get_connection() -> AsyncIterator[AsyncConnection]:
    """FastAPI dependency: one transaction per request; commits on success, rolls back on error."""
    async with get_engine().begin() as conn:
        yield conn
