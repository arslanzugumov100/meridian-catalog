"""Store work volume units in a reference table.

Work types used a free-text ``unit`` column. The unit now lives in
``catalog.measurement_unit`` and work types reference it by code.

Revision ID: 0004_units
Revises: 0003_objects
Create Date: 2026-12-04
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004_units"
down_revision: str | None = "0003_objects"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

UNITS = [
    ("km", "километр", "км", 10),
    ("m", "метр", "м", 20),
    ("m2", "квадратный метр", "м²", 30),
    ("m3", "кубический метр", "м³", 40),
    ("sht", "штука", "шт.", 50),
    ("kompl", "комплект", "компл.", 60),
    ("t", "тонна", "т", 70),
    ("pm", "погонный метр", "п.м.", 80),
    ("hour", "человеко-час", "чел.-ч", 90),
]

OLD_UNIT_TO_CODE = {"км": "km", "м": "m", "м²": "m2", "м³": "m3", "шт.": "sht"}


def upgrade() -> None:
    units_table = op.create_table(
        "measurement_unit",
        sa.Column("code", sa.String(length=16), nullable=False),
        sa.Column("name", sa.String(length=64), nullable=False),
        sa.Column("short_name", sa.String(length=16), nullable=False),
        sa.Column("sort_order", sa.Integer(), server_default="0", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.PrimaryKeyConstraint("code"),
        schema="catalog",
    )
    op.bulk_insert(
        units_table,
        [
            {
                "code": code,
                "name": name,
                "short_name": short_name,
                "sort_order": sort_order,
                "is_active": True,
            }
            for code, name, short_name, sort_order in UNITS
        ],
    )
    op.add_column(
        "work_type",
        sa.Column("unit_code", sa.String(length=16), nullable=True),
        schema="catalog",
    )
    for old_unit, code in OLD_UNIT_TO_CODE.items():
        op.execute(
            sa.text("update catalog.work_type set unit_code = :code where unit = :unit").bindparams(
                code=code, unit=old_unit
            )
        )
    # Anything unexpected keeps a safe default instead of blocking the migration.
    op.execute("update catalog.work_type set unit_code = 'sht' where unit_code is null")
    op.alter_column(
        "work_type",
        "unit_code",
        existing_type=sa.String(length=16),
        nullable=False,
        schema="catalog",
    )
    op.create_foreign_key(
        "work_type_unit_code_fkey",
        "work_type",
        "measurement_unit",
        ["unit_code"],
        ["code"],
        source_schema="catalog",
        referent_schema="catalog",
    )
    op.create_index(
        "work_type_unit_code_idx",
        "work_type",
        ["unit_code"],
        schema="catalog",
    )
    op.drop_column("work_type", "unit", schema="catalog")


def downgrade() -> None:
    op.add_column(
        "work_type",
        sa.Column("unit", sa.String(length=16), nullable=True),
        schema="catalog",
    )
    op.execute(
        "update catalog.work_type as wt set unit = mu.short_name "
        "from catalog.measurement_unit as mu where mu.code = wt.unit_code"
    )
    op.alter_column(
        "work_type",
        "unit",
        existing_type=sa.String(length=16),
        nullable=False,
        schema="catalog",
    )
    op.drop_index("work_type_unit_code_idx", table_name="work_type", schema="catalog")
    op.drop_constraint(
        "work_type_unit_code_fkey", "work_type", schema="catalog", type_="foreignkey"
    )
    op.drop_column("work_type", "unit_code", schema="catalog")
    op.drop_table("measurement_unit", schema="catalog")
