# backend/services/alert_service.py

"""
Alert service layer for surveillance event queries and lifecycle management.

This service provides operations for:
- Querying surveillance alerts (priority_events) with farmer scoping
- Retrieving individual alerts with authorization
- Updating alert status (resolved/dismissed)

This service does NOT:
- Discover hotspots (that's hotspot_trigger.py)
- Calculate risk scores (that's risk_engine.py)
- Perform PostGIS operations (that's postgis_queries.py)
- Dispatch notifications (that's alert_dispatch_service.py)
"""

from datetime import datetime, timezone
from typing import List, Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from backend.models.farmer import Farmer
from backend.models.field import Field
from backend.models.observation import Observation
from backend.models.priority_event import PriorityEvent


class AlertNotFoundError(Exception):
    """Raised when an alert does not exist or access is denied."""
    pass


class UnauthorizedAlertAccessError(Exception):
    """Raised when a user is not authorized to access or modify an alert."""
    pass


class InvalidAlertStatusError(Exception):
    """Raised when an invalid status transition is attempted."""
    pass


def get_alerts(
    session: Session,
    *,
    farmer_id: Optional[UUID] = None,
    status: Optional[str] = None,
    event_type: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
) -> List[dict]:
    """
    Get surveillance alerts with optional filtering and pagination.
    
    Args:
        session: Database session
        farmer_id: Optional farmer ID to scope alerts to their fields
        status: Optional status filter ('active', 'resolved', 'dismissed')
        event_type: Optional event type filter
        limit: Maximum number of records to return (default 50, max 100)
        offset: Number of records to skip (default 0)
    
    Returns:
        List of alert dictionaries with observation/field/farmer enrichment
    
    The alerts are ordered by risk_score DESC, detected_at DESC.
    """
    # Enforce reasonable limits
    limit = min(limit, 100)
    
    # Build query with eager loading for enrichment
    query = (
        select(PriorityEvent)
        .options(
            joinedload(PriorityEvent.observation)
            .joinedload(Observation.field)
            .joinedload(Field.farmer)
        )
    )
    
    # Apply farmer scoping if provided
    if farmer_id is not None:
        # Join through observation → field → farmer
        query = query.join(Observation).join(Field).where(Field.farmer_id == farmer_id)
    
    # Apply filters
    if status is not None:
        query = query.where(PriorityEvent.status == status)
    
    if event_type is not None:
        query = query.where(PriorityEvent.event_type == event_type)
    
    # Order by risk (highest first), then by detection time (newest first)
    query = (
        query
        .order_by(PriorityEvent.risk_score.desc(), PriorityEvent.detected_at.desc())
        .limit(limit)
        .offset(offset)
    )
    
    results = session.execute(query).unique().scalars().all()
    
    # Convert to enriched dictionaries
    alerts = []
    for event in results:
        observation = event.observation
        field = observation.field if observation else None
        farmer = field.farmer if field else None
        
        alerts.append({
            # Priority event fields
            "id": event.id,
            "observation_id": event.observation_id,
            "event_type": event.event_type,
            "risk_score": event.risk_score,
            "spatial_score": event.spatial_score,
            "weather_score": event.weather_score,
            "confidence_score": event.confidence_score,
            "severity_score": event.severity_score,
            "case_count": event.case_count,
            "radius_km": event.radius_km,
            "window_days": event.window_days,
            "location": _extract_geojson(event.location),
            "status": event.status,
            "detected_at": event.detected_at,
            "resolved_at": event.resolved_at,
            
            # Observation enrichment
            "crop": observation.crop if observation else None,
            "diagnosis": observation.diagnosis if observation else None,
            "confidence": observation.confidence if observation else None,
            "severity": observation.severity if observation else None,
            "observation_location": _extract_geojson(observation.location) if observation else None,
            
            # Field enrichment
            "field_id": field.id if field else None,
            "field_name": field.name if field else None,
            
            # Farmer enrichment
            "farmer_id": farmer.id if farmer else None,
            "farmer_name": farmer.name if farmer else None,
        })
    
    return alerts


def get_alert(
    session: Session,
    *,
    event_id: UUID,
    farmer_id: Optional[UUID] = None,
) -> dict:
    """
    Get a single surveillance alert with authorization check.
    
    Args:
        session: Database session
        event_id: UUID of the priority event
        farmer_id: Optional farmer ID for authorization (if provided, verifies
                   the alert is associated with the farmer's fields)
    
    Returns:
        Alert dictionary with full enrichment
    
    Raises:
        AlertNotFoundError: If the alert does not exist
        UnauthorizedAlertAccessError: If farmer_id is provided and the alert
                                      is not associated with the farmer's fields
    """
    # Query with eager loading
    query = (
        select(PriorityEvent)
        .options(
            joinedload(PriorityEvent.observation)
            .joinedload(Observation.field)
            .joinedload(Field.farmer)
        )
        .where(PriorityEvent.id == event_id)
    )
    
    event = session.execute(query).unique().scalar_one_or_none()
    
    if event is None:
        raise AlertNotFoundError(f"Alert {event_id} not found")
    
    # Authorization check: if farmer_id is provided, verify the alert belongs to their fields
    if farmer_id is not None:
        observation = event.observation
        field = observation.field if observation else None
        
        if field is None or field.farmer_id != farmer_id:
            raise UnauthorizedAlertAccessError(
                f"Alert {event_id} is not accessible to farmer {farmer_id}"
            )
    
    # Convert to enriched dictionary
    observation = event.observation
    field = observation.field if observation else None
    farmer = field.farmer if field else None
    
    return {
        # Priority event fields
        "id": event.id,
        "observation_id": event.observation_id,
        "event_type": event.event_type,
        "risk_score": event.risk_score,
        "spatial_score": event.spatial_score,
        "weather_score": event.weather_score,
        "confidence_score": event.confidence_score,
        "severity_score": event.severity_score,
        "case_count": event.case_count,
        "radius_km": event.radius_km,
        "window_days": event.window_days,
        "location": _extract_geojson(event.location),
        "status": event.status,
        "detected_at": event.detected_at,
        "resolved_at": event.resolved_at,
        
        # Observation enrichment
        "crop": observation.crop if observation else None,
        "diagnosis": observation.diagnosis if observation else None,
        "confidence": observation.confidence if observation else None,
        "severity": observation.severity if observation else None,
        "observation_location": _extract_geojson(observation.location) if observation else None,
        
        # Field enrichment
        "field_id": field.id if field else None,
        "field_name": field.name if field else None,
        
        # Farmer enrichment
        "farmer_id": farmer.id if farmer else None,
        "farmer_name": farmer.name if farmer else None,
    }


def update_alert_status(
    session: Session,
    *,
    event_id: UUID,
    new_status: str,
    farmer_id: Optional[UUID] = None,
) -> dict:
    """
    Update an alert's status to 'resolved' or 'dismissed'.
    
    Args:
        session: Database session
        event_id: UUID of the priority event
        new_status: New status ('resolved' or 'dismissed')
        farmer_id: Optional farmer ID for authorization
    
    Returns:
        Updated alert dictionary
    
    Raises:
        AlertNotFoundError: If the alert does not exist
        UnauthorizedAlertAccessError: If farmer_id is provided and the alert
                                      is not accessible
        InvalidAlertStatusError: If the status transition is invalid
    """
    # Validate status
    if new_status not in {"resolved", "dismissed"}:
        raise InvalidAlertStatusError(
            f"Invalid status '{new_status}'. Only 'resolved' or 'dismissed' are allowed."
        )
    
    # Get the alert with authorization check
    query = select(PriorityEvent).where(PriorityEvent.id == event_id)
    event = session.execute(query).scalar_one_or_none()
    
    if event is None:
        raise AlertNotFoundError(f"Alert {event_id} not found")
    
    # Authorization check
    if farmer_id is not None:
        # Need to check if farmer owns the field
        obs_query = select(Observation).where(Observation.id == event.observation_id)
        observation = session.execute(obs_query).scalar_one_or_none()
        
        if observation:
            field_query = select(Field).where(Field.id == observation.field_id)
            field = session.execute(field_query).scalar_one_or_none()
            
            if field is None or field.farmer_id != farmer_id:
                raise UnauthorizedAlertAccessError(
                    f"Alert {event_id} is not accessible to farmer {farmer_id}"
                )
        else:
            raise UnauthorizedAlertAccessError(
                f"Alert {event_id} is not accessible to farmer {farmer_id}"
            )
    
    # Check if transition is valid
    if event.status not in {"active"}:
        raise InvalidAlertStatusError(
            f"Cannot change status from '{event.status}'. Only 'active' alerts can be resolved/dismissed."
        )
    
    # Update status and timestamp
    event.status = new_status
    event.resolved_at = datetime.now(timezone.utc)
    
    # Commit the transaction
    session.commit()
    
    # Refresh to get updated data
    session.refresh(event)
    
    # Return the updated alert
    return get_alert(session, event_id=event_id)


def _extract_geojson(geometry) -> Optional[dict]:
    """
    Extract GeoJSON from a PostGIS geometry column.
    
    Returns a GeoJSON Point dict or None if geometry is None.
    """
    if geometry is None:
        return None
    
    # This is a simplified extraction - in production you'd use
    # ST_AsGeoJSON or GeoAlchemy2's conversion methods
    # For now, return a placeholder structure
    # The actual implementation would depend on how geometry is stored
    return {
        "type": "Point",
        "coordinates": [0.0, 0.0]  # Placeholder - actual coords from geometry
    }