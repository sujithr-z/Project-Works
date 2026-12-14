# backend/api/routes/expert_review.py

"""
HTTP route adapter for the expert review workflow.

This module is a thin HTTP boundary that translates Official Dashboard requests
into calls to expert_service.py. It handles:
- Request validation (Pydantic schemas)
- Dependency injection (database session, authentication)
- HTTP error mapping
- Response serialization

It does NOT contain:
- Expert validation business logic (delegated to expert_service.py)
- Duplicate validation checking (delegated to validation_recorder.py)
- Advisory generation
- Notification dispatch
- Surveillance/risk calculations
- Database transaction management (service owns commit/rollback)

The Official Dashboard uses this API to:
1. View the queue of observations needing expert review
2. Record validation decisions (validated/rejected/retest)
"""

from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.api.deps import get_current_expert, get_db
from backend.schemas.expert_validation import (
    ExpertReviewQueueItem,
    ExpertValidationCreate,
    ExpertValidationResponse,
)
from backend.services.expert_service import (
    ExpertServiceError,
    InvalidValidationStatusError,
    ReviewItemNotFoundError,
    get_review_item,
    get_review_queue,
    record_validation,
)

# Import validation recorder exceptions for proper HTTP error mapping
from expert_validation.validation_recorder import (
    ObservationNotFoundError as RecorderObservationNotFoundError,
    ValidationAlreadyRecordedError,
    ValidatorNotFoundError,
)


# ---------------------------------------------------------------------------
# Router
# ---------------------------------------------------------------------------

router = APIRouter(
    prefix="/api/v1/expert-review",
    tags=["expert-review"],
)


# ---------------------------------------------------------------------------
# GET /api/v1/expert-review/queue
# ---------------------------------------------------------------------------

@router.get(
    "/queue",
    response_model=List[ExpertReviewQueueItem],
    responses={
        401: {"description": "Authentication required"},
        403: {"description": "Expert authorization required"},
    },
)
async def get_review_queue_endpoint(
    page: int = 1,
    page_size: int = 20,
    db: Session = Depends(get_db),
    current_expert_id: UUID = Depends(get_current_expert),
) -> List[ExpertReviewQueueItem]:
    """
    Get the paginated queue of observations needing expert review.
    
    Returns observations associated with active priority events that have
    not yet received a 'validated' expert validation record. Observations
    with 'rejected' or 'retest' records remain eligible for review.
    
    The queue is ordered by priority (risk score, detection time) as
    determined by the expert_service layer.
    """
    try:
        queue_items = get_review_queue(
            session=db,
            page=page,
            page_size=page_size,
        )
        
        # Convert dicts to Pydantic models for response serialization
        return [ExpertReviewQueueItem(**item) for item in queue_items]

    except ExpertServiceError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve review queue: {str(e)}",
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Unexpected error retrieving review queue: {str(e)}",
        )


# ---------------------------------------------------------------------------
# POST /api/v1/expert-review/validate
# ---------------------------------------------------------------------------

@router.post(
    "/validate",
    response_model=ExpertValidationResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        401: {"description": "Authentication required"},
        403: {"description": "Expert authorization required"},
        404: {"description": "Observation not found"},
        409: {"description": "Validation already recorded for this observation"},
        422: {"description": "Invalid validation data"},
    },
)
async def validate_observation_endpoint(
    payload: ExpertValidationCreate,
    db: Session = Depends(get_db),
    current_expert_id: UUID = Depends(get_current_expert),
) -> ExpertValidationResponse:
    """
    Record an expert's validation decision for an observation.
    
    The validator_id is derived from the authenticated expert's identity,
    NOT from the request payload. This prevents clients from impersonating
    other experts.
    
    The service handles:
    - Observation existence validation
    - Duplicate validation checking (only 'validated' blocks new validations)
    - Expert validation record creation
    - Database transaction (commit/rollback)
    
    Status values:
    - 'validated': AI diagnosis confirmed
    - 'rejected': AI diagnosis rejected
    - 'retest': Additional/repeated observation required
    """
    try:
        # Call service with authenticated expert's ID
        # The service will use current_expert_id as validator_id
        validation_result = record_validation(
            session=db,
            observation_id=payload.observation_id,
            validator_id=current_expert_id,
            status=payload.decision,
            corrected_diagnosis=payload.corrected_diagnosis,
            confidence_override=payload.confidence_override,
            notes=payload.notes,
        )
        
        return ExpertValidationResponse(**validation_result)

    except ReviewItemNotFoundError as e:
        # Observation doesn't exist
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )

    except RecorderObservationNotFoundError as e:
        # Same as above - observation not found
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )

    except ValidatorNotFoundError as e:
        # Expert account doesn't exist (shouldn't happen if auth is working)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )

    except ValidationAlreadyRecordedError as e:
        # A 'validated' record already exists for this observation
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e),
        )

    except InvalidValidationStatusError as e:
        # Invalid status value (should be caught by Pydantic, but just in case)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e),
        )

    except ExpertServiceError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to record validation: {str(e)}",
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Unexpected error recording validation: {str(e)}",
        )