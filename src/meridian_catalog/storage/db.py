"""Async database session for the catalog service."""

from collections.abc import AsyncIterator

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from meridian_platform.db import create_engine, create_session_factory

engine = create_engine()
session_factory = create_session_factory(engine)


async def get_session() -> AsyncIterator[AsyncSession]:
    async with session_factory() as session:
        yield session


async def check_database() -> None:
    """Readiness check: one round-trip to Postgres."""
    async with engine.connect() as connection:
        await connection.execute(text("select 1"))
