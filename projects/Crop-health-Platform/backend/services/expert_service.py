# backend/services/expert_service.py

"""
Backend service-layer orchestrator for expert validation.

This module sits between the FastAPI expert-review routes and the already-closed
expert_validation/ modules (review_queue.py, validation_recorder.py). It owns
the backend-facing transaction boundary and composes the full review context
from observation + priority_event + validation_history + AI disease metadata.

It does NOT:
- Reproduce the SQL logic of review_queue.py
- Duplicate the validation rules of validation_recorder.py
- Generate advisories, SMS, TTS, or place IVR calls
- Calculate risk, cluster observations, or trigger hotspots
- Close database sessions (that belongs to get_db())
"""

from typing import Optional
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from backend.models.expert_validation import ExpertValidation
from backend.models.field import Field
from backend.models.observation import Observation
from backend.models.priority_event import PriorityEvent

# Canonical expert-validation subsystem
from expert_validation.review_queue import get_review_queue as _get_review_queue
from expert_validation.validation_recorder import (
    InvalidValidationStatusError,
    ObservationNotFoundError as RecorderObservationNotFoundError,
    ValidationAlreadyRecordedError,
    ValidatorNotFoundError,
    record_validation as _record_validation,
)

# Canonical AI knowledge base for disease metadata enrichment
from ai.image_detection.postprocessing.knowledge_base import (
    UnknownDiseaseClassError,
    get_disease_metadata,
)


# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------

class ExpertServiceError(Exception):
    """Base exception for expert service failures."""
    pass


class ReviewItemNotFoundError(ExpertServiceError):
    """The requested observation does not exist."""
    pass


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def get_review_queue(
    session: Session,
    *,
    page: int = 1,
    page_size: int = 20,
) -> list[dict]:
    """
    Retrieve the paginated expert review queue.

    Delegates the actual queue construction to expert_validation/review_queue.py.
    This service only handles pagination translation (page/page_size → limit/offset).

    Args:
        session: Injected SQLAlchemy session.
        page: 1-indexed page number (must be >= 1).
        page_size: Items per page (1–100).

    Returns:
        list[dict]: JSON-serializable queue items. The exact field set is
            determined by review_queue.get_review_queue().

    Raises:
        ValueError: If pagination parameters are invalid.
    """
    if page < 1:
        raise ValueError(f"page must be >= 1, got {page}")
    if page_size < 1 or page_size > 100:
        raise ValueError(f"page_size must be between 1 and 100, got {page_size}")

    offset = (page - 1) * page_size
    return _get_review_queue(session, limit=page_size, offset=offset)


def get_review_item(
    session: Session,
    observation_id: UUID,
) -> dict:
    """
    Retrieve the full review context for a single observation.

    Combines:
    - The observation itself (diagnosis, confidence, severity, coverage, image, symptoms)
    - The field context (field_id, farmer_id, crop_type)
    - The associated priority event (risk_score, case_count, detection parameters)
    - Existing validation history (all prior expert_validation records)
    - AI disease metadata from the canonical knowledge base (if diagnosis is recognized)

    Args:
        session: Injected SQLAlchemy session.
        observation_id: UUID of the observation to retrieve.

    Returns:
        dict: JSON-serializable review context.

    Raises:
        ReviewItemNotFoundError: If the observation does not exist.
    """
    # 1. Fetch the observation
    observation = session.get(Observation, observation_id)
    if observation is None:
        raise ReviewItemNotFoundError(
            f"Observation {observation_id} not found"
        )

    # 2. Fetch field context
    field = session.get(Field, observation.field_id)

    # 3. Extract observation location as GeoJSON (PostGIS → dict)
    location_geojson = None
    if observation.location is not None:
        try:
            coords = session.execute(
                select(
                    func.ST_X(Observation.location),
                    func.ST_Y(Observation.location),
                ).where(Observation.id == observation_id)
            ).one()
            location_geojson = {
                "type": "Point",
                "coordinates": [float(coords[0]), float(coords[1])],
            }
        except Exception:
            # If coordinate extraction fails, leave location as None
            location_geojson = None

    # 4. Fetch the most recent priority event associated with this observation
    pe_query = (
        select(PriorityEvent)
        .where(PriorityEvent.observation_id == observation_id)
        .order_by(PriorityEvent.detected_at.desc())
        .limit(1)
    )
    priority_event = session.execute(pe_query).scalar_one_or_none()

    # 5. Fetch full validation history (all prior expert_validation records)
    val_query = (
        select(ExpertValidation)
        .where(ExpertValidation.observation_id == observation_id)
        .order_by(ExpertValidation.validated_at.desc())
    )
    validations = list(session.execute(val_query).scalars().all())

    # 6. Enrich with disease metadata from canonical knowledge base
    #    If the diagnosis is not recognized, silently set metadata to None
    #    (the observation itself is still valid).
    disease_metadata = None
    if observation.diagnosis:
        try:
            disease_metadata = get_disease_metadata(observation.diagnosis)
        except UnknownDiseaseClassError:
            disease_metadata = None

    # 7. Assemble the response
    return {
        "observation_id": str(observation.id),
        "field_id": str(observation.field_id),
        "farmer_id": str(field.farmer_id) if field else None,
        "crop_type": observation.crop,
        "diagnosis": observation.diagnosis,
        "confidence": observation.confidence,
        "severity": observation.severity,
        "symptoms": observation.symptoms,
        "image_url": observation.image_url,
        "thumbnail_url": observation.thumbnail_url,
        "submitted_at": (
            observation.submitted_at.isoformat()
            if observation.submitted_at else None
        ),
        "expert_status": observation.expert_status,
        "location": location_geojson,
        "priority_event": (
            {
                "id": str(priority_event.id),
                "event_type": priority_event.event_type,
                "risk_score": float(priority_event.risk_score),
                "case_count": int(priority_event.case_count),
                "radius_km": float(priority_event.radius_km) if priority_event.radius_km is not None else None,
                "window_days": int(priority_event.window_days) if priority_event.window_days is not None else None,
                "detected_at": (
                    priority_event.detected_at.isoformat()
                    if priority_event.detected_at else None
                ),
            }
            if priority_event else None
        ),
        "validations": [
            {
                "id": str(v.id),
                "validator_id": str(v.expert_id),
                "status": v.decision,
                "decision": v.decision,
                "corrected_diagnosis": v.corrected_diagnosis,
                "notes": v.comments,
                "validated_at": (
                    v.validated_at.isoformat()
                    if v.validated_at else None
                ),
            }
            for v in validations
        ],
        "disease_metadata": disease_metadata,
    }


def record_validation(
    session: Session,
    *,
    observation_id: UUID,
    validator_id: UUID,
    status: str,
    corrected_diagnosis: Optional[str] = None,
    confidence_override: Optional[float] = None,
    notes: Optional[str] = None,
) -> dict:
    """
    Record an expert's validation decision for an observation.

    Delegates the actual persistence and validation rules to
    expert_validation/validation_recorder.py. This service translates
    the result into a JSON-serializable response dict.

    Args:
        session: Injected SQLAlchemy session.
        observation_id: UUID of the observation being reviewed.
        validator_id: UUID of the agronomist/expert performing the review.
        status: One of "validated", "rejected", "retest", "confirmed", "corrected".
        corrected_diagnosis: Corrected diagnosis if status is "corrected".
        confidence_override: Optional expert confidence in [0.0, 1.0].
        notes: Optional expert commentary.

    Returns:
        dict: JSON-serializable validation record.

    Raises:
        ReviewItemNotFoundError: If the observation does not exist.
        ValidationAlreadyRecordedError: If a confirmed/corrected record already exists.
        ValidatorNotFoundError: If the validator does not exist.
        InvalidValidationStatusError: If status is not one of the allowed values.
        ExpertServiceError: If persistence fails for other reasons.
    """
    # Delegate to validation_recorder (which owns the validation rules
    # and the actual INSERT). Propagate domain exceptions unchanged.
    try:
        validation_id = _record_validation(
            session,
            observation_id=str(observation_id),
            validator_id=str(validator_id),
            status=status,
            corrected_diagnosis=corrected_diagnosis,
            confidence_override=confidence_override,
            notes=notes,
        )
    except RecorderObservationNotFoundError as e:
        # Translate recorder's ObservationNotFoundError into our domain exception
        raise ReviewItemNotFoundError(str(e)) from e
    except (
        ValidationAlreadyRecordedError,
        ValidatorNotFoundError,
        InvalidValidationStatusError,
    ):
        # Propagate canonical exceptions unchanged — the route layer
        # will translate these into appropriate HTTP responses.
        raise
    except SQLAlchemyError:
        # Database failure — rollback and wrap
        session.rollback()
        raise

    # Fetch the created validation to return structured data
    validation = session.get(ExpertValidation, validation_id)
    if validation is None:
        raise ExpertServiceError(
            "Validation record was not persisted correctly"
        )

    # Compatibility: expose both native DB decision AND app-layer status.
    # For confirmed/corrected decisions, report status as "validated" for
    # downstream consumers (advisory_builder contract) while preserving
    # the raw DB decision separately.
    _BLOCKING_TO_COMPAT = {"confirmed": "validated", "corrected": "validated"}
    compat_status = _BLOCKING_TO_COMPAT.get(validation.decision, validation.decision or "rejected")

    return {
        "id": str(validation.id),
        "observation_id": str(validation.observation_id),
        "validator_id": str(validation.expert_id),
        "status": compat_status,
        "decision": validation.decision,
        "corrected_diagnosis": validation.corrected_diagnosis,
        "confidence_override": confidence_override,
        "notes": validation.comments,
        "validated_at": (
            validation.validated_at.isoformat()
            if validation.validated_at else None
        ),
        "created_at": (
            validation.created_at.isoformat()
            if validation.created_at else None
        ),
    }