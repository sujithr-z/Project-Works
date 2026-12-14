# backend/services/report_service.py

"""
Report service layer for field-level reporting projections.

This service aggregates existing operational data (field, observation,
weather_observation, priority_event, expert_validation) into read-only
report projections. It does NOT:
- Recalculate risk scores (uses persisted values only)
- Run GIS/PostGIS operations beyond basic geometry extraction
- Detect hotspots or trigger surveillance events
- Perform weather ingestion or processing
- Generate advisories or dispatch notifications
- Mutate any operational state

Reports are computational responses, not persistent entities.
"""

from datetime import datetime, timedelta, timezone
from typing import Optional
from uuid import UUID

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from backend.models.expert_validation import ExpertValidation
from backend.models.field import Field
from backend.models.observation import Observation
from backend.models.priority_event import PriorityEvent
from backend.models.weather_observation import WeatherObservation


class FieldNotFoundError(Exception):
    """Raised when the requested field does not exist."""
    pass


class UnauthorizedReportAccessError(Exception):
    """Raised when the caller is not authorized to access the field's report."""
    pass


class InvalidReportRangeError(Exception):
    """Raised when the requested time range is invalid."""
    pass


# Maximum report time range: 1 year
_MAX_REPORT_DAYS = 365


def get_field_report(
    session: Session,
    *,
    field_id: UUID,
    farmer_id: UUID,
    start: Optional[datetime] = None,
    end: Optional[datetime] = None,
) -> dict:
    """
    Generate a field health/surveillance report for the specified time range.

    Args:
        session: Database session
        field_id: UUID of the field to report on
        farmer_id: UUID of the authenticated farmer (for authorization)
        start: Start of report period (inclusive). Defaults to 30 days ago.
        end: End of report period (exclusive). Defaults to now.

    Returns:
        dict: Field report data matching FieldReportResponse schema

    Raises:
        FieldNotFoundError: If the field does not exist
        UnauthorizedReportAccessError: If the farmer does not own the field
        InvalidReportRangeError: If the time range is invalid
    """
    # 1. Validate time range
    now = datetime.now(timezone.utc)
    if end is None:
        end = now
    if start is None:
        start = now - timedelta(days=30)

    # Ensure timezone awareness
    if start.tzinfo is None:
        start = start.replace(tzinfo=timezone.utc)
    if end.tzinfo is None:
        end = end.replace(tzinfo=timezone.utc)

    if start >= end:
        raise InvalidReportRangeError(
            f"start ({start.isoformat()}) must be before end ({end.isoformat()})"
        )

    if (end - start).days > _MAX_REPORT_DAYS:
        raise InvalidReportRangeError(
            f"Report time range exceeds maximum of {_MAX_REPORT_DAYS} days"
        )

    # 2. Verify field exists and belongs to farmer
    field = session.get(Field, field_id)
    if field is None:
        raise FieldNotFoundError(f"Field {field_id} not found")

    if field.farmer_id != farmer_id:
        raise UnauthorizedReportAccessError(
            f"Field {field_id} is not accessible to farmer {farmer_id}"
        )

    # 3. Extract field location as GeoJSON
    field_location = _extract_point_geojson(session, field.location)
    field_boundary = _extract_polygon_geojson(session, field.boundary)

    # 4. Aggregate observations within the time range
    observation_summary = _aggregate_observations(session, field_id, start, end)

    # 5. Aggregate weather observations within the time range
    weather_summary = _aggregate_weather(session, field_id, start, end)

    # 6. Aggregate priority events within the time range
    priority_event_summary = _aggregate_priority_events(
        session, field_id, start, end
    )

    # 7. Aggregate expert validations within the time range
    expert_validation_summary = _aggregate_expert_validations(
        session, field_id, start, end
    )

    # 8. Assemble the report
    return {
        "field_id": field.id,
        "field_name": field.name,
        "crop": field.crop_name,
        "location": field_location,
        "boundary": field_boundary,
        "period": {
            "start": start,
            "end": end,
        },
        "observation_summary": observation_summary,
        "weather_summary": weather_summary,
        "priority_event_summary": priority_event_summary,
        "expert_validation_summary": expert_validation_summary,
        "generated_at": now,
    }


def _extract_point_geojson(session: Session, geometry) -> Optional[dict]:
    """Extract a PostGIS Point geometry as a GeoJSON dict."""
    if geometry is None:
        return None
    try:
        coords = session.execute(
            select(
                func.ST_X(Field.location),
                func.ST_Y(Field.location),
            )
        ).one()
        return {
            "type": "Point",
            "coordinates": [float(coords[0]), float(coords[1])],
        }
    except Exception:
        return None


def _extract_polygon_geojson(session: Session, geometry) -> Optional[dict]:
    """Extract a PostGIS Polygon geometry as a GeoJSON dict."""
    if geometry is None:
        return None
    try:
        geojson_str = session.execute(
            select(func.ST_AsGeoJSON(Field.boundary, 15, 0))
        ).scalar()
        if geojson_str:
            import json
            return json.loads(geojson_str)
    except Exception:
        return None
    return None


def _aggregate_observations(
    session: Session,
    field_id: UUID,
    start: datetime,
    end: datetime,
) -> dict:
    """Aggregate observation statistics for the field within the time range."""
    # Total count
    total_query = (
        select(func.count(Observation.id))
        .where(
            Observation.field_id == field_id,
            Observation.submitted_at >= start,
            Observation.submitted_at < end,
        )
    )
    total_count = session.execute(total_query).scalar() or 0

    # Validated vs pending count (based on expert_status)
    status_query = (
        select(
            Observation.expert_status,
            func.count(Observation.id),
        )
        .where(
            Observation.field_id == field_id,
            Observation.submitted_at >= start,
            Observation.submitted_at < end,
        )
        .group_by(Observation.expert_status)
    )
    status_counts = dict(session.execute(status_query).all())
    validated_count = status_counts.get("validated", 0)
    pending_count = total_count - validated_count

    # Diagnosis distribution
    diagnosis_query = (
        select(
            Observation.diagnosis,
            func.count(Observation.id).label("count"),
        )
        .where(
            Observation.field_id == field_id,
            Observation.submitted_at >= start,
            Observation.submitted_at < end,
        )
        .group_by(Observation.diagnosis)
        .order_by(func.count(Observation.id).desc())
    )
    diagnosis_distribution = [
        {"diagnosis": row.diagnosis, "count": row.count}
        for row in session.execute(diagnosis_query).all()
    ]

    # Severity distribution
    severity_query = (
        select(
            Observation.severity,
            func.count(Observation.id).label("count"),
        )
        .where(
            Observation.field_id == field_id,
            Observation.submitted_at >= start,
            Observation.submitted_at < end,
            Observation.severity.isnot(None),
        )
        .group_by(Observation.severity)
        .order_by(func.count(Observation.id).desc())
    )
    severity_distribution = [
        {"severity": row.severity, "count": row.count}
        for row in session.execute(severity_query).all()
    ]

    return {
        "total_count": total_count,
        "validated_count": validated_count,
        "pending_count": pending_count,
        "diagnosis_distribution": diagnosis_distribution,
        "severity_distribution": severity_distribution,
    }


def _aggregate_weather(
    session: Session,
    field_id: UUID,
    start: datetime,
    end: datetime,
) -> dict:
    """Aggregate weather observation statistics for the field within the time range."""
    # Total count
    count_query = (
        select(func.count(WeatherObservation.id))
        .where(
            WeatherObservation.field_id == field_id,
            WeatherObservation.observed_at >= start,
            WeatherObservation.observed_at < end,
        )
    )
    observation_count = session.execute(count_query).scalar() or 0

    # Latest weather observation
    latest_query = (
        select(WeatherObservation)
        .where(
            WeatherObservation.field_id == field_id,
            WeatherObservation.observed_at >= start,
            WeatherObservation.observed_at < end,
        )
        .order_by(WeatherObservation.observed_at.desc())
        .limit(1)
    )
    latest = session.execute(latest_query).scalar_one_or_none()

    return {
        "observation_count": observation_count,
        "latest_observed_at": latest.observed_at if latest else None,
        "latest_temperature_c": latest.temperature_c if latest else None,
        "latest_relative_humidity": latest.relative_humidity if latest else None,
        "latest_rainfall_mm": latest.rainfall_mm if latest else None,
        "latest_wind_speed_mps": latest.wind_speed_mps if latest else None,
        "latest_leaf_wetness": latest.leaf_wetness if latest else None,
    }


def _aggregate_priority_events(
    session: Session,
    field_id: UUID,
    start: datetime,
    end: datetime,
) -> dict:
    """
    Aggregate priority event statistics for the field within the time range.

    Priority events are linked to observations, so we join through observation.field_id.
    """
    base_filter = (
        PriorityEvent.observation_id == Observation.id,
        Observation.field_id == field_id,
        PriorityEvent.detected_at >= start,
        PriorityEvent.detected_at < end,
    )

    # Total count
    total_query = (
        select(func.count(PriorityEvent.id))
        .join(Observation, PriorityEvent.observation_id == Observation.id)
        .where(
            Observation.field_id == field_id,
            PriorityEvent.detected_at >= start,
            PriorityEvent.detected_at < end,
        )
    )
    total_count = session.execute(total_query).scalar() or 0

    # Status distribution
    status_query = (
        select(
            PriorityEvent.status,
            func.count(PriorityEvent.id),
        )
        .join(Observation, PriorityEvent.observation_id == Observation.id)
        .where(
            Observation.field_id == field_id,
            PriorityEvent.detected_at >= start,
            PriorityEvent.detected_at < end,
        )
        .group_by(PriorityEvent.status)
    )
    status_counts = dict(session.execute(status_query).all())
    active_count = status_counts.get("active", 0)
    resolved_count = status_counts.get("resolved", 0)
    dismissed_count = status_counts.get("dismissed", 0)

    # Highest risk score
    risk_query = (
        select(func.max(PriorityEvent.risk_score))
        .join(Observation, PriorityEvent.observation_id == Observation.id)
        .where(
            Observation.field_id == field_id,
            PriorityEvent.detected_at >= start,
            PriorityEvent.detected_at < end,
        )
    )
    highest_risk = session.execute(risk_query).scalar()

    return {
        "total_count": total_count,
        "active_count": active_count,
        "resolved_count": resolved_count,
        "dismissed_count": dismissed_count,
        "highest_risk_score": float(highest_risk) if highest_risk is not None else None,
    }


def _aggregate_expert_validations(
    session: Session,
    field_id: UUID,
    start: datetime,
    end: datetime,
) -> dict:
    """
    Aggregate expert validation statistics for the field within the time range.

    Expert validations are linked to observations, so we join through observation.field_id.
    """
    # Total count
    total_query = (
        select(func.count(ExpertValidation.id))
        .join(Observation, ExpertValidation.observation_id == Observation.id)
        .where(
            Observation.field_id == field_id,
            ExpertValidation.validated_at >= start,
            ExpertValidation.validated_at < end,
        )
    )
    total_count = session.execute(total_query).scalar() or 0

    # Status distribution
    status_query = (
        select(
            ExpertValidation.status,
            func.count(ExpertValidation.id),
        )
        .join(Observation, ExpertValidation.observation_id == Observation.id)
        .where(
            Observation.field_id == field_id,
            ExpertValidation.validated_at >= start,
            ExpertValidation.validated_at < end,
        )
        .group_by(ExpertValidation.status)
    )
    status_counts = dict(session.execute(status_query).all())

    return {
        "total_count": total_count,
        "validated_count": status_counts.get("validated", 0),
        "rejected_count": status_counts.get("rejected", 0),
        "retest_count": status_counts.get("retest", 0),
    }


def get_latest_reports(
    session: Session,
    farmer_id: UUID,
    limit: int = 5,
) -> list:
    """
    Get the latest surveillance reports for a farmer's fields.
    
    Returns recent observations, alerts, and validations across all of the
    farmer's fields to provide a quick dashboard view of surveillance activity.
    
    Args:
        session: Database session
        farmer_id: UUID of the authenticated farmer
        limit: Maximum number of recent items per category to return
    
    Returns:
        list: List of report dicts, one per field
    
    Raises:
        None (returns empty list if farmer has no fields)
    """
    from backend.models.farmer import Farmer
    
    # Verify farmer exists
    farmer = session.query(Farmer).filter(Farmer.id == farmer_id).first()
    if not farmer:
        raise ValueError(f"Farmer with id {farmer_id} not found")
    
    # Get all fields for this farmer
    fields = session.query(Field).filter(Field.farmer_id == farmer_id).all()
    
    reports = []
    for field in fields:
        # Get latest observations
        latest_obs = session.query(Observation).filter(
            Observation.field_id == field.id
        ).order_by(Observation.submitted_at.desc()).limit(limit).all()
        
        # Get latest alerts
        latest_alerts = session.query(PriorityEvent).order_by(PriorityEvent.detected_at.desc()).limit(limit).all()
        # Get latest weather
        latest_weather = session.query(WeatherObservation).filter(
            WeatherObservation.field_id == field.id
        ).order_by(WeatherObservation.observed_at.desc()).first()
        
        # Build latest observation dict
        latest_obs_dict = None
        if latest_obs:
            latest_obs_dict = {
                "id": str(latest_obs[0].id),
                "diagnosis": latest_obs[0].diagnosis,
                "confidence": latest_obs[0].confidence,
                "submitted_at": latest_obs[0].submitted_at.isoformat() if latest_obs[0].submitted_at else None,
            }
        
        # Build latest weather dict
        latest_weather_dict = None
        if latest_weather:
            latest_weather_dict = {
                "temperature": getattr(latest_weather, "temperature_c", None),
                "humidity": getattr(latest_weather, "relative_humidity", None),
                "recorded_at": latest_weather.observed_at.isoformat() if latest_weather.observed_at else None,
            }
        
        reports.append({
            "field_id": str(field.id),
            "field_name": field.name,
            "crop": field.crop_name or "Unknown",
            "observations_count": len(latest_obs),
            "latest_observation": latest_obs_dict,
            "latest_weather": latest_weather_dict,
        })
    
    return reports
