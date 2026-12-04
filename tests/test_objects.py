"""The fixed-asset register importer."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import openpyxl
import pytest

from meridian_catalog.objects_import import (
    ObjectImportError,
    ParsedObject,
    build_short_name,
    import_objects,
    merge_name,
    normalize_inventory,
    parse_objects,
)
from meridian_catalog.repository import normalize_search

HEADER = [
    "Основное средство",
    "Субномер",
    "Поступление: первоначальная стоимость",
    "Класс ОснСр",
    "Название основного средства",
    "Название основного средства (2)",
    "ПСт",
    "Аморт/НИт",
    "БСт",
    "Амортизация за месяц",
    "Инвентарный номер",
    "Код ОКОФ",
]


def test_merge_name_restores_a_word_cut_at_fifty_characters() -> None:
    head = "Блок маслохозяйства  на компрессорной станции  Изб"
    assert merge_name(head, "ербаш") == "Блок маслохозяйства на компрессорной станции Избербаш"


def test_merge_name_returns_a_space_when_the_cut_landed_on_a_space() -> None:
    head = "Отaпливаемые склады на компрессорной"
    assert merge_name(head, 'станции "Избербаш"') == (
        'Отaпливаемые склады на компрессорной станции "Избербаш"'
    )


def test_merge_name_keeps_a_space_before_a_quoted_location() -> None:
    assert merge_name("Служебное здание РЭП к ГРС", '"Ботлих"') == (
        'Служебное здание РЭП к ГРС "Ботлих"'
    )


def test_merge_name_handles_punctuation_and_empty_parts() -> None:
    assert merge_name("129.4 км.", "Тарумовское ЛПУМГ") == "129.4 км. Тарумовское ЛПУМГ"
    assert merge_name("", "Только вторая часть") == "Только вторая часть"
    assert merge_name("Только первая часть", None) == "Только первая часть"


def test_build_short_name_stops_before_the_location_quote() -> None:
    assert build_short_name('Дом оператора ГРС "Мужукай"') == "Дом оператора ГРС"


def test_build_short_name_limits_a_long_name_at_a_word_boundary() -> None:
    short = build_short_name(
        "Магистральный газопровод Моздок-Казимагомед 54.0 км. с 626 по 572 км. Махачкалинский ЛПУМГ"
    )
    assert len(short) <= 80
    assert not short.endswith(" ")


def test_inventory_number_keeps_leading_zeros() -> None:
    assert normalize_inventory("004555") == "004555"
    assert normalize_inventory(4555.0) == "4555"


def test_parse_objects_joins_names_and_skips_service_rows(tmp_path: Path) -> None:
    path = tmp_path / "register.xlsx"
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    assert sheet is not None
    sheet.title = "Sheet1"
    sheet.append(HEADER)
    sheet.append(
        [
            "200038415",
            "0",
            "12221",
            "2021",
            "Блок маслохозяйства  на компрессорной станции  Изб",
            "ербаш",
            "15030000",
            "-13410159",
            "1619841",
            "0",
            "081925",
            "210.00.11.10.911",
        ]
    )
    sheet.append(
        [
            "976000000008",
            "0",
            "970006",
            "97300006",
            "Объект без инвентарного номера",
            "",
            "0",
            "0",
            "0",
            "0",
            "",
            "",
        ]
    )
    sheet.append(
        [
            "200038419",
            "0",
            "12221",
            "2021",
            "Другой объект",
            "",
            "0",
            "0",
            "0",
            "0",
            "081925",
            "210.00.11.10.520",
        ]
    )
    sheet.append(["БЕ 0001 ПАО Газпром", "", "", "", "", "", "0", "0", "0", "0", "", ""])
    workbook.save(path)

    objects = parse_objects(path)

    assert [item.inventory_number for item in objects] == ["081925"]
    assert objects[0].name == "Блок маслохозяйства на компрессорной станции Избербаш"
    assert objects[0].short_name == "Блок маслохозяйства на компрессорной станции Избербаш"
    assert objects[0].okof_code == "210.00.11.10.911"


def test_parse_objects_rejects_a_foreign_workbook(tmp_path: Path) -> None:
    path = tmp_path / "foreign.xlsx"
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    assert sheet is not None
    sheet.append(["Колонка", "Другая"])
    workbook.save(path)

    with pytest.raises(ObjectImportError):
        parse_objects(path)


def test_search_normalizes_latin_lookalikes_from_sap() -> None:
    assert normalize_search("Cклад Aнгар") == normalize_search("Склад Ангар")
    assert normalize_search("Oтапливаемые") == normalize_search("Отапливаемые")


class FakeRepository:
    """Minimal repository for the owner-conflict branch."""

    def __init__(self, existing: Any) -> None:
        self._existing = existing
        self.commits = 0

    async def get_balance_owner(self, code: str) -> Any:
        return object()

    async def list_objects_by_inventory(self, numbers: list[str]) -> dict[str, Any]:
        return {str(self._existing.inventory_number): self._existing}

    def add_object(self, item: Any) -> None:
        raise AssertionError("an owner conflict must not create a row")

    async def commit(self) -> None:
        self.commits += 1


async def test_import_does_not_move_an_object_to_another_owner() -> None:
    existing = type(
        "Existing",
        (),
        {
            "inventory_number": "081925",
            "owner_code": "gazprom",
            "external_id": None,
            "name": "Старое имя",
            "short_name": "Старое имя",
            "okof_code": None,
            "source_file": None,
            "is_active": True,
        },
    )()
    report = await import_objects(
        repository=FakeRepository(existing),  # type: ignore[arg-type]
        objects=[
            ParsedObject(
                external_id="200038415",
                inventory_number="081925",
                name="Новое имя",
                short_name="Новое имя",
                okof_code=None,
            )
        ],
        owner_code="makhachkala",
        source_file="register.xlsx",
    )

    assert report.skipped_owner_conflicts == 1
    assert report.created == 0
    assert report.updated == 0
