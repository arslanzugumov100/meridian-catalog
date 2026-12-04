"""The diagnostics reference data matches table 2.3 of the DKR regulation."""

from __future__ import annotations

import json
from pathlib import Path

DATA = Path(__file__).parents[1] / "src" / "meridian_catalog" / "data" / "directions.json"


def test_directions_and_work_types_are_complete() -> None:
    payload = json.loads(DATA.read_text(encoding="utf-8"))
    directions = payload["directions"]
    work_types = payload["work_types"]

    assert len(directions) == 15
    assert len(work_types) == 148
    assert len({item["code"] for item in directions}) == len(directions)
    assert len({(item["direction_code"], item["code"]) for item in work_types}) == len(work_types)


def test_each_work_type_belongs_to_a_known_direction() -> None:
    payload = json.loads(DATA.read_text(encoding="utf-8"))
    direction_codes = {item["code"] for item in payload["directions"]}

    assert all(item["direction_code"] in direction_codes for item in payload["work_types"])
    assert all(
        item["code"].startswith(item["direction_code"][:-2]) for item in payload["work_types"]
    )


def test_work_types_use_units_from_the_reference() -> None:
    units_path = Path(__file__).parents[1] / "src" / "meridian_catalog" / "data" / "units.json"
    unit_codes = {
        item["code"] for item in json.loads(units_path.read_text(encoding="utf-8"))["units"]
    }
    payload = json.loads(DATA.read_text(encoding="utf-8"))

    assert len(unit_codes) == len(json.loads(units_path.read_text(encoding="utf-8"))["units"])
    assert all(item["unit_code"] in unit_codes for item in payload["work_types"])
