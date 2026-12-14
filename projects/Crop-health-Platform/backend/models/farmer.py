# backend/models/farmer.py

"""
Canonical SQLAlchemy ORM model for the `farmer` table.

This module is a pure persistence mapping — it mirrors the locked
`database/schema/schema.sql` definition of the `farmer` table exactly.
It contains no business logic, authentication, advisory generation,
GIS calculations, or notification orchestration.

The farmer entity is the parent of the agricultural data hierarchy:
    farmer → field → observation

There is NO direct farmer→observation relationship in the locked schema.
Observations belong to fields; fields belong to farmers.
"""

from datetime import datetime
from typing import List
from uuid import UUID

from sqlalchemy import Boolean, DateTime, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database.base import Base


class Farmer(Base):
    """
    ORM representation of the `farmer` table.

    Columns, types, nullability, defaults, and constraints are taken
    verbatim from the canonical schema.sql CREATE TABLE farmer block.
    """

    __tablename__ = "farmer"

    # ------------------------------------------------------------------
    # Columns (mirror schema.sql exactly)
    # ------------------------------------------------------------------

    # id UUID PRIMARY KEY DEFAULT gen_random_uuid()
    id: Mapped[UUID] = mapped_column(
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )

    # phone_number VARCHAR(20) NOT NULL UNIQUE
    phone_number: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        unique=True,
    )

    # name VARCHAR(120) NOT NULL
    name: Mapped[str] = mapped_column(
        String(120),
        nullable=False,
    )

    # preferred_language VARCHAR(5) NOT NULL DEFAULT 'en'
    # CHECK (preferred_language IN ('en', 'hi', 'mr')) — enforced at DB level
    preferred_language: Mapped[str] = mapped_column(
        String(5),
        nullable=False,
        server_default=text("'en'"),
    )

    # is_active BOOLEAN NOT NULL DEFAULT TRUE
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=text("TRUE"),
    )

    # created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("NOW()"),
    )

    # updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("NOW()"),
    )

    # ------------------------------------------------------------------
    # Relationships
    # ------------------------------------------------------------------
    # Bidirectional relationships are exposed only where the canonical
    # schema defines a FK pointing back to farmer.id.
    #
    # No ORM-level cascade is configured — deletion semantics are handled
    # by the database's ON DELETE rules (CASCADE for fields/notifications,
    # default NO ACTION for expert_validations). This avoids introducing
    # ORM-only cascading behavior that diverges from the locked schema.

    # farmer → field (1:N) via field.farmer_id
    # DB constraint: ON DELETE CASCADE
    fields: Mapped[List["Field"]] = relationship(
        "Field",
        back_populates="farmer",
    )

    # farmer → expert_validation (1:N) via expert_validation.expert_id
    # DB constraint: default ON DELETE NO ACTION
    #
    # Note: this relationship reflects the schema's FK structure only.
    # It does NOT imply every farmer is an agronomist — role/authorization
    # checks belong in the service/API layer, not the persistence model.
    expert_validations: Mapped[List["ExpertValidation"]] = relationship(
        "ExpertValidation",
        back_populates="expert",
    )

    # farmer → notification (1:N) via notification.farmer_id
    # DB constraint: ON DELETE CASCADE
    notifications: Mapped[List["Notification"]] = relationship(
        "Notification",
        back_populates="farmer",
    )