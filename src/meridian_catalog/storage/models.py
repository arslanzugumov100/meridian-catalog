"""Catalog models."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.types import Uuid

SCHEMA = "catalog"


class Base(DeclarativeBase):
    """Base class for catalog models."""


class SorCode(Base):
    """A code from the SOR classifier."""

    __tablename__ = "sor_code"
    __table_args__ = {"schema": SCHEMA}  # noqa: RUF012

    code: Mapped[str] = mapped_column(String(128), primary_key=True)
    name: Mapped[str] = mapped_column(String(500))
    level: Mapped[int | None] = mapped_column(Integer)
    branch: Mapped[str | None] = mapped_column(String(200))
    classifier_code: Mapped[str | None] = mapped_column(String(64))
    classifier_name: Mapped[str | None] = mapped_column(String(300))
    type_code: Mapped[str | None] = mapped_column(String(32))
    type_name: Mapped[str | None] = mapped_column(String(200))


class Direction(Base):
    """A diagnostics direction from table 2.3 of the DKR regulation."""

    __tablename__ = "direction"
    __table_args__ = {"schema": SCHEMA}  # noqa: RUF012

    code: Mapped[str] = mapped_column(String(16), primary_key=True)
    name: Mapped[str] = mapped_column(String(500))
    sort_order: Mapped[int] = mapped_column(Integer)


class MeasurementUnit(Base):
    """A unit of measurement for work volume."""

    __tablename__ = "measurement_unit"
    __table_args__ = {"schema": SCHEMA}  # noqa: RUF012

    code: Mapped[str] = mapped_column(String(16), primary_key=True)
    name: Mapped[str] = mapped_column(String(64))
    short_name: Mapped[str] = mapped_column(String(16))
    sort_order: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")


class WorkType(Base):
    """A work type that belongs to exactly one diagnostics direction."""

    __tablename__ = "work_type"
    __table_args__ = {"schema": SCHEMA}  # noqa: RUF012

    direction_code: Mapped[str] = mapped_column(String(16), primary_key=True)
    code: Mapped[str] = mapped_column(String(16), primary_key=True)
    name: Mapped[str] = mapped_column(String(500))
    unit_code: Mapped[str] = mapped_column(
        String(16), ForeignKey(f"{SCHEMA}.measurement_unit.code"), index=True
    )
    do_types: Mapped[str] = mapped_column(String(64), default="", server_default="")
    sort_order: Mapped[int] = mapped_column(Integer)

    unit: Mapped[MeasurementUnit] = relationship(lazy="joined")


class BalanceOwner(Base):
    """Who holds an object on the balance sheet: our company or another one."""

    __tablename__ = "balance_owner"
    __table_args__ = {"schema": SCHEMA}  # noqa: RUF012

    code: Mapped[str] = mapped_column(String(32), primary_key=True)
    name: Mapped[str] = mapped_column(String(300))
    short_name: Mapped[str] = mapped_column(String(120))
    sort_order: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")


class CatalogObject(Base):
    """An object from the fixed-asset register with its inventory number."""

    __tablename__ = "catalog_object"
    __table_args__ = {"schema": SCHEMA}  # noqa: RUF012

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid7)
    external_id: Mapped[str | None] = mapped_column(String(64), index=True)
    inventory_number: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(1000))
    short_name: Mapped[str] = mapped_column(String(200))
    okof_code: Mapped[str | None] = mapped_column(String(32))
    owner_code: Mapped[str] = mapped_column(
        String(32), ForeignKey(f"{SCHEMA}.balance_owner.code"), index=True
    )
    source_file: Mapped[str | None] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    owner: Mapped[BalanceOwner] = relationship(lazy="joined")
