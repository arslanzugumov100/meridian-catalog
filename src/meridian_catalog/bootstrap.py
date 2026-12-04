"""Seed the SOR classifier, diagnostics directions and work types once."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import structlog

from meridian_catalog.repository import CatalogRepository
from meridian_catalog.storage.db import session_factory
from meridian_catalog.storage.models import Direction, MeasurementUnit, SorCode, WorkType

logger = structlog.get_logger(__name__)
DATA = Path(__file__).parent / "data" / "sor.json"
DIRECTIONS_DATA = Path(__file__).parent / "data" / "directions.json"
UNITS_DATA = Path(__file__).parent / "data" / "units.json"


async def seed_sor(repository: CatalogRepository) -> None:
    if await repository.list_sor_codes():
        logger.info("catalog.sor.already_seeded")
        return
    rows = json.loads(DATA.read_text(encoding="utf-8"))
    await repository.add_sor_codes(
        [
            SorCode(
                code=row["code"],
                name=row["name"],
                level=row.get("level"),
                branch=row.get("branch"),
                classifier_code=row.get("classifier_code"),
                classifier_name=row.get("classifier_name"),
                type_code=row.get("type_code"),
                type_name=row.get("type_name"),
            )
            for row in rows
        ]
    )
    logger.info("catalog.sor.seeded", count=len(rows))


async def seed_units(repository: CatalogRepository) -> None:
    if await repository.list_units():
        logger.info("catalog.units.already_seeded")
        return
    rows = json.loads(UNITS_DATA.read_text(encoding="utf-8"))["units"]
    await repository.add_units(
        [
            MeasurementUnit(
                code=row["code"],
                name=row["name"],
                short_name=row["short_name"],
                sort_order=row["sort_order"],
            )
            for row in rows
        ]
    )
    logger.info("catalog.units.seeded", count=len(rows))


async def seed_directions(repository: CatalogRepository) -> None:
    if await repository.list_directions():
        logger.info("catalog.directions.already_seeded")
        return
    payload = json.loads(DIRECTIONS_DATA.read_text(encoding="utf-8"))
    await repository.add_directions(
        [
            Direction(
                code=row["code"],
                name=row["name"],
                sort_order=row["sort_order"],
            )
            for row in payload["directions"]
        ],
        [
            WorkType(
                direction_code=row["direction_code"],
                code=row["code"],
                name=row["name"],
                unit_code=row["unit_code"],
                do_types=row["do_types"],
                sort_order=row["sort_order"],
            )
            for row in payload["work_types"]
        ],
    )
    logger.info(
        "catalog.directions.seeded",
        directions=len(payload["directions"]),
        work_types=len(payload["work_types"]),
    )


async def seed() -> None:
    async with session_factory() as session:
        repository = CatalogRepository(session)
        await seed_sor(repository)
        await seed_units(repository)
        await seed_directions(repository)


if __name__ == "__main__":
    asyncio.run(seed())
