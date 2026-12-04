"""Meridian catalog service."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from meridian_catalog.api.routes import (
    directions_router,
    objects_router,
    owners_router,
    router,
    units_router,
)
from meridian_catalog.storage.db import check_database, engine
from meridian_platform.app import create_app


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    yield
    await engine.dispose()


app: FastAPI = create_app(
    service_name="catalog",
    title="Meridian Catalog Service",
    lifespan=lifespan,
    readiness=check_database,
    require_service_token=True,
)
app.include_router(router)
app.include_router(directions_router)
app.include_router(units_router)
app.include_router(owners_router)
app.include_router(objects_router)
