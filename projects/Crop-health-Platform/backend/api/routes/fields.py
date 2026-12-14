# backend/api/routes/fields.py

"""
HTTP route adapter for field management.

This module is a thin HTTP boundary that translates Farmer App/Dashboard
requests into calls to field_service.py. It handles:
- Request validation (Pydantic schemas)
- Dependency injection (database session, authentication)
- HTTP error mapping
- Response serialization

It does NOT contain:
- Field business logic (delegated to field_service.py)
- GIS/spatial calculations
- AI inference
- Weather retrieval
- Surveillance/risk calculations
- Advisory generation
- Notification dispatch
- Database transaction management (service owns commit/rollback)
"""

from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.api.deps import get_current_farmer, get_db, get_optional_farmer_id
from backend.models.field import Field
from backend.schemas.field import FieldCreate, FieldResponse, FieldUpdate
from backend.services.field_service import (
    FieldNotFoundError,
    FieldValidationError,
    create_field,
    get_field,
    list_fields,
    update_field,
)


# ---------------------------------------------------------------------------
# Router
# ---------------------------------------------------------------------------

router = APIRouter(
    prefix="/api/v1/fields",
    tags=["fields"],
)


# ---------------------------------------------------------------------------
# POST /api/v1/fields
# ---------------------------------------------------------------------------

@router.post(
    "",
    response_model=FieldResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        400: {"description": "Invalid field data"},
        401: {"description": "Authentication required"},
        422: {"description": "Validation error"},
        500: {"description": "Internal server error"},
    },
)
async def create_field_endpoint(
    payload: FieldCreate,
    db: Session = Depends(get_db),
    current_farmer_id: UUID = Depends(get_current_farmer),
) -> FieldResponse:
    """
    Create a new field for the authenticated farmer.

    The farmer_id is derived from the authenticated user context, NOT from
    the request payload. This prevents clients from creating fields for
    other farmers.

    The service handles:
    - Farmer existence validation
    - Field construction with proper spatial geometry
    - Database transaction (commit/rollback)
    """
    try:
        # Call service with authenticated farmer's ID
        # The service will use current_farmer_id, not payload.farmer_id
        field = create_field(
            session=db,
            farmer_id=current_farmer_id,
            data=payload,
        )
        return FieldResponse.model_validate(field)

    except FieldValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )

    except Exception as e:
        # Database or other infrastructure failures
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create field: {str(e)}",
        )


# ---------------------------------------------------------------------------
# GET /api/v1/fields
# ---------------------------------------------------------------------------

@router.get(
    "",
    response_model=List[FieldResponse],
    responses={
        401: {"description": "Authentication required"},
    },
)
async def list_fields_endpoint(
    db: Session = Depends(get_db),
    current_farmer_id: UUID | None = Depends(get_optional_farmer_id),
) -> List[FieldResponse]:
    """
    List all fields owned by the authenticated farmer, or all fields for dashboard/expert.
    """
    try:
        if current_farmer_id is not None:
            fields = list_fields(
                session=db,
                farmer_id=current_farmer_id,
            )
        else:
            fields = db.query(Field).order_by(Field.created_at.desc()).all()
        return [FieldResponse.model_validate(field) for field in fields]

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list fields: {str(e)}",
        )



# ---------------------------------------------------------------------------
# GET /api/v1/fields/{field_id}
# ---------------------------------------------------------------------------

@router.get(
    "/{field_id}",
    response_model=FieldResponse,
    responses={
        401: {"description": "Authentication required"},
        404: {"description": "Field not found or access denied"},
    },
)
async def get_field_endpoint(
    field_id: UUID,
    db: Session = Depends(get_db),
    current_farmer_id: UUID = Depends(get_current_farmer),
) -> FieldResponse:
    """
    Retrieve a specific field by ID.

    The service verifies that the requested field belongs to the
    authenticated farmer. If the field doesn't exist OR doesn't belong
    to the farmer, returns 404 (to prevent information leakage about
    field existence).
    """
    try:
        field = get_field(
            session=db,
            field_id=field_id,
            farmer_id=current_farmer_id,  # Enforce ownership
        )
        return FieldResponse.model_validate(field)

    except FieldNotFoundError as e:
        # Return 404 for both "not found" and "not owned" cases
        # to prevent information leakage
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve field: {str(e)}",
        )


# ---------------------------------------------------------------------------
# PATCH /api/v1/fields/{field_id}
# ---------------------------------------------------------------------------

@router.patch(
    "/{field_id}",
    response_model=FieldResponse,
    responses={
        400: {"description": "Invalid field data"},
        401: {"description": "Authentication required"},
        404: {"description": "Field not found or access denied"},
        422: {"description": "Validation error"},
    },
)
async def update_field_endpoint(
    field_id: UUID,
    payload: FieldUpdate,
    db: Session = Depends(get_db),
    current_farmer_id: UUID = Depends(get_current_farmer),
) -> FieldResponse:
    """
    Update a field's mutable properties.

    Uses PATCH semantics: only fields explicitly set in the payload are
    modified. The service verifies ownership before allowing updates.

    Server-controlled fields (id, farmer_id, created_at) cannot be
    modified through this endpoint.
    """
    try:
        field = update_field(
            session=db,
            field_id=field_id,
            farmer_id=current_farmer_id,  # Enforce ownership
            data=payload,
        )
        return FieldResponse.model_validate(field)

    except FieldNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )

    except FieldValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update field: {str(e)}",
        )