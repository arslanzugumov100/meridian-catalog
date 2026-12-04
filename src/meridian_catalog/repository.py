"""Catalog repository."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from meridian_catalog.storage.models import (
    BalanceOwner,
    CatalogObject,
    Direction,
    MeasurementUnit,
    SorCode,
    WorkType,
)

# SAP exports mix Latin and Cyrillic lookalikes. Search normalizes both sides,
# so a Cyrillic query still finds the object.
_LATIN_LOOKALIKES = "ABCEHKMOPTXYabcehkmoptxy"
_CYRILLIC_LOOKALIKES = "АВСЕНКМОРТХУавсенкмортху"
_LOOKALIKE_TABLE = str.maketrans(_LATIN_LOOKALIKES, _CYRILLIC_LOOKALIKES)


class CatalogRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_sor_codes(self, *, limit: int | None = None) -> list[tuple[str, str]]:
        statement = select(SorCode.code, SorCode.name).order_by(SorCode.code)
        if limit is not None:
            statement = statement.limit(limit)
        result = await self._session.execute(statement)
        return [(code, name) for code, name in result.all()]

    async def search_sor_codes(self, query: str, *, limit: int = 10) -> list[tuple[str, str]]:
        """Search by code or by name; both are case-insensitive."""
        code_pattern = f"%{_escape_like(query)}%"
        name_pattern = f"%{_escape_like(normalize_search(query))}%"
        result = await self._session.execute(
            select(SorCode.code, SorCode.name)
            .where(
                or_(
                    SorCode.code.ilike(code_pattern, escape="\\"),
                    _search_column(SorCode.name).like(name_pattern, escape="\\"),
                )
            )
            .order_by(SorCode.code)
            .limit(limit)
        )
        return [(code, name) for code, name in result.all()]

    async def get_sor_code(self, code: str) -> SorCode | None:
        return await self._session.get(SorCode, code)

    async def add_sor_codes(self, rows: list[SorCode]) -> None:
        self._session.add_all(rows)
        await self._session.commit()

    async def list_directions(self) -> list[Direction]:
        result = await self._session.execute(select(Direction).order_by(Direction.sort_order))
        return list(result.scalars().all())

    async def get_direction(self, code: str) -> Direction | None:
        return await self._session.get(Direction, code)

    async def list_units(self, *, only_active: bool = True) -> list[MeasurementUnit]:
        statement = select(MeasurementUnit).order_by(
            MeasurementUnit.sort_order, MeasurementUnit.code
        )
        if only_active:
            statement = statement.where(MeasurementUnit.is_active.is_(True))
        result = await self._session.execute(statement)
        return list(result.scalars().all())

    async def add_units(self, units: list[MeasurementUnit]) -> None:
        self._session.add_all(units)
        await self._session.commit()

    async def list_work_types(self, direction_code: str) -> list[WorkType]:
        result = await self._session.execute(
            select(WorkType)
            .where(WorkType.direction_code == direction_code)
            .order_by(WorkType.sort_order)
        )
        return list(result.scalars().all())

    async def add_directions(self, directions: list[Direction], work_types: list[WorkType]) -> None:
        self._session.add_all(directions)
        self._session.add_all(work_types)
        await self._session.commit()

    async def list_balance_owners(self, *, only_active: bool = True) -> list[BalanceOwner]:
        statement = select(BalanceOwner).order_by(BalanceOwner.sort_order, BalanceOwner.code)
        if only_active:
            statement = statement.where(BalanceOwner.is_active.is_(True))
        result = await self._session.execute(statement)
        return list(result.scalars().all())

    async def get_balance_owner(self, code: str) -> BalanceOwner | None:
        return await self._session.get(BalanceOwner, code)

    async def list_objects(
        self,
        *,
        query: str | None = None,
        owner_code: str | None = None,
        limit: int = 50,
    ) -> list[CatalogObject]:
        statement = (
            select(CatalogObject)
            .where(CatalogObject.is_active.is_(True))
            .order_by(CatalogObject.short_name, CatalogObject.inventory_number)
            .limit(limit)
        )
        if owner_code:
            statement = statement.where(CatalogObject.owner_code == owner_code)
        if query:
            pattern = f"%{_escape_like(normalize_search(query))}%"
            statement = statement.where(
                or_(
                    _search_column(CatalogObject.name).like(pattern, escape="\\"),
                    _search_column(CatalogObject.short_name).like(pattern, escape="\\"),
                    _search_column(CatalogObject.inventory_number).like(pattern, escape="\\"),
                )
            )
        result = await self._session.execute(statement)
        return list(result.scalars().all())

    async def get_object(self, object_id: uuid.UUID) -> CatalogObject | None:
        result = await self._session.execute(
            select(CatalogObject).where(CatalogObject.id == object_id)
        )
        return result.scalar_one_or_none()

    async def list_objects_by_inventory(
        self, inventory_numbers: list[str]
    ) -> dict[str, CatalogObject]:
        if not inventory_numbers:
            return {}
        result = await self._session.execute(
            select(CatalogObject).where(CatalogObject.inventory_number.in_(inventory_numbers))
        )
        return {item.inventory_number: item for item in result.scalars().all()}

    async def count_objects(self) -> int:
        result = await self._session.execute(select(func.count()).select_from(CatalogObject))
        return int(result.scalar_one())

    def add_object(self, item: CatalogObject) -> None:
        self._session.add(item)

    async def commit(self) -> None:
        await self._session.commit()


def normalize_search(value: str) -> str:
    """Lowercase and replace Latin lookalikes, so search ignores SAP typos."""
    return value.translate(_LOOKALIKE_TABLE).lower()


def _search_column(column: Any) -> Any:
    return func.translate(func.lower(column), _LATIN_LOOKALIKES, _CYRILLIC_LOOKALIKES)


def _escape_like(value: str) -> str:
    """Escape LIKE wildcards so a user query is matched literally."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
