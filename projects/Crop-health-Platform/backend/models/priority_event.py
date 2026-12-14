# backend/models/priority_event.py

"""
Canonical SQLAlchemy ORM model for the `priority_event` table.

This module is a pure persistence mapping — it mirrors the locked
`database/schema/schema.sql` definition of the `priority_event` table
exactly. It contains no business logic, clustering, risk calculation,
advisory generation, or notification dispatch.

The priority_event entity represents a detected surveillance event
(hotspot) produced by the GIS clustering + risk-engine pipeline.
It sits between hotspot_trigger.py (producer) and expert review /
alert dispatch (consumers).

Architectural position:
    Observation(s) → PostGIS clustering → Risk Engine → hotspot_trigger
                                                        ↓
                                                  PriorityEvent
                                                        ↓
                                          Expert validation / Alert dispatch

Key invariants (locked by schema.sql):
    - NO field_id: the event's field is reached via observation.field_id
    - NO created_at: detected_at is the canonical event-creation timestamp
    - NO diagnosis/advisory_text/notification_id: those live elsewhere
    - NO boundary polygon: only a Point location is stored
    - observation_id is the single anchor to the underlying evidence
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from geoalchemy2 import Geometry
from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database.base import Base


class PriorityEvent(Base):
    """
    ORM representation of the `priority_event` table.

    Columns, types, nullability, defaults, and constraints are taken
    verbatim from the canonical schema.sql CREATE TABLE priority_event block.
    """

    __tablename__ = "priority_event"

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
    # The single anchor observation for this priority event. A hotspot
    # cluster may contain multiple observations, but case_count records
    # the cluster size; observation_id identifies the representative
    # observation tied to this persisted event record.
    observation_id: Mapped[UUID] = mapped_column(
        ForeignKey("observation.id", ondelete="CASCADE"),
        nullable=False,
    )

    # event_type VARCHAR(40) NOT NULL
    # Classification of the surveillance event (e.g., "hotspot").
    # Set by the hotspot-trigger layer, not calculated by the ORM.
    event_type: Mapped[str] = mapped_column(
        String(40),
        nullable=False,
    )

    # risk_score FLOAT NOT NULL
    # CHECK (risk_score >= 0 AND risk_score <= 1)
    # Composite risk R = 0.35*S_spatial + 0.25*W_weather
    #                  + 0.20*C_confidence + 0.20*V_severity
    # Calculated by risk_engine.py; the model only persists the result.
    risk_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    # spatial_score FLOAT NULLABLE
    # CHECK (spatial_score IS NULL OR (spatial_score >= 0 AND spatial_score <= 1))
    # S_spatial component from risk_calculator.py. Nullable to allow
    # partial component population if upstream calculation is skipped.
    spatial_score: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True,
    )

    # weather_score FLOAT NULLABLE
    # CHECK (weather_score IS NULL OR (weather_score >= 0 AND weather_score <= 1))
    # W_weather component from spore_index.py.
    weather_score: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True,
    )

    # confidence_score FLOAT NULLABLE
    # CHECK (confidence_score IS NULL OR (confidence_score >= 0 AND confidence_score <= 1))
    # C_confidence component derived from observation confidence values.
    confidence_score: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True,
    )

    # severity_score FLOAT NULLABLE
    # CHECK (severity_score IS NULL OR (severity_score >= 0 AND severity_score <= 1))
    # V_severity component derived from observation severity tiers.
    severity_score: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True,
    )

    # case_count INTEGER NOT NULL DEFAULT 1
    # CHECK (case_count > 0)
    # Number of observations contributing to the hotspot cluster.
    case_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default=text("1"),
    )

    # radius_km DOUBLE PRECISION NULLABLE
    # CHECK (radius_km IS NULL OR radius_km > 0)
    # Spatial radius (in km) used by the hotspot detection rule.
    # Records the detection parameter for auditability (typically 15.0).
    radius_km: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True,
    )

    # window_days INTEGER NULLABLE
    # CHECK (window_days IS NULL OR window_days > 0)
    # Temporal window (in days) used by the hotspot detection rule.
    # Records the detection parameter for auditability (typically 7).
    window_days: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
    )

    # location GEOMETRY(Point, 4326) NOT NULL
    # CHECK (ST_IsValid(location))
    #
    # WGS84 Point representing the event's spatial anchor.
    # Coordinates are (longitude, latitude) in EPSG:4326.
    # No ORM-level CRS transformation — coordinate_mapper.py handles that.
    location = mapped_column(
        Geometry(geometry_type="POINT", srid=4326),
        nullable=False,
    )

    # status VARCHAR(32) NOT NULL DEFAULT 'active'
    # CHECK (status IN ('active', 'resolved', 'dismissed'))
    # Lifecycle: active → resolved | dismissed
    # State transitions are performed by the service/API layer, not the ORM.
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        server_default=text("'active'"),
    )

    # detected_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    # When the surveillance system detected/created this priority event.
    # This is the canonical event-creation timestamp (NOT created_at).
    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("NOW()"),
    )

    # resolved_at TIMESTAMPTZ NULLABLE
    # When the event transitioned to a terminal state (resolved/dismissed).
    # NULL while the event remains active.
    resolved_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # ------------------------------------------------------------------
    # Relationships
    # ------------------------------------------------------------------
    # Bidirectional relationships are exposed only where the canonical
    # schema defines a FK pointing to priority_event's referenced tables.
    #
    # No ORM-level cascade is configured — deletion semantics are handled
    # by the database's ON DELETE rules (CASCADE from observation). This
    # avoids introducing ORM-only cascading behavior that diverges from
    # the locked schema.
    #
    # No relationships to Farmer, Field, WeatherObservation, ExpertValidation,
    # or Notification — those are reachable indirectly through the observation
    # anchor. Adding them here would duplicate the relational path and risk
    # schema drift.

    # priority_event → observation (N:1) via priority_event.observation_id
    # DB constraint: ON DELETE CASCADE
    observation: Mapped["Observation"] = relationship(
        "Observation",
        back_populates="priority_events",
    )

    # priority_event → notifications (1:N)
    notifications: Mapped[list["Notification"]] = relationship(
        "Notification",
        back_populates="priority_event",
    )