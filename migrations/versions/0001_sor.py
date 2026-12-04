"""Create SOR classifier table.

Revision ID: 0001_sor
Revises:
Create Date: 2026-12-02
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001_sor"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("create schema if not exists catalog")
    op.create_table(
        "sor_code",
        sa.Column("code", sa.String(length=128), nullable=False),
        sa.Column("name", sa.String(length=500), nullable=False),
        sa.Column("level", sa.Integer(), nullable=True),
        sa.Column("branch", sa.String(length=200), nullable=True),
        sa.Column("classifier_code", sa.String(length=64), nullable=True),
        sa.Column("classifier_name", sa.String(length=300), nullable=True),
        sa.Column("type_code", sa.String(length=32), nullable=True),
        sa.Column("type_name", sa.String(length=200), nullable=True),
        sa.PrimaryKeyConstraint("code"),
        schema="catalog",
    )


def downgrade() -> None:
    op.drop_table("sor_code", schema="catalog")
