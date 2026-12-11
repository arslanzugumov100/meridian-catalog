"""Catalog event worker: builds objects from the imported 4.29 plan."""

from __future__ import annotations

import asyncio
import signal
from typing import Any

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from meridian_catalog.objects_import import build_short_name
from meridian_catalog.repository import CatalogRepository
from meridian_catalog.storage.db import engine, session_factory
from meridian_catalog.storage.events import InboxEvent
from meridian_catalog.storage.models import CatalogObject
from meridian_platform.config import get_settings
from meridian_platform.events import TOPIC_REQUEST, run_consumer
from meridian_platform.logging import configure_logging
from meridian_platform.metrics import start_worker_metrics

logger = structlog.get_logger(__name__)

GROUP_ID = "meridian-catalog-events"
OWNER_CODE = "makhachkala"


async def handle_plan_import(session: AsyncSession, envelope: dict[str, Any]) -> None:
    """Upsert catalog objects by inventory number from the plan rows."""
    rows = envelope["data"].get("rows") or []
    repository = CatalogRepository(session)
    inventory_numbers = [
        str(row["inventory_number"]).strip() for row in rows if row.get("inventory_number")
    ]
    existing = await repository.list_objects_by_inventory(inventory_numbers)
    created = 0
    updated = 0
    for row in rows:
        inventory_number = str(row.get("inventory_number") or "").strip()
        object_name = str(row.get("object_name") or "").strip()
        if not inventory_number or not object_name:
            continue
        item = existing.get(inventory_number)
        if item is None:
            item = CatalogObject(
                inventory_number=inventory_number[:32],
                name=object_name[:1000],
                short_name=(build_short_name(object_name) or object_name[:200])[:200],
                external_id=(row.get("object_code") or None),
                owner_code=OWNER_CODE,
                source_file="form-4.29",
                is_active=True,
            )
            repository.add_object(item)
            existing[inventory_number] = item
            created += 1
        else:
            item.name = object_name[:1000]
            item.short_name = (build_short_name(object_name) or object_name[:200])[:200]
            item.is_active = True
            updated += 1
    logger.info(
        "catalog.plan_imported",
        plan_year=envelope["data"].get("plan_year"),
        rows=len(rows),
        created=created,
        updated=updated,
    )


async def run() -> None:
    settings = get_settings()
    configure_logging(
        level=settings.log_level,
        json_logs=settings.environment != "local",
    )
    metrics = start_worker_metrics(port=settings.metrics_port, service_name="catalog-events")
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for signum in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(signum, stop.set)

    tasks = [
        asyncio.create_task(
            run_consumer(
                service_name="catalog",
                topics=(TOPIC_REQUEST,),
                group_id=GROUP_ID,
                session_factory=session_factory,
                inbox_model=InboxEvent,
                handlers={"meridian.request.plan.imported.v1": handle_plan_import},
                bootstrap_servers=settings.kafka_bootstrap_servers,
                metrics=metrics,
            )
        ),
        asyncio.create_task(stop.wait()),
    ]
    done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
    for task in pending:
        task.cancel()
    await asyncio.gather(*pending, return_exceptions=True)
    for task in done:
        error = task.exception()
        if error is not None:
            logger.exception("catalog.events.failed", error=str(error))
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(run())
