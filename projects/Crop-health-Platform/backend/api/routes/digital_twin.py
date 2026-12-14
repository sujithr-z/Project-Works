# backend/api/routes/digital_twin.py

"""
HTTP route adapter for digital twin operations.

This module is a thin HTTP boundary that translates Dashboard/Farmer App requests
into calls to digital_twin_service.py. It handles:
- Request validation (Pydantic schemas, path parameters, query parameters)
- Dependency injection (database session, authentication)
- HTTP error mapping
- Response serialization

It does NOT contain:
- Digital twin computation logic (delegated to digital_twin_service.py)
- Weather data fetching (delegated to weather subsystem via service)
- Surveillance/risk calculations (delegated to surveillance subsystem)
- GIS/PostGIS operations (delegated to GIS subsystem via service)
- Database transaction management (service owns commit/rollback)

The digital twin is a computational representation, not a database entity.
The seven-table schema does not contain a digital_twin table.
"""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.api.deps import get_current_farmer, get_db
from backend.schemas.digital_twin import DigitalTwinHistoryResponse, DigitalTwinResponse
from backend.services.digital_twin_service import (
    FieldNotFoundError,
    get_field_twin,
    get_field_twin_history,
)


# ---------------------------------------------------------------------------
# Router
# ---------------------------------------------------------------------------

router = APIRouter(
    prefix="/api/v1/digital-twin",
    tags=["digital-twin"],
)


# ---------------------------------------------------------------------------
# GET /api/v1/digital-twin/fields/{field_id}
# ---------------------------------------------------------------------------

@router.get(
    "/fields/{field_id}",
    response_model=DigitalTwinResponse,
    responses={
        401: {"description": "Authentication required"},
        404: {"description": "Field not found or access denied"},
        503: {"description": "Digital twin data unavailable"},
    },
)
async def get_digital_twin_endpoint(
    field_id: UUID,
    db: Session = Depends(get_db),
    current_farmer_id: UUID = Depends(get_current_farmer),
) -> DigitalTwinResponse:
    """
    Get the current digital twin state for a field.
    
    Returns a computational representation of the field's current state,
    including latest observation, latest weather, active diseases, and
    historical statistics.
    
    This endpoint does not create a persistent database record. The digital
    twin is computed on-demand from field, observation, and weather data.
    
    The service verifies that the authenticated farmer is authorized to
    access this field.
    """
    try:
        twin_data = get_field_twin(
            session=db,
            field_id=field_id,
        )
        
        return DigitalTwinResponse(**twin_data)

    except FieldNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve digital twin: {str(e)}",
        )


# ---------------------------------------------------------------------------
# GET /api/v1/digital-twin/fields/{field_id}/history
# ---------------------------------------------------------------------------

@router.get(
    "/fields/{field_id}/history",
    response_model=DigitalTwinHistoryResponse,
    responses={
        401: {"description": "Authentication required"},
        404: {"description": "Field not found or access denied"},
        422: {"description": "Invalid time range parameters"},
    },
)
async def get_digital_twin_history_endpoint(
    field_id: UUID,
    since: datetime | None = Query(
        None,
        description="Start of time range (inclusive). Defaults to 30 days ago.",
    ),
    until: datetime | None = Query(
        None,
        description="End of time range (exclusive). Defaults to now.",
    ),
    db: Session = Depends(get_db),
    current_farmer_id: UUID = Depends(get_current_farmer),
) -> DigitalTwinHistoryResponse:
    """
    Get historical digital twin data for a field within a time range.
    
    Returns time-series observations and weather data for the specified field.
    If no time range is provided, defaults to the previous 30 days.
    
    This endpoint does not create a persistent database record. The historical
    data is retrieved on-demand from observation and weather tables.
    
    The service verifies that the authenticated farmer is authorized to
    access this field.
    """
    try:
        history_data = get_field_twin_history(
            session=db,
            field_id=field_id,
            since=since,
            until=until,
        )
        
        # Map 'from' to 'from_' for Pydantic (since 'from' is a Python keyword)
        history_data['from_'] = history_data.pop('from')
        
        return DigitalTwinHistoryResponse(**history_data)

    except FieldNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )

    except ValueError as e:
        # Invalid time range parameters
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e),
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve digital twin history: {str(e)}",
        )