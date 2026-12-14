# backend/services/weather_service.py

"""
Service layer for field-level weather operations.

Provides weather retrieval and history for fields with fallback to Kerala baseline.
"""

from datetime import datetime, timezone
from typing import List, Optional
from uuid import UUID, uuid4

from geoalchemy2.shape import from_shape, to_shape
from sqlalchemy import desc, select


def _get_default_point():
    """Lazily import shapely.geometry.Point on first use.

    Shapely is an optional GIS convenience dependency for fallback-point
    construction when a field/observation location is missing from the DB.
    By deferring import we keep the weather module importable for basic
    history-list operations even in environments without shapely wheels.
    """
    from shapely.geometry import Point as _Point
    return _Point(76.4721, 9.2712)
from sqlalchemy.orm import Session

from backend.models.field import Field
from backend.models.weather_observation import WeatherObservation
from backend.schemas.field import GeoJSONPoint
from backend.schemas.weather import WeatherObservationResponse
from weather.ingestion.kerala_baseline import get_kerala_baseline


class WeatherServiceError(Exception):
    """Base exception for weather service errors."""
    pass


class FieldNotFoundError(WeatherServiceError):
    """Raised when the specified field does not exist."""
    pass


def get_field_weather(db: Session, field_id: UUID) -> WeatherObservationResponse:
    """
    Get the latest weather observation for a field, falling back to Kerala baseline
    if no active record exists.
    """
    field = db.get(Field, field_id)
    if not field:
        raise FieldNotFoundError(f"Field {field_id} not found.")

    # Query latest recorded observation for this field
    stmt = (
        select(WeatherObservation)
        .where(WeatherObservation.field_id == field_id)
        .order_by(desc(WeatherObservation.observed_at))
        .limit(1)
    )
    obs = db.scalars(stmt).first()

    if obs:
        # Convert shapely / GeoAlchemy point to GeoJSONPoint
        if hasattr(obs.location, "data"):
            pt = to_shape(obs.location)
            loc = GeoJSONPoint(coordinates=[pt.x, pt.y])
        else:
            loc = GeoJSONPoint(coordinates=[76.4721, 9.2712])

        return WeatherObservationResponse(
            id=obs.id,
            field_id=obs.field_id,
            location=loc,
            observed_at=obs.observed_at,
            temperature_c=obs.temperature_c,
            relative_humidity=obs.relative_humidity,
            rainfall_mm=obs.rainfall_mm,
            wind_speed_mps=obs.wind_speed_mps,
            leaf_wetness=obs.leaf_wetness,
            source=obs.source,
            created_at=obs.created_at,
        )

    # Fallback to Kerala baseline for the field location
    pt = to_shape(field.location) if hasattr(field.location, "data") else _get_default_point()
    baseline = get_kerala_baseline()

    return WeatherObservationResponse(
        id=uuid4(),
        field_id=field_id,
        location=GeoJSONPoint(coordinates=[pt.x, pt.y]),
        observed_at=datetime.now(timezone.utc),
        temperature_c=baseline.get("temperature_c", 28.5),
        relative_humidity=baseline.get("relative_humidity", 85.0),
        rainfall_mm=baseline.get("rainfall_mm", 0.0),
        wind_speed_mps=baseline.get("wind_speed_mps", 2.5),
        leaf_wetness=baseline.get("leaf_wetness", False),
        source="kerala_baseline_fallback",
        created_at=datetime.now(timezone.utc),
    )


def get_field_weather_history(
    db: Session,
    field_id: UUID,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    limit: int = 50,
) -> List[WeatherObservationResponse]:
    """Get chronological weather history for a field."""
    field = db.get(Field, field_id)
    if not field:
        raise FieldNotFoundError(f"Field {field_id} not found.")

    stmt = select(WeatherObservation).where(WeatherObservation.field_id == field_id)
    if start_time:
        stmt = stmt.where(WeatherObservation.observed_at >= start_time)
    if end_time:
        stmt = stmt.where(WeatherObservation.observed_at <= end_time)
    stmt = stmt.order_by(desc(WeatherObservation.observed_at)).limit(limit)

    results = db.scalars(stmt).all()
    responses = []
    for obs in results:
        pt = to_shape(obs.location) if hasattr(obs.location, "data") else _get_default_point()
        responses.append(
            WeatherObservationResponse(
                id=obs.id,
                field_id=obs.field_id,
                location=GeoJSONPoint(coordinates=[pt.x, pt.y]),
                observed_at=obs.observed_at,
                temperature_c=obs.temperature_c,
                relative_humidity=obs.relative_humidity,
                rainfall_mm=obs.rainfall_mm,
                wind_speed_mps=obs.wind_speed_mps,
                leaf_wetness=obs.leaf_wetness,
                source=obs.source,
                created_at=obs.created_at,
            )
        )
    return responses
