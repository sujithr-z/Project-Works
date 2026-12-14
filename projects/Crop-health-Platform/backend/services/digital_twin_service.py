# backend/services/digital_twin_service.py

"""
Digital Twin service for the Crop Health Surveillance Platform.

This service provides a data-driven digital representation of field/crop-health state,
assembled from observations, weather data, and spatial information. It serves as the
backend application-layer interface to the Digital Twin subsystem.

Responsibilities:
- Retrieve and assemble field state from canonical database tables
- Expose deterministic JSON-serializable digital twin representations
- Provide temporal history for monitoring and analysis

This service does NOT:
- Run AI inference or calculate disease risk
- Perform spatial clustering or hotspot detection
- Generate advisories or send notifications
- Render 3D graphics or implement visualization
- Write to any database tables (read-only)
- Create or manage database sessions
"""

from datetime import datetime, timedelta, timezone
from typing import Optional
from uuid import UUID

from geoalchemy2.functions import ST_AsGeoJSON
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.models.field import Field
from backend.models.observation import Observation
from backend.models.weather_observation import WeatherObservation


# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------

class DigitalTwinServiceError(Exception):
    """Base exception for digital twin service failures."""
    pass


class FieldNotFoundError(DigitalTwinServiceError):
    """The requested field does not exist."""
    pass


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _extract_geometry_as_geojson(session: Session, geometry_column, srid: int = 4326) -> Optional[dict]:
    """
    Extract a PostGIS geometry column as GeoJSON dict.
    
    Returns None if the geometry is NULL.
    """
    if geometry_column is None:
        return None
    
    try:
        # Use ST_AsGeoJSON to convert PostGIS geometry to GeoJSON string
        geojson_str = session.execute(
            select(func.ST_AsGeoJSON(geometry_column, 15, 0))
        ).scalar()
        
        if geojson_str:
            import json
            return json.loads(geojson_str)
    except Exception:
        # If conversion fails, return None
        pass
    
    return None


def _get_latest_observation(session: Session, field_id: UUID) -> Optional[dict]:
    """
    Retrieve the most recent observation for a field.
    
    Returns a dict with observation data or None if no observations exist.
    """
    query = (
        select(Observation)
        .where(Observation.field_id == field_id)
        .order_by(Observation.submitted_at.desc())
        .limit(1)
    )
    
    obs = session.execute(query).scalar_one_or_none()
    
    if obs is None:
        return None
    
    # Extract location as GeoJSON
    location_geojson = None
    if obs.location is not None:
        try:
            coords = session.execute(
                select(
                    func.ST_X(Observation.location),
                    func.ST_Y(Observation.location),
                ).where(Observation.id == obs.id)
            ).one()
            location_geojson = {
                "type": "Point",
                "coordinates": [float(coords[0]), float(coords[1])],
            }
        except Exception:
            location_geojson = None
    
    return {
        "id": str(obs.id),
        "crop": obs.crop,
        "diagnosis": obs.diagnosis,
        "confidence": obs.confidence,
        "severity": obs.severity,
        "expert_status": obs.expert_status,
        "submitted_at": obs.submitted_at.isoformat() if obs.submitted_at else None,
        "location": location_geojson,
    }


def _get_latest_weather(session: Session, field_id: UUID) -> Optional[dict]:
    """
    Retrieve the most recent weather observation for a field.
    
    Returns a dict with weather data or None if no weather records exist.
    """
    query = (
        select(WeatherObservation)
        .where(WeatherObservation.field_id == field_id)
        .order_by(WeatherObservation.observed_at.desc())
        .limit(1)
    )
    
    weather = session.execute(query).scalar_one_or_none()
    
    if weather is None:
        return None
    
    return {
        "observed_at": weather.observed_at.isoformat() if weather.observed_at else None,
        "temperature_c": weather.temperature_c,
        "relative_humidity": weather.relative_humidity,
        "rainfall_mm": weather.rainfall_mm,
        "wind_speed_mps": weather.wind_speed_mps,
        "leaf_wetness": weather.leaf_wetness,
    }


def _get_active_diseases(session: Session, field_id: UUID) -> list[dict]:
    """
    Aggregate disease state from observation history.
    
    Returns a list of disease summaries with counts and latest metrics.
    This is state representation, NOT risk calculation.
    """
    # Query all observations with a diagnosis for this field
    query = (
        select(
            Observation.diagnosis,
            func.count(Observation.id).label("observation_count"),
            func.max(Observation.confidence).label("latest_confidence"),
            func.max(Observation.severity).label("latest_severity"),
            func.max(Observation.submitted_at).label("last_observed_at"),
        )
        .where(
            Observation.field_id == field_id,
            Observation.diagnosis.isnot(None),
        )
        .group_by(Observation.diagnosis)
    )
    
    results = session.execute(query).all()
    
    active_diseases = []
    for row in results:
        active_diseases.append({
            "diagnosis": row.diagnosis,
            "observation_count": row.observation_count,
            "latest_confidence": float(row.latest_confidence) if row.latest_confidence is not None else None,
            "latest_severity": row.latest_severity,
            "last_observed_at": row.last_observed_at.isoformat() if row.last_observed_at else None,
        })
    
    return active_diseases


def _get_observation_history_stats(session: Session, field_id: UUID) -> dict:
    """
    Calculate observation history statistics for the field.
    """
    query = (
        select(
            func.count(Observation.id).label("observation_count"),
            func.min(Observation.submitted_at).label("first_observed_at"),
            func.max(Observation.submitted_at).label("last_observed_at"),
        )
        .where(Observation.field_id == field_id)
    )
    
    stats = session.execute(query).one()
    
    return {
        "observation_count": stats.observation_count or 0,
        "first_observed_at": stats.first_observed_at.isoformat() if stats.first_observed_at else None,
        "last_observed_at": stats.last_observed_at.isoformat() if stats.last_observed_at else None,
    }


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def get_field_twin(
    session: Session,
    *,
    field_id: UUID,
) -> dict:
    """
    Retrieve the current digital twin state for a field.
    
    This represents the virtual state of the physical field, including:
    - Field metadata and spatial representation
    - Latest observation state
    - Latest weather context
    - Active disease summary (observed, not risk-calculated)
    - Historical observation statistics
    
    Args:
        session: Injected SQLAlchemy session.
        field_id: UUID of the field to retrieve.
    
    Returns:
        dict: Digital twin state representation.
    
    Raises:
        FieldNotFoundError: If the field does not exist.
    """
    # 1. Load field
    field = session.get(Field, field_id)
    if field is None:
        raise FieldNotFoundError(f"Field {field_id} not found")
    
    # 2. Extract spatial representation as GeoJSON
    location_geojson = None
    if field.location is not None:
        try:
            coords = session.execute(
                select(
                    func.ST_X(Field.location),
                    func.ST_Y(Field.location),
                ).where(Field.id == field_id)
            ).one()
            location_geojson = {
                "type": "Point",
                "coordinates": [float(coords[0]), float(coords[1])],
            }
        except Exception:
            location_geojson = None
    
    boundary_geojson = None
    if field.boundary is not None:
        try:
            geojson_str = session.execute(
                select(func.ST_AsGeoJSON(Field.boundary, 15, 0))
                .where(Field.id == field_id)
            ).scalar()
            if geojson_str:
                import json
                boundary_geojson = json.loads(geojson_str)
        except Exception:
            boundary_geojson = None
    
    # 3. Get current state components
    latest_observation = _get_latest_observation(session, field_id)
    latest_weather = _get_latest_weather(session, field_id)
    active_diseases = _get_active_diseases(session, field_id)
    
    # 4. Get history statistics
    history_stats = _get_observation_history_stats(session, field_id)
    
    # 5. Determine updated_at (use latest observation or weather timestamp)
    updated_at = None
    if latest_observation and latest_observation.get("submitted_at"):
        updated_at = latest_observation["submitted_at"]
    elif latest_weather and latest_weather.get("observed_at"):
        updated_at = latest_weather["observed_at"]
    
    # 6. Assemble digital twin state
    return {
        "field_id": str(field.id),
        "crop": field.crop_name,
        "location": location_geojson,
        "boundary": boundary_geojson,
        "current_state": {
            "latest_observation": latest_observation,
            "latest_weather": latest_weather,
            "active_diseases": active_diseases,
        },
        "history": history_stats,
        "updated_at": updated_at,
    }


def get_field_twin_history(
    session: Session,
    *,
    field_id: UUID,
    since: Optional[datetime] = None,
    until: Optional[datetime] = None,
) -> dict:
    """
    Retrieve the temporal history of a field's digital twin state.
    
    Returns observations and weather data within the specified time range.
    If no time range is provided, defaults to the previous 30 days.
    
    Args:
        session: Injected SQLAlchemy session.
        field_id: UUID of the field to retrieve.
        since: Start of time range (inclusive). Defaults to 30 days ago.
        until: End of time range (exclusive). Defaults to now.
    
    Returns:
        dict: Temporal history with observations and weather data.
    
    Raises:
        FieldNotFoundError: If the field does not exist.
    """
    # 1. Verify field exists
    field = session.get(Field, field_id)
    if field is None:
        raise FieldNotFoundError(f"Field {field_id} not found")
    
    # 2. Set default time range if not provided
    now = datetime.now(timezone.utc)
    if until is None:
        until = now
    if since is None:
        since = now - timedelta(days=30)
    
    # 3. Query observations in time range
    obs_query = (
        select(Observation)
        .where(
            Observation.field_id == field_id,
            Observation.submitted_at >= since,
            Observation.submitted_at < until,
        )
        .order_by(Observation.submitted_at.asc())
    )
    
    observations = session.execute(obs_query).scalars().all()
    
    obs_list = []
    for obs in observations:
        # Extract location as GeoJSON
        location_geojson = None
        if obs.location is not None:
            try:
                coords = session.execute(
                    select(
                        func.ST_X(Observation.location),
                        func.ST_Y(Observation.location),
                    ).where(Observation.id == obs.id)
                ).one()
                location_geojson = {
                    "type": "Point",
                    "coordinates": [float(coords[0]), float(coords[1])],
                }
            except Exception:
                location_geojson = None
        
        obs_list.append({
            "observation_id": str(obs.id),
            "diagnosis": obs.diagnosis,
            "confidence": obs.confidence,
            "severity": obs.severity,
            "submitted_at": obs.submitted_at.isoformat() if obs.submitted_at else None,
            "location": location_geojson,
        })
    
    # 4. Query weather observations in time range
    weather_query = (
        select(WeatherObservation)
        .where(
            WeatherObservation.field_id == field_id,
            WeatherObservation.observed_at >= since,
            WeatherObservation.observed_at < until,
        )
        .order_by(WeatherObservation.observed_at.asc())
    )
    
    weather_records = session.execute(weather_query).scalars().all()
    
    weather_list = []
    for weather in weather_records:
        weather_list.append({
            "observed_at": weather.observed_at.isoformat() if weather.observed_at else None,
            "temperature_c": weather.temperature_c,
            "relative_humidity": weather.relative_humidity,
            "rainfall_mm": weather.rainfall_mm,
            "wind_speed_mps": weather.wind_speed_mps,
            "leaf_wetness": weather.leaf_wetness,
        })
    
    # 5. Assemble history response
    return {
        "field_id": str(field.id),
        "from": since.isoformat(),
        "until": until.isoformat(),
        "observations": obs_list,
        "weather": weather_list,
    }