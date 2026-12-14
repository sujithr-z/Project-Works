# backend/api/routes/weather.py

"""
HTTP route adapter for field-level weather observations.

This module is a thin HTTP boundary that translates Farmer App/Dashboard
requests into calls to weather_service.py. It handles:
- Request validation (Pydantic schemas, query parameters)
- Dependency injection (database session, authentication)
- HTTP error mapping
- Response serialization

It does NOT contain:
- Weather provider calls (Open-Meteo)
- Kerala baseline fallback logic
- Spore index or degree-day calculations
- Weather ingestion orchestration
- Database transaction management

The API route is for "what's the current weather for my field?" (read operation).
The surveillance pipeline (monitor.py) handles weather fetching and processing
for risk calculation.
"""

from datetime import datetime
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.api.deps import get_current_farmer, get_db
from backend.schemas.weather import WeatherObservationResponse
from backend.services.weather_service import (
    FieldNotFoundError,
    get_field_weather,
    get_field_weather_history,
)


# ---------------------------------------------------------------------------
# Router
# ---------------------------------------------------------------------------

router = APIRouter(
    prefix="/api/v1/weather",
    tags=["weather"],
)


# ---------------------------------------------------------------------------
# GET /api/v1/weather/fields/{field_id}
# ---------------------------------------------------------------------------

@router.get(
    "/fields/{field_id}",
    response_model=Optional[WeatherObservationResponse],
    responses={
        401: {"description": "Authentication required"},
        404: {"description": "Field not found or access denied"},
    },
)
async def get_field_weather_endpoint(
    field_id: UUID,
    db: Session = Depends(get_db),
    current_farmer_id: UUID = Depends(get_current_farmer),
) -> Optional[WeatherObservationResponse]:
    """
    Get the latest weather observation for a field.

    Returns the most recent weather observation associated with the specified
    field. Returns null if no weather data exists for the field yet.

    The weather data is read from the database - this endpoint does not
    trigger live weather fetching from external providers.
    """
    try:
        weather = get_field_weather(
            session=db,
            field_id=field_id,
            farmer_id=current_farmer_id,
        )
        
        if weather is None:
            return None
        
        return WeatherObservationResponse.model_validate(weather)

    except FieldNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve weather data: {str(e)}",
        )


# ---------------------------------------------------------------------------
# GET /api/v1/weather/fields/{field_id}/history
# ---------------------------------------------------------------------------

@router.get(
    "/fields/{field_id}/history",
    response_model=List[WeatherObservationResponse],
    responses={
        401: {"description": "Authentication required"},
        404: {"description": "Field not found or access denied"},
    },
)
async def get_field_weather_history_endpoint(
    field_id: UUID,
    start: Optional[datetime] = Query(
        None,
        description="Start datetime (inclusive) in ISO 8601 format",
    ),
    end: Optional[datetime] = Query(
        None,
        description="End datetime (exclusive) in ISO 8601 format",
    ),
    limit: int = Query(
        100,
        ge=1,
        le=1000,
        description="Maximum number of records to return (1-1000, default 100)",
    ),
    offset: int = Query(
        0,
        ge=0,
        description="Number of records to skip (default 0)",
    ),
    db: Session = Depends(get_db),
    current_farmer_id: UUID = Depends(get_current_farmer),
) -> List[WeatherObservationResponse]:
    """
    Get historical weather observations for a field.

    Returns a list of weather observations for the specified field, ordered
    chronologically (oldest first). Supports optional time range filtering
    and pagination.

    The weather data is read from the database - this endpoint does not
    trigger live weather fetching from external providers.
    """
    try:
        weather_list = get_field_weather_history(
            session=db,
            field_id=field_id,
            farmer_id=current_farmer_id,
            start=start,
            end=end,
            limit=limit,
            offset=offset,
        )
        
        return [
            WeatherObservationResponse.model_validate(weather)
            for weather in weather_list
        ]

    except FieldNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve weather history: {str(e)}",
        )