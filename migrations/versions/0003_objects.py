"""Add the object register and balance owners.

Revision ID: 0003_objects
Revises: 0002_directions
Create Date: 2026-12-04
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_objects"
down_revision: str | None = "0002_directions"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "balance_owner",
        sa.Column("code", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=300), nullable=False),
        sa.Column("short_name", sa.String(length=120), nullable=False),
        sa.Column("sort_order", sa.Integer(), server_default="0", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.PrimaryKeyConstraint("code"),
        schema="catalog",
    )
    op.create_table(
        "catalog_object",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("external_id", sa.String(length=64), nullable=True),
        sa.Column("inventory_number", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=1000), nullable=False),
        sa.Column("short_name", sa.String(length=200), nullable=False),
        sa.Column("okof_code", sa.String(length=32), nullable=True),
        sa.Column("owner_code", sa.String(length=32), nullable=False),
        sa.Column("source_file", sa.String(length=255), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["owner_code"],
            ["catalog.balance_owner.code"],
            name="catalog_object_owner_fk",
        ),
        sa.PrimaryKeyConstraint("id"),
        schema="catalog",
    )
    op.create_index(
        "ix_catalog_object_external_id",
        "catalog_object",
        ["external_id"],
        schema="catalog",
    )
    op.create_index(
        "ix_catalog_object_owner_code",
        "catalog_object",
        ["owner_code"],
        schema="catalog",
    )
    op.create_index(
        "ix_catalog_object_inventory_number",
        "catalog_object",
        ["inventory_number"],
        schema="catalog",
        unique=True,
    )

    owners = sa.table(
        "balance_owner",
        sa.column("code", sa.String),
        sa.column("name", sa.String),
        sa.column("short_name", sa.String),
        sa.column("sort_order", sa.Integer),
        sa.column("is_active", sa.Boolean),
        schema="catalog",
    )
    op.bulk_insert(
        owners,
        [
            {
                "code": "makhachkala",
                "name": "ООО «Газпром трансгаз Махачкала»",
                "short_name": "Газпром трансгаз Махачкала",
                "sort_order": 10,
                "is_active": True,
            },
            {
                "code": "gazprom",
                "name": "ПАО «Газпром»",
                "short_name": "ПАО «Газпром»",
                "sort_order": 20,
                "is_active": True,
            },
        ],
    )


def downgrade() -> None:
    op.drop_table("catalog_object", schema="catalog")
    op.drop_table("balance_owner", schema="catalog")
