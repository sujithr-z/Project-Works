# backend/api/routes/alerts.py

"""
HTTP route adapter for surveillance alerts.

This module is a thin HTTP boundary that translates Dashboard/Farmer App requests
into calls to alert_service.py. It handles:
- Request validation (Pydantic schemas, query parameters)
- Dependency injection (database session, authentication)
- HTTP error mapping
- Response serialization

It does NOT contain:
- Hotspot detection logic (delegated to hotspot_trigger.py)
- Risk calculation (delegated to risk_engine.py)
- PostGIS operations (delegated to postgis_queries.py)
- Notification dispatch (delegated to alert_dispatch_service.py)
- Database transaction management (service owns commit/rollback)

The API exposes surveillance events (priority_events) that have already been
detected by the surveillance pipeline. It does not discover new hotspots.
"""

from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.api.deps import get_current_farmer, get_db, get_optional_farmer_id
from backend.schemas.alert import AlertResponse, AlertStatusUpdate
from backend.services.alert_service import (
    AlertNotFoundError,
    InvalidAlertStatusError,
    UnauthorizedAlertAccessError,
    get_alert,
    get_alerts,
    update_alert_status,
)


# ---------------------------------------------------------------------------
# Router
# ---------------------------------------------------------------------------

router = APIRouter(
    prefix="/api/v1/alerts",
    tags=["alerts"],
)


# ---------------------------------------------------------------------------
# GET /api/v1/alerts
# ---------------------------------------------------------------------------

@router.get(
    "",
    response_model=List[AlertResponse],
    responses={
        401: {"description": "Authentication required"},
    },
)
async def list_alerts_endpoint(
    status_filter: Optional[str] = Query(
        None,
        description="Filter by status: 'active', 'resolved', or 'dismissed'",
    ),
    event_type: Optional[str] = Query(
        None,
        description="Filter by event type (e.g., 'hotspot')",
    ),
    limit: int = Query(
        50,
        ge=1,
        le=100,
        description="Maximum number of alerts to return (1-100, default 50)",
    ),
    offset: int = Query(
        0,
        ge=0,
        description="Number of alerts to skip (default 0)",
    ),
    db: Session = Depends(get_db),
    current_farmer_id: UUID | None = Depends(get_optional_farmer_id),
) -> List[AlertResponse]:
    """
    Get surveillance alerts with optional filtering and pagination.
    
    Returns alerts scoped to the authenticated farmer's fields or all alerts for dashboard.
    Alerts are ordered by risk score (highest first), then by detection time
    (newest first).
    """
    try:
        alerts = get_alerts(
            session=db,
            farmer_id=current_farmer_id,  # Scope to farmer's fields if farmer_id present
            status=status_filter,
            event_type=event_type,
            limit=limit,
            offset=offset,
        )
        
        return [AlertResponse(**alert) for alert in alerts]

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve alerts: {str(e)}",
        )


# ---------------------------------------------------------------------------
# GET /api/v1/alerts/active
# ---------------------------------------------------------------------------

@router.get(
    "/active",
    response_model=List[AlertResponse],
    responses={
        401: {"description": "Authentication required"},
    },
)
async def get_active_alerts_endpoint(
    limit: int = Query(
        50,
        ge=1,
        le=100,
        description="Maximum number of alerts to return (1-100, default 50)",
    ),
    offset: int = Query(
        0,
        ge=0,
        description="Number of alerts to skip (default 0)",
    ),
    db: Session = Depends(get_db),
    current_farmer_id: UUID | None = Depends(get_optional_farmer_id),
) -> List[AlertResponse]:
    """
    Get active surveillance alerts for the authenticated farmer's fields or all active alerts for dashboard.
    """
    try:
        alerts = get_alerts(
            session=db,
            farmer_id=current_farmer_id,
            status="active",  # Filter to active status only
            limit=limit,
            offset=offset,
        )
        
        return [AlertResponse(**alert) for alert in alerts]

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve active alerts: {str(e)}",
        )



# ---------------------------------------------------------------------------
# GET /api/v1/alerts/{event_id}
# ---------------------------------------------------------------------------

@router.get(
    "/{event_id}",
    response_model=AlertResponse,
    responses={
        401: {"description": "Authentication required"},
        404: {"description": "Alert not found or access denied"},
    },
)
async def get_alert_endpoint(
    event_id: UUID,
    db: Session = Depends(get_db),
    current_farmer_id: UUID = Depends(get_current_farmer),
) -> AlertResponse:
    """
    Get a single surveillance alert by ID.
    
    The service verifies that the authenticated farmer is authorized to view
    this alert (i.e., the alert is associated with their fields).
    """
    try:
        alert = get_alert(
            session=db,
            event_id=event_id,
            farmer_id=current_farmer_id,  # Authorization check
        )
        
        return AlertResponse(**alert)

    except AlertNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )

    except UnauthorizedAlertAccessError as e:
        # Return 404 instead of 403 to prevent information leakage
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve alert: {str(e)}",
        )


# ---------------------------------------------------------------------------
# PATCH /api/v1/alerts/{event_id}/status
# ---------------------------------------------------------------------------

@router.patch(
    "/{event_id}/status",
    response_model=AlertResponse,
    responses={
        401: {"description": "Authentication required"},
        403: {"description": "Not authorized to modify this alert"},
        404: {"description": "Alert not found"},
        422: {"description": "Invalid status transition"},
    },
)
async def update_alert_status_endpoint(
    event_id: UUID,
    payload: AlertStatusUpdate,
    db: Session = Depends(get_db),
    current_farmer_id: UUID = Depends(get_current_farmer),
) -> AlertResponse:
    """
    Update an alert's status to 'resolved' or 'dismissed'.
    
    Only alerts with 'active' status can be transitioned. The service
    automatically sets resolved_at to the current UTC timestamp.
    
    Authorization: The authenticated farmer must own the field associated
    with this alert. In the future, dashboard users may have broader
    permissions.
    """
    try:
        updated_alert = update_alert_status(
            session=db,
            event_id=event_id,
            new_status=payload.status,
            farmer_id=current_farmer_id,  # Authorization check
        )
        
        return AlertResponse(**updated_alert)

    except AlertNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )

    except UnauthorizedAlertAccessError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e),
        )

    except InvalidAlertStatusError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e),
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update alert status: {str(e)}",
        )


# ---------------------------------------------------------------------------
# POST /api/v1/alerts/trigger
# ---------------------------------------------------------------------------

@router.post(
    "/trigger",
    response_model=dict,
    responses={
        401: {"description": "Authentication required"},
        400: {"description": "Invalid trigger request"},
    },
)
async def trigger_alert_endpoint(
    field_id: UUID = Query(..., description="Field ID to trigger alert for"),
    diagnosis: str = Query(..., description="Disease diagnosis for the alert"),
    db: Session = Depends(get_db),
    current_farmer_id: UUID = Depends(get_current_farmer),
) -> dict:
    """
    Manually trigger a test alert for development/testing purposes.
    
    This endpoint is for development and testing only. It creates a priority_event
    that will be visible in the alerts list.
    """
    try:
        from backend.models.priority_event import PriorityEvent
        from datetime import datetime, timezone
        
        # Verify field belongs to farmer
        from backend.models.field import Field
        field = db.query(Field).filter(
            Field.id == field_id,
            Field.farmer_id == current_farmer_id
        ).first()
        
        if not field:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Field not found or access denied",
            )
        
        # Create test priority event
        alert = PriorityEvent(
            diagnosis=diagnosis,
            status="active",
            severity_level="high",
            prototype_spatial_risk_score=0.75,
            confidence_score=0.85,
            affected_fields_count=1,
            observation_count=1,
            triggered_at=datetime.now(timezone.utc),
        )
        
        db.add(alert)
        db.commit()
        db.refresh(alert)
        
        return {
            "id": str(alert.id),
            "field_id": str(field_id),
            "diagnosis": diagnosis,
            "status": "active",
            "created_at": alert.triggered_at.isoformat(),
        }
    
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to trigger alert: {str(e)}",
        )