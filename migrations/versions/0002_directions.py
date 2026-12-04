"""Create diagnostics directions and work types from table 2.3.

Revision ID: 0002_directions
Revises: 0001_sor
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_directions"
down_revision: str | None = "0001_sor"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "direction",
        sa.Column("code", sa.String(length=16), nullable=False),
        sa.Column("name", sa.String(length=500), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("code"),
        schema="catalog",
    )
    op.create_table(
        "work_type",
        sa.Column("direction_code", sa.String(length=16), nullable=False),
        sa.Column("code", sa.String(length=16), nullable=False),
        sa.Column("name", sa.String(length=500), nullable=False),
        sa.Column("unit", sa.String(length=16), nullable=False),
        sa.Column("do_types", sa.String(length=64), server_default="", nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["direction_code"], ["catalog.direction.code"]),
        sa.PrimaryKeyConstraint("direction_code", "code"),
        schema="catalog",
    )
    op.create_index(
        "work_type_direction_idx",
        "work_type",
        ["direction_code"],
        schema="catalog",
    )


def downgrade() -> None:
    op.drop_index("work_type_direction_idx", table_name="work_type", schema="catalog")
    op.drop_table("work_type", schema="catalog")
    op.drop_table("direction", schema="catalog")
