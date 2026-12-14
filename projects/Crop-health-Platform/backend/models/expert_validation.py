# backend/models/expert_validation.py

"""
Canonical SQLAlchemy ORM model for the `expert_validation` table.

This module is a pure persistence mapping — it mirrors the locked
`database/schema/schema.sql` definition of the `expert_validation` table
exactly. It contains no business logic, expert workflow, advisory generation,
risk calculation, or notification dispatch.

The expert_validation entity represents a single human/agronomist verification
decision attached to an observation. It stores the validator identity,
decision status, optional corrected diagnosis, free-form comments, and
validation/creation timestamps.

Key architectural invariants:
    - Multiple validation records per observation are intentional (history).
      A 'confirmed' record blocks duplicate validation (enforced by validation_recorder.py).
    - expert_id references farmer.id (the farmer table serves as the
      application's user identity store; no separate expert table exists).
    - The model is passive: it stores the decision; validation_recorder.py
      owns the decision workflow.
    - decision values (canonical): 'confirmed', 'corrected', 'rejected'

Relationship graph:
    Farmer ←── expert_id ── ExpertValidation ── observation_id ──→ Observation
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database.base import Base
from backend.models.observation import Observation
from backend.models.farmer import Farmer


class ExpertValidation(Base):
    """
    ORM representation of the `expert_validation` table.

    Columns, types, nullability, defaults, and constraints are taken
    verbatim from the canonical schema.sql CREATE TABLE expert_validation block.
    """

    __tablename__ = "expert_validation"

    # ------------------------------------------------------------------
    # Columns (mirror schema.sql exactly)
    # ------------------------------------------------------------------

    # id UUID PRIMARY KEY DEFAULT gen_random_uuid()
    id: Mapped[UUID] = mapped_column(
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )

    # observation_id UUID NOT NULL
    # FK → observation.id ON DELETE CASCADE
    #
    # The observation being reviewed. An expert validates a specific
    # observation, not an abstract field — field context is reachable
    # through observation.field_id.
    observation_id: Mapped[UUID] = mapped_column(
        ForeignKey("observation.id", ondelete="CASCADE"),
        nullable=False,
    )

    # expert_id UUID NOT NULL
    # FK → farmer.id ON DELETE SET NULL
    #
    # The farmer/user account representing the validator/expert. The farmer table
    # serves as the application's user identity store; no separate expert
    # or agronomist table exists. ON DELETE SET NULL preserves the
    # validation record if the validator account is removed.
    expert_id: Mapped[UUID] = mapped_column(
        ForeignKey("farmer.id", ondelete="SET NULL"),
        nullable=False,
    )

    # decision VARCHAR(32) NOT NULL
    # CHECK (decision IN ('confirmed', 'corrected', 'rejected'))
    #
    # The expert's decision.
    # - 'confirmed': AI diagnosis is valid; no changes needed.
    # - 'corrected': AI diagnosis was wrong; corrected_diagnosis has the true diagnosis.
    # - 'rejected': Observation should not trigger any alert/advisory.
    # A 'confirmed' record blocks subsequent validation (only one confirmed per observation).
    decision: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
    )

    # corrected_diagnosis VARCHAR(160) NULLABLE
    # If decision is 'corrected', this field contains the expert's corrected diagnosis.
    # If decision is 'confirmed' or 'rejected', this field should be NULL.
    corrected_diagnosis: Mapped[Optional[str]] = mapped_column(
        String(160),
        nullable=True,
    )

    # comments TEXT NULLABLE
    # Free-form agronomist commentary (e.g., symptom observations,
    # reason for rejection/correction, confirmation notes).
    # The model persists this text; it does NOT generate, translate,
    # or enrich it. Comments are selected/edited by the expert in the UI before submission.
    comments: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # validated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    # When the validation decision was made. This is the semantic
    # decision timestamp, distinct from created_at (record lifecycle).
    validated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("NOW()"),
    )

    # created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    # Record creation timestamp. This field DOES exist in expert_validation
    # (unlike priority_event, where created_at was explicitly removed).
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("NOW()"),
    )

    # ------------------------------------------------------------------
    # Relationships
    # ------------------------------------------------------------------
    # Two independent FK relationships exist in this table:
    #   expert_id      → Farmer.id
    #   observation_id → Observation.id
    #
    # The `foreign_keys` parameter on the expert relationship is
    # required to disambiguate which FK identifies the expert,
    # since the table contains two foreign keys.
    #
    # No ORM-level cascade is configured — deletion semantics are handled
    # by the database's ON DELETE rules (CASCADE from observation,
    # SET NULL from farmer). This avoids introducing ORM-only cascading
    # behavior that diverges from the locked schema.

    # expert_validation → observation (N:1) via observation_id
    # DB constraint: ON DELETE CASCADE
    #
    # Multiple ExpertValidation records can reference the same observation
    # (validation history: rejected → corrected → confirmed). The reciprocal
    # relationship on Observation is a list, not a single object.
    observation: Mapped["Observation"] = relationship(
        "Observation",
        back_populates="expert_validations",
    )

    # expert_validation → farmer (N:1) via expert_id
    # DB constraint: ON DELETE SET NULL
    #
    # The `foreign_keys` specification is required because this table
    # has two FK columns and SQLAlchemy needs to know which one
    # identifies the expert for this relationship.
    expert: Mapped[Optional["Farmer"]] = relationship(
        "Farmer",
        foreign_keys=[expert_id],
        back_populates="expert_validations",
    )