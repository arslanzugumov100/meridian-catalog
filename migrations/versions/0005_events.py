"""Добавить outbox и inbox для событийного контура.

Revision ID: 0005_events
Revises: 0004_units
Create Date: 2026-12-11
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0005_events"
down_revision: str | None = "0004_units"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "outbox_event",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("topic", sa.String(length=120), nullable=False),
        sa.Column("event_type", sa.String(length=120), nullable=False),
        sa.Column("aggregate_id", sa.Uuid(), nullable=False),
        sa.Column("payload", postgresql.JSONB(), nullable=False),
        sa.Column(
            "occurred_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("attempts", sa.Integer(), server_default="0", nullable=False),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column(
            "available_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("trace_id", sa.String(length=64), nullable=True),
        schema="catalog",
    )
    op.create_index(
        "outbox_pending_idx",
        "outbox_event",
        ["published_at", "available_at"],
        schema="catalog",
    )
    op.create_index("outbox_aggregate_idx", "outbox_event", ["aggregate_id"], schema="catalog")
    op.create_index("outbox_topic_idx", "outbox_event", ["topic"], schema="catalog")

    op.create_table(
        "inbox_event",
        sa.Column("event_id", sa.Uuid(), primary_key=True),
        sa.Column("topic", sa.String(length=120), nullable=False),
        sa.Column("consumer", sa.String(length=120), nullable=False),
        sa.Column(
            "received_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "processed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        schema="catalog",
    )


def downgrade() -> None:
    op.drop_table("inbox_event", schema="catalog")
    op.drop_index("outbox_topic_idx", table_name="outbox_event", schema="catalog")
    op.drop_index("outbox_aggregate_idx", table_name="outbox_event", schema="catalog")
    op.drop_index("outbox_pending_idx", table_name="outbox_event", schema="catalog")
    op.drop_table("outbox_event", schema="catalog")
