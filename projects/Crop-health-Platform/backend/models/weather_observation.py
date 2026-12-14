# backend/models/weather_observation.py

"""
Canonical SQLAlchemy ORM model for the `weather_observation` table.

This module is a pure persistence mapping — it mirrors the locked
`database/schema/schema.sql` definition of the `weather_observation` table
exactly. It contains no business logic, weather API calls, risk calculations,
spore-index computation, or fallback logic.

The weather_observation entity stores normalized meteorological measurements
associated with an agricultural field. It is raw weather data, NOT a
disease-risk model. Derived values (W_weather, spore_index, degree_days,
incubation progress) are computed by the weather-processing subsystem
and are not persisted here.

Canonical column vocabulary (must match schema.sql exactly):
    temperature_c       (°C)
    relative_humidity   (0–100 %)
    rainfall_mm         (millimetres)
    wind_speed_mps      (m/s)
    leaf_wetness        (Boolean snapshot)
    observed_at         (UTC timestamp)
    source              (provider identifier, e.g. "open_meteo", "kerala_baseline")

Unit normalization (e.g. km/h → m/s, Fahrenheit → Celsius) is the
responsibility of the ingestion layer (provider_client.py), NOT this model.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from geoalchemy2 import Geometry
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database.base import Base


class WeatherObservation(Base):
    """
    ORM representation of the `weather_observation` table.

    Columns, types, nullability, defaults, and constraints are taken
    verbatim from the canonical schema.sql CREATE TABLE weather_observation block.
    """

    __tablename__ = "weather_observation"

    # ------------------------------------------------------------------
    # Columns (mirror schema.sql exactly)
    # ------------------------------------------------------------------

    # id UUID PRIMARY KEY DEFAULT gen_random_uuid()
    id: Mapped[UUID] = mapped_column(
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )

    # field_id UUID NULLABLE
    # FK → field.id ON DELETE SET NULL
    #
    # Nullable: a weather observation may exist without a linked field
    # (e.g., regional weather snapshots not tied to a specific farm).
    # ON DELETE SET NULL preserves the weather record if the field is removed.
    field_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("field.id", ondelete="SET NULL"),
        nullable=True,
    )

    # location GEOMETRY(Point, 4326) NOT NULL
    # CHECK (ST_IsValid(location)) — enforced at DB level
    #
    # Represents the geographic location where the weather was measured.
    # WGS84 coordinates (longitude, latitude) in EPSG:4326.
    # No ORM-level CRS transformation — coordinate_mapper.py handles that.
    location = mapped_column(
        Geometry(geometry_type="POINT", srid=4326),
        nullable=False,
    )

    # observed_at TIMESTAMPTZ NOT NULL
    # No server default — the ingestion layer must supply the observation
    # timestamp (from provider or fallback baseline).
    observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    # temperature_c FLOAT NULLABLE
    # Temperature in degrees Celsius.
    temperature_c: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True,
    )

    # relative_humidity FLOAT NULLABLE
    # CHECK (relative_humidity IS NULL OR (relative_humidity >= 0 AND relative_humidity <= 100))
    # Relative humidity as a percentage (0–100).
    relative_humidity: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True,
    )

    # rainfall_mm FLOAT NULLABLE
    # CHECK (rainfall_mm IS NULL OR rainfall_mm >= 0)
    # Precipitation/rainfall in millimetres.
    rainfall_mm: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True,
    )

    # wind_speed_mps FLOAT NULLABLE
    # CHECK (wind_speed_mps IS NULL OR wind_speed_mps >= 0)
    # Wind speed in metres per second.
    wind_speed_mps: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True,
    )

    # leaf_wetness BOOLEAN NULLABLE
    # Boolean snapshot indicating whether leaf-wetness conditions are present.
    # This is NOT a duration — it's a point-in-time signal.
    leaf_wetness: Mapped[Optional[bool]] = mapped_column(
        Boolean,
        nullable=True,
    )

    # source VARCHAR(80) NOT NULL
    # Identifies the data provider (e.g., "open_meteo", "kerala_baseline").
    # Required for provenance tracking and debugging.
    source: Mapped[str] = mapped_column(
        String(80),
        nullable=False,
    )

    # created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("NOW()"),
    )

    # ------------------------------------------------------------------
    # Relationships
    # ------------------------------------------------------------------
    # Bidirectional relationships are exposed only where the canonical
    # schema defines a FK pointing to weather_observation's referenced tables.
    #
    # No ORM-level cascade is configured — deletion semantics are handled
    # by the database's ON DELETE rules (SET NULL for field). This avoids
    # introducing ORM-only cascading behavior that diverges from the locked schema.
    #
    # Note: there is NO observation_id FK on weather_observation in the locked
    # schema. Weather observations are linked to fields, not to individual
    # crop-health observations. If a weather record was captured in the context
    # of a specific observation, that relationship is established at the
    # application/service layer, not via a database FK.

    # weather_observation → field (N:1) via weather_observation.field_id
    # DB constraint: ON DELETE SET NULL
    field: Mapped[Optional["Field"]] = relationship(
        "Field",
        back_populates="weather_observations",
    )