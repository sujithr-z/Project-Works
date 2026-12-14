# backend/models/field.py

"""
Canonical SQLAlchemy ORM model for the `field` table.

This module is a pure persistence mapping — it mirrors the locked
`database/schema/schema.sql` definition of the `field` table exactly.
It contains no business logic, GIS calculations, advisory generation,
or notification orchestration.

The field entity is the agricultural unit used by surveillance, GIS,
and the Digital Twin subsystem. It is the spatial parent of observations:

    farmer → field → observation

There is NO direct farmer→observation relationship in the locked schema.
Observations belong to fields; fields belong to farmers.
"""

from datetime import date, datetime
from typing import List, Optional
from uuid import UUID

from geoalchemy2 import Geometry
from sqlalchemy import Date, DateTime, ForeignKey, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database.base import Base


class Field(Base):
    """
    ORM representation of the `field` table.

    Columns, types, nullability, defaults, and constraints are taken
    verbatim from the canonical schema.sql CREATE TABLE field block.
    """

    __tablename__ = "field"

    # ------------------------------------------------------------------
    # Columns (mirror schema.sql exactly)
    # ------------------------------------------------------------------

    # id UUID PRIMARY KEY DEFAULT gen_random_uuid()
    id: Mapped[UUID] = mapped_column(
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )

    # farmer_id UUID NOT NULL
    # FK → farmer.id ON DELETE CASCADE
    farmer_id: Mapped[UUID] = mapped_column(
        ForeignKey("farmer.id", ondelete="CASCADE"),
        nullable=False,
    )

    # name VARCHAR(120) NOT NULL
    name: Mapped[str] = mapped_column(
        String(120),
        nullable=False,
    )

    # location GEOMETRY(Point, 4326) NOT NULL
    # CHECK (ST_IsValid(location)) — enforced at DB level
    #
    # Represents the field's geographic position as a WGS84 point.
    # Coordinates are (longitude, latitude) in EPSG:4326.
    # No ORM-level CRS transformation — coordinate_mapper.py handles that.
    location = mapped_column(
        Geometry(geometry_type="POINT", srid=4326),
        nullable=False,
    )

    # boundary GEOMETRY(Polygon, 4326) NULLABLE
    # CHECK (boundary IS NULL OR ST_IsValid(boundary)) — enforced at DB level
    #
    # Represents the field's actual agricultural footprint as a WGS84 polygon.
    # Nullable to support progressive onboarding (field can have a location
    # without a precise boundary). Coordinates are (longitude, latitude).
    boundary = mapped_column(
        Geometry(geometry_type="POLYGON", srid=4326),
        nullable=True,
    )

    # crop_id VARCHAR(100) NULLABLE
    crop_id: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )

    # crop_name VARCHAR(120) NULLABLE
    crop_name: Mapped[Optional[str]] = mapped_column(
        String(120),
        nullable=True,
    )

    # variety VARCHAR(120) NULLABLE
    variety: Mapped[Optional[str]] = mapped_column(
        String(120),
        nullable=True,
    )

    # planting_date DATE NULLABLE
    planting_date: Mapped[Optional[date]] = mapped_column(
        Date,
        nullable=True,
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
    # schema defines a FK pointing to field.id.
    #
    # No ORM-level cascade is configured — deletion semantics are handled
    # by the database's ON DELETE rules (CASCADE for observations, SET NULL
    # for weather_observations). This avoids introducing ORM-only cascading
    # behavior that diverges from the locked schema.
    #
    # Default lazy loading is used — the service/query layer explicitly
    # chooses eager loading where needed to avoid N+1 queries or excessive
    # joins (especially important for digital_twin_service and GIS queries).

    # field → farmer (N:1) via field.farmer_id
    # DB constraint: ON DELETE CASCADE
    farmer: Mapped["Farmer"] = relationship(
        "Farmer",
        back_populates="fields",
    )

    # field → observation (1:N) via observation.field_id
    # DB constraint: ON DELETE CASCADE
    observations: Mapped[List["Observation"]] = relationship(
        "Observation",
        back_populates="field",
    )

    # field → weather_observation (1:N) via weather_observation.field_id
    # DB constraint: ON DELETE SET NULL
    weather_observations: Mapped[List["WeatherObservation"]] = relationship(
        "WeatherObservation",
        back_populates="field",
    )