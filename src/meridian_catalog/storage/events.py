"""Outbox and inbox models for the catalog service."""

from meridian_catalog.storage.models import SCHEMA, Base
from meridian_platform.events.models import build_inbox_model, build_outbox_model

OutboxEvent = build_outbox_model(Base, schema=SCHEMA)
InboxEvent = build_inbox_model(Base, schema=SCHEMA)
