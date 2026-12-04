"""Catalog API."""

from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from meridian_catalog.repository import CatalogRepository
from meridian_catalog.storage.db import get_session

router = APIRouter(prefix="/v1/sor-codes", tags=["catalog"])


class SorCodeOut(BaseModel):
    code: str
    name: str


class DirectionOut(BaseModel):
    code: str
    name: str


class WorkTypeOut(BaseModel):
    direction_code: str
    code: str
    name: str
    unit_code: str
    unit: str
    unit_name: str
    do_types: str


class UnitOut(BaseModel):
    code: str
    name: str
    short_name: str


class BalanceOwnerOut(BaseModel):
    code: str
    name: str
    short_name: str


class CatalogObjectOut(BaseModel):
    id: UUID
    inventory_number: str
    name: str
    short_name: str
    owner_code: str
    owner_name: str
    okof_code: str | None


def get_repository(session: Annotated[AsyncSession, Depends(get_session)]) -> CatalogRepository:
    return CatalogRepository(session)


RepoDep = Annotated[CatalogRepository, Depends(get_repository)]


@router.get("", response_model=list[SorCodeOut])
async def list_sor_codes(
    repository: RepoDep,
    q: str | None = Query(default=None, max_length=200),
    limit: int = Query(default=10, ge=1, le=50),
) -> list[SorCodeOut]:
    if q is not None:
        query = q.strip()
        if len(query) < 3:
            return []
        rows = await repository.search_sor_codes(query, limit=limit)
    else:
        rows = await repository.list_sor_codes(limit=limit)
    return [SorCodeOut(code=code, name=name) for code, name in rows]


@router.get("/{code}", response_model=SorCodeOut)
async def get_sor_code(code: str, repository: RepoDep) -> SorCodeOut:
    item = await repository.get_sor_code(code)
    if item is None:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail="SOR code not found")
    return SorCodeOut(code=item.code, name=item.name)


directions_router = APIRouter(prefix="/v1/directions", tags=["catalog"])


@directions_router.get("", response_model=list[DirectionOut])
async def list_directions(repository: RepoDep) -> list[DirectionOut]:
    return [
        DirectionOut(code=item.code, name=item.name) for item in await repository.list_directions()
    ]


@directions_router.get("/{direction_code}/work-types", response_model=list[WorkTypeOut])
async def list_work_types(direction_code: str, repository: RepoDep) -> list[WorkTypeOut]:
    if await repository.get_direction(direction_code) is None:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail="Direction not found")
    return [
        WorkTypeOut(
            direction_code=item.direction_code,
            code=item.code,
            name=item.name,
            unit_code=item.unit_code,
            unit=item.unit.short_name,
            unit_name=item.unit.name,
            do_types=item.do_types,
        )
        for item in await repository.list_work_types(direction_code)
    ]


units_router = APIRouter(prefix="/v1/units", tags=["catalog"])


@units_router.get("", response_model=list[UnitOut])
async def list_units(repository: RepoDep) -> list[UnitOut]:
    return [
        UnitOut(code=item.code, name=item.name, short_name=item.short_name)
        for item in await repository.list_units()
    ]


owners_router = APIRouter(prefix="/v1/balance-owners", tags=["objects"])


@owners_router.get("", response_model=list[BalanceOwnerOut])
async def list_balance_owners(repository: RepoDep) -> list[BalanceOwnerOut]:
    return [
        BalanceOwnerOut(code=item.code, name=item.name, short_name=item.short_name)
        for item in await repository.list_balance_owners()
    ]


objects_router = APIRouter(prefix="/v1/objects", tags=["objects"])


@objects_router.get("", response_model=list[CatalogObjectOut])
async def list_objects(
    repository: RepoDep,
    q: str | None = Query(default=None, max_length=200),
    owner_code: str | None = Query(default=None, max_length=32),
    limit: int = Query(default=50, ge=1, le=200),
) -> list[CatalogObjectOut]:
    items = await repository.list_objects(query=q, owner_code=owner_code, limit=limit)
    return [
        CatalogObjectOut(
            id=item.id,
            inventory_number=item.inventory_number,
            name=item.name,
            short_name=item.short_name,
            owner_code=item.owner_code,
            owner_name=item.owner.name,
            okof_code=item.okof_code,
        )
        for item in items
    ]


@objects_router.get("/{object_id}", response_model=CatalogObjectOut)
async def get_object(object_id: UUID, repository: RepoDep) -> CatalogObjectOut:
    item = await repository.get_object(object_id)
    if item is None:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail="Object not found")
    return CatalogObjectOut(
        id=item.id,
        inventory_number=item.inventory_number,
        name=item.name,
        short_name=item.short_name,
        owner_code=item.owner_code,
        owner_name=item.owner.name,
        okof_code=item.okof_code,
    )
