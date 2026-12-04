"""Import the fixed-asset register (ведомость) into ``catalog.catalog_object``.

The SAP export splits long names into two columns and truncates the first part
at 50 characters. The importer joins the parts back, keeps the inventory number
as text (leading zeros matter) and upserts by inventory number.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import structlog
from openpyxl import load_workbook

from meridian_catalog.repository import CatalogRepository
from meridian_catalog.storage.db import session_factory
from meridian_catalog.storage.models import CatalogObject

logger = structlog.get_logger(__name__)

EXTERNAL_ID_COLUMN = 0
NAME_COLUMN = 4
NAME_CONTINUATION_COLUMN = 5
INVENTORY_COLUMN = 10
OKOF_COLUMN = 11
NAME_PART_LIMIT = 50
SHORT_NAME_LIMIT = 80

HEADER_INVENTORY = "Инвентарный номер"
HEADER_NAME = "Название основного средства"


@dataclass(frozen=True)
class ParsedObject:
    external_id: str | None
    inventory_number: str
    name: str
    short_name: str
    okof_code: str | None


@dataclass
class ImportReport:
    source_file: str
    owner_code: str
    dry_run: bool
    created: int = 0
    updated: int = 0
    unchanged: int = 0
    skipped_without_inventory: int = 0
    skipped_duplicates: int = 0
    skipped_owner_conflicts: int = 0
    inventory_numbers: list[str] = field(default_factory=list)


class ObjectImportError(Exception):
    """The workbook does not look like a fixed-asset register."""


def _cell_text(value: Any) -> str:
    """Convert a cell to text without touching internal spaces."""
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return str(value).replace("\u00a0", " ")


def normalize_text(value: Any) -> str:
    """Turn a cell into a trimmed single-space string."""
    return re.sub(r"\s+", " ", _cell_text(value)).strip()


def normalize_inventory(value: Any) -> str:
    """Keep the inventory number as text so leading zeros survive."""
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return normalize_text(value)


def merge_name(first: Any, continuation: Any) -> str:
    """Join the two name columns back into one full name.

    SAP cuts the first part at 50 characters. If the part is shorter, the cut
    landed on a space that the export trimmed, so a space is restored. If the
    part ends with punctuation or the next part starts with a quote, a space is
    needed as well. Otherwise the word was cut in half and parts join directly.
    """
    head = _cell_text(first).strip()
    tail = _cell_text(continuation).strip()
    if not head:
        return normalize_text(tail)
    if not tail:
        return normalize_text(head)
    needs_space = (
        len(head) < NAME_PART_LIMIT
        or head.endswith((".", ",", ";", ":"))
        or tail.startswith(('"', "«", "„"))
    )
    return normalize_text(f"{head} {tail}" if needs_space else f"{head}{tail}")


def build_short_name(name: str) -> str:
    """Build a searchable short label; the operator can refine it in the admin."""
    full_name = normalize_text(name)
    if not full_name:
        return ""
    quote_at = min(
        (position for position in (full_name.find('"'), full_name.find("«")) if position > 0),
        default=-1,
    )
    candidate = full_name[:quote_at].strip(" ,;:-") if quote_at > 0 else full_name
    if len(candidate) > SHORT_NAME_LIMIT:
        candidate = candidate[:SHORT_NAME_LIMIT].rsplit(" ", 1)[0].strip(" ,;:-")
    return candidate or full_name[:SHORT_NAME_LIMIT]


def parse_objects(path: Path, *, sheet: str = "Sheet1") -> list[ParsedObject]:
    """Read the register, joining split names and dropping service rows."""
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        if sheet not in workbook.sheetnames:
            raise ObjectImportError(f"Лист {sheet!r} не найден в {path.name}")
        worksheet = workbook[sheet]
        rows = worksheet.iter_rows(values_only=True)
        header = [normalize_text(cell) for cell in next(rows, ())]
        if HEADER_INVENTORY not in header or HEADER_NAME not in header:
            raise ObjectImportError(
                f"В {path.name} нет колонок {HEADER_INVENTORY!r} и {HEADER_NAME!r}"  # noqa: RUF001
            )

        parsed: list[ParsedObject] = []
        seen: set[str] = set()
        skipped_without_inventory = 0
        skipped_duplicates = 0
        for row in rows:
            if len(row) <= INVENTORY_COLUMN:
                continue
            inventory_number = normalize_inventory(row[INVENTORY_COLUMN])
            if not inventory_number:
                skipped_without_inventory += 1
                continue
            name = merge_name(row[NAME_COLUMN], row[NAME_CONTINUATION_COLUMN])
            if not name:
                skipped_without_inventory += 1
                continue
            if inventory_number in seen:
                skipped_duplicates += 1
                continue
            seen.add(inventory_number)
            parsed.append(
                ParsedObject(
                    external_id=normalize_text(row[EXTERNAL_ID_COLUMN]) or None,
                    inventory_number=inventory_number,
                    name=name,
                    short_name=build_short_name(name),
                    okof_code=normalize_text(row[OKOF_COLUMN]) or None,
                )
            )
        logger.info(
            "catalog.objects.parsed",
            source=path.name,
            objects=len(parsed),
            skipped_without_inventory=skipped_without_inventory,
            skipped_duplicates=skipped_duplicates,
        )
        return parsed
    finally:
        workbook.close()


async def import_objects(
    *,
    repository: CatalogRepository,
    objects: list[ParsedObject],
    owner_code: str,
    source_file: str,
    dry_run: bool = False,
) -> ImportReport:
    """Upsert objects by inventory number. One transaction for the whole file."""
    if await repository.get_balance_owner(owner_code) is None:
        raise ObjectImportError(f"Неизвестный балансодержатель: {owner_code}")

    report = ImportReport(
        source_file=source_file,
        owner_code=owner_code,
        dry_run=dry_run,
        inventory_numbers=[item.inventory_number for item in objects],
    )
    existing = await repository.list_objects_by_inventory(report.inventory_numbers)

    for item in objects:
        current = existing.get(item.inventory_number)
        if current is None:
            report.created += 1
            if not dry_run:
                repository.add_object(
                    CatalogObject(
                        external_id=item.external_id,
                        inventory_number=item.inventory_number,
                        name=item.name,
                        short_name=item.short_name,
                        okof_code=item.okof_code,
                        owner_code=owner_code,
                        source_file=source_file,
                    )
                )
            continue

        if current.owner_code != owner_code:
            # The same inventory number belongs to another balance holder.
            # Moving an object between owners is a manual decision, not an import.
            report.skipped_owner_conflicts += 1
            continue

        changed = (
            current.external_id != item.external_id
            or current.name != item.name
            or current.short_name != item.short_name
            or current.okof_code != item.okof_code
            or current.source_file != source_file
            or not current.is_active
        )
        if not changed:
            report.unchanged += 1
            continue
        report.updated += 1
        if not dry_run:
            current.external_id = item.external_id
            current.name = item.name
            current.short_name = item.short_name
            current.okof_code = item.okof_code
            current.owner_code = owner_code
            current.source_file = source_file
            current.is_active = True

    if not dry_run:
        await repository.commit()
    logger.info(
        "catalog.objects.imported",
        source=source_file,
        owner=owner_code,
        created=report.created,
        updated=report.updated,
        unchanged=report.unchanged,
        skipped_owner_conflicts=report.skipped_owner_conflicts,
        dry_run=dry_run,
    )
    return report


async def _run(args: argparse.Namespace, path: Path) -> None:
    objects = parse_objects(path, sheet=args.sheet)
    async with session_factory() as session:
        report = await import_objects(
            repository=CatalogRepository(session),
            objects=objects,
            owner_code=args.owner_code,
            source_file=path.name,
            dry_run=args.dry_run,
        )
    print(json.dumps(asdict(report), ensure_ascii=False, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description="Import the fixed-asset register")
    parser.add_argument("--file", required=True, help="path to the XLSX register")
    parser.add_argument("--owner-code", required=True, help="catalog.balance_owner.code")
    parser.add_argument("--sheet", default="Sheet1", help="worksheet name")
    parser.add_argument("--dry-run", action="store_true", help="parse and compare only")
    args = parser.parse_args()
    asyncio.run(_run(args, Path(args.file).expanduser()))


if __name__ == "__main__":
    main()
