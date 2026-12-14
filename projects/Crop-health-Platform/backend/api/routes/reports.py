# backend/api/routes/reports.py

"""
HTTP route adapter for field reports.

This module is a thin HTTP boundary that translates Dashboard/Farmer App requests
into calls to report_service.py. It handles:
- Request validation (path parameters, query parameters)
- Dependency injection (database session, authentication)
- HTTP error mapping
- Response serialization

It does NOT contain:
- Report aggregation logic (delegated to report_service.py)
- Risk calculation (uses persisted values only)
- GIS/PostGIS operations (delegated to service layer)
- Weather ingestion/processing
- Hotspot detection or surveillance triggering
- Advisory generation
- Notification dispatch
- Database transaction management (service owns commit/rollback)

Reports are read-only projections of existing operational data. They do not
represent persistent database records — there is no `report` table.
"""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.api.deps import get_current_farmer, get_db
from backend.schemas.report import FieldReportResponse
from backend.services.report_service import (
    FieldNotFoundError,
    InvalidReportRangeError,
    UnauthorizedReportAccessError,
    get_field_report,
)


# ---------------------------------------------------------------------------
# Router
# ---------------------------------------------------------------------------

router = APIRouter(
    prefix="/api/v1/reports",
    tags=["reports"],
)


# ---------------------------------------------------------------------------
# GET /api/v1/reports/fields/{field_id}
# ---------------------------------------------------------------------------

@router.get(
    "/fields/{field_id}",
    response_model=FieldReportResponse,
    responses={
        401: {"description": "Authentication required"},
        404: {"description": "Field not found or access denied"},
        422: {"description": "Invalid time range parameters"},
    },
)
async def get_field_report_endpoint(
    field_id: UUID,
    start: datetime | None = Query(
        None,
        description="Start of report period (inclusive, ISO 8601). Defaults to 30 days ago.",
    ),
    end: datetime | None = Query(
        None,
        description="End of report period (exclusive, ISO 8601). Defaults to now.",
    ),
    db: Session = Depends(get_db),
    current_farmer_id: UUID = Depends(get_current_farmer),
) -> FieldReportResponse:
    """
    Generate a field health/surveillance report for the specified time range.

    The report is a read-only projection of existing operational data:
    - Field metadata
    - Observation summary (counts, diagnosis/severity distributions)
    - Weather summary (latest readings)
    - Priority event summary (counts by status, highest risk)
    - Expert validation summary (counts by status)

    The report does not recalculate risk scores, run GIS operations, or
    trigger surveillance. It aggregates persisted values only.

    The service verifies that the authenticated farmer owns the field.
    """
    try:
        report_data = get_field_report(
            session=db,
            field_id=field_id,
            farmer_id=current_farmer_id,
            start=start,
            end=end,
        )

        return FieldReportResponse(**report_data)

    except FieldNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )

    except UnauthorizedReportAccessError as e:
        # Return 404 instead of 403 to prevent information leakage about field existence
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )

    except InvalidReportRangeError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e),
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate report: {str(e)}",
        )


# ---------------------------------------------------------------------------
# GET /api/v1/reports/latest
# ---------------------------------------------------------------------------

@router.get(
    "/latest",
    response_model=dict,
    responses={
        401: {"description": "Authentication required"},
        404: {"description": "No reports available"},
    },
)
async def get_latest_report_endpoint(
    limit: int = Query(
        5,
        ge=1,
        le=10,
        description="Number of latest field reports to return (1-10, default 5)",
    ),
    db: Session = Depends(get_db),
    current_farmer_id: UUID = Depends(get_current_farmer),
) -> dict:
    """
    Get the latest surveillance reports for the authenticated farmer's fields.
    
    Returns an aggregated summary of the most recent observations, alerts,
    and validations across the farmer's fields.
    
    This is a convenience endpoint for the frontend dashboard to quickly
    display the most recent surveillance activity.
    """
    try:
        from backend.services.report_service import get_latest_reports
        
        reports = get_latest_reports(
            session=db,
            farmer_id=current_farmer_id,
            limit=limit,
        )
        
        return {
            "farmer_id": str(current_farmer_id),
            "reports": reports,
            "count": len(reports),
        }
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve latest reports: {str(e)}",
        )