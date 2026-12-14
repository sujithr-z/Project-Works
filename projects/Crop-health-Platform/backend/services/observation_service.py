# backend/services/observation_service.py

"""
Application-service boundary for creating crop health observations.

This module orchestrates the synchronous request path for observation creation:
1. Validates request inputs and field existence.
2. Generates observation_id upfront and persists image artifacts under it.
3. Invokes the AI Vision subsystem for analysis.
4. Enriches the response with disease metadata from the canonical knowledge base.
5. Constructs and persists the database observation record.
6. Returns an enriched ObservationResponse.

Surveillance clustering and risk aggregation are explicitly decoupled and
handled asynchronously by the background monitor.py process.
"""

from typing import Any
from uuid import uuid4, UUID

from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.models.observation import Observation
from backend.models.field import Field
from backend.schemas.observation import ObservationResponse
from backend.services.image_storage import store_image, delete_image, ImageStorageError

# Canonical disease knowledge base for response enrichment
# (knowledge_base.py is pure-data, no torch import — safe to import eagerly.)
from ai.image_detection.postprocessing.knowledge_base import (
    get_disease_metadata,
    UnknownDiseaseClassError,
)


def _get_analyze_image():
    """Lazy-load the AI analyze_image entry point on first use.

    The AI pipeline (detector.py) imports torch which is a large, optional
    dependency. By deferring this import to the first call we keep the rest
    of the application (all routes, FastAPI main, surveillance, advisory, etc.)
    importable and runnable without torch installed, which is critical for
    staged integration audits, lint runs, and non-AI feature development.
    """
    from ai.image_detection.service import analyze_image as _analyze_image
    return _analyze_image


# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------

class ObservationServiceError(Exception):
    """Base exception for observation service failures."""
    pass


class FieldNotFoundError(ObservationServiceError):
    """The referenced field does not exist."""
    pass


class ObservationPersistenceError(ObservationServiceError):
    """Failed to persist the observation to the database."""
    pass


def normalize_severity(value: str | None) -> str | None:
    """Normalize legacy/AI severity spellings to the API's canonical casing."""
    if value is None:
        return None
    normalized = str(value).strip().lower()
    aliases = {
        "low": "Low",
        "moderate": "Moderate",
        "medium": "Moderate",
        "high": "High",
        "severe": "Severe",
        "critical": "Severe",
    }
    return aliases.get(normalized, value)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def create_observation(
    db: Session,
    *,
    field_id: UUID,
    farmer_id: UUID | None = None,
    crop: str,
    image_bytes: bytes,
    location: tuple[float, float],  # (latitude, longitude)
    symptoms: str | None = None,
) -> ObservationResponse:
    """
    Create a new crop health observation.

    Args:
        db: Injected SQLAlchemy session.
        field_id: UUID of the field where the observation was taken.
        crop: Name of the crop (e.g., "tomato", "potato").
        image_bytes: Raw uploaded image bytes.
        location: Tuple of (latitude, longitude) in decimal degrees.
        symptoms: Optional textual description of observed symptoms.

    Returns:
        ObservationResponse: Enriched response including AI diagnosis and metadata.

    Raises:
        ValueError: If inputs are invalid (e.g., out-of-bounds coordinates).
        FieldNotFoundError: If the specified field_id does not exist.
        ImageStorageError: If image persistence fails.
        UnknownDiseaseClassError: If the AI model detects an unregistered disease class.
        ObservationPersistenceError: If database persistence fails.
    """
    latitude, longitude = location

    # 1. Validate request-level inputs
    if not (-90.0 <= latitude <= 90.0):
        raise ValueError(f"Latitude must be between -90 and 90, got {latitude}")
    if not (-180.0 <= longitude <= 180.0):
        raise ValueError(f"Longitude must be between -180 and 180, got {longitude}")
    if not crop or not crop.strip():
        raise ValueError("Crop name cannot be empty.")
    if not image_bytes:
        raise ValueError("Image bytes cannot be empty.")

    # 2. Generate observation_id upfront so image artifacts share the same identifier
    observation_id = uuid4()

    # 3. Verify field exists and belongs to the authenticated farmer.
    field = db.get(Field, field_id)
    if field is None or (farmer_id is not None and field.farmer_id != farmer_id):
        raise FieldNotFoundError(f"Field with id {field_id} not found.")

    # 4. Store image artifacts under the observation_id directory
    #    Path structure: observations/<observation_id>/original.jpg
    #                    thumbnails/<observation_id>/thumbnail.jpg
    try:
        storage_result = store_image(image_bytes, observation_id=str(observation_id))
        image_url = storage_result["image_url"]
        thumbnail_url = storage_result["thumbnail_url"]
    except ImageStorageError as e:
        raise e  # Propagate storage errors directly

    # 5. Invoke AI Vision subsystem (lazy import on first call)
    try:
        analyze_image = _get_analyze_image()
        analysis = analyze_image(image_bytes)
    except UnknownDiseaseClassError:
        # Rollback storage and propagate
        delete_image(image_url, thumbnail_url)
        raise
    except Exception as e:
        delete_image(image_url, thumbnail_url)
        raise ObservationPersistenceError(f"AI analysis failed unexpectedly: {e}") from e

    # 6. Handle analysis result and prepare DB fields
    status = analysis.get("status", "unknown")

    if status == "rejected":
        # Quality gate failure: persist with null diagnosis, but retain the image
        diagnosis = None
        confidence = None
        severity = None
        expert_status = "pending"
        disease_metadata = None
    elif status == "no_detection":
        # Valid inference, but no disease found
        diagnosis = None
        confidence = None
        severity = None
        expert_status = "pending"
        disease_metadata = None
    elif status == "success":
        # Recognized disease detected
        diagnosis = analysis.get("diagnosis")
        confidence = analysis.get("confidence")
        severity = normalize_severity(analysis.get("severity"))
        expert_status = "pending"

        # Enrich response with canonical knowledge base metadata
        # Wrap in try/except to clean up stored artifacts if the diagnosis
        # is not recognized by the knowledge base (mid-pipeline failure).
        if diagnosis:
            try:
                disease_metadata = get_disease_metadata(diagnosis)
            except UnknownDiseaseClassError:
                # Clean up stored image artifacts before propagating
                delete_image(image_url, thumbnail_url)
                raise
        else:
            disease_metadata = None
    else:
        delete_image(image_url, thumbnail_url)
        raise ObservationPersistenceError(f"Unexpected AI analysis status: {status}")

    # 7. Construct database observation entity
    # PostGIS POINT expects (longitude, latitude)
    location_geom = func.ST_SetSRID(func.ST_MakePoint(longitude, latitude), 4326)

    observation = Observation(
        id=observation_id,  # Use the pre-generated UUID
        field_id=field_id,
        crop=crop,
        image_url=image_url,
        thumbnail_url=thumbnail_url,
        symptoms=symptoms,
        location=location_geom,
        diagnosis=diagnosis,
        confidence=confidence,
        severity=severity,
        expert_status=expert_status,
    )

    # 8. Persist to database with rollback cleanup on failure
    try:
        db.add(observation)
        db.flush()  # Verify the ID is accepted and constraints hold
        db.commit()
    except Exception as e:
        db.rollback()
        delete_image(image_url, thumbnail_url)
        raise ObservationPersistenceError(f"Failed to persist observation to database: {e}") from e

    # 9. Build and return enriched response
    return ObservationResponse(
        id=observation.id,
        field_id=observation.field_id,
        crop=observation.crop,
        image_url=observation.image_url,
        thumbnail_url=observation.thumbnail_url,
        symptoms=observation.symptoms,
        location={
            "type": "Point",
            "coordinates": [longitude, latitude],
        },
        diagnosis=observation.diagnosis,
        confidence=observation.confidence,
        severity=observation.severity,
        expert_status=observation.expert_status,
        submitted_at=observation.submitted_at,
        created_at=observation.created_at,
        updated_at=observation.updated_at,
        disease_metadata=disease_metadata,
    )


def get_observation(
    db: Session,
    observation_id: UUID,
    farmer_id: UUID | None = None,
) -> ObservationResponse:
    """
    Retrieve an existing observation by UUID, enriched with knowledge base metadata.
    """
    obs = db.get(Observation, observation_id)
    if not obs or (farmer_id is not None and obs.field.farmer_id != farmer_id):
        raise ObservationServiceError(f"Observation {observation_id} not found.")

    from geoalchemy2.shape import to_shape

    pt = to_shape(obs.location) if hasattr(obs.location, "data") else None
    coords = [pt.x, pt.y] if pt else [76.4721, 9.2712]

    disease_meta = None
    if obs.diagnosis:
        try:
            disease_meta = get_disease_metadata(obs.diagnosis)
        except Exception:
            disease_meta = None

    return ObservationResponse(
        id=obs.id,
        field_id=obs.field_id,
        crop=obs.crop,
        image_url=obs.image_url,
        thumbnail_url=obs.thumbnail_url,
        symptoms=obs.symptoms,
        location={
            "type": "Point",
            "coordinates": coords,
        },
        diagnosis=obs.diagnosis,
        confidence=obs.confidence,
        severity=normalize_severity(obs.severity),
        expert_status=obs.expert_status,
        submitted_at=obs.submitted_at,
        created_at=obs.created_at,
        updated_at=obs.updated_at,
        disease_metadata=disease_meta,
    )


def list_observations(
    db: Session,
    *,
    field_id: UUID | None = None,
    farmer_id: UUID | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[ObservationResponse]:
    """
    List observations with optional field_id filtering and pagination.
    """
    from sqlalchemy import select
    from geoalchemy2.shape import to_shape

    query = select(Observation).join(Field, Observation.field_id == Field.id)
    if farmer_id is not None:
        query = query.where(Field.farmer_id == farmer_id)
    if field_id is not None:
        query = query.where(Observation.field_id == field_id)
    query = query.limit(limit).offset(offset)

    records = db.execute(query).scalars().all()
    results = []
    for obs in records:
        pt = to_shape(obs.location) if hasattr(obs.location, "data") else None
        coords = [pt.x, pt.y] if pt else [76.4721, 9.2712]
        disease_meta = None
        if obs.diagnosis:
            try:
                disease_meta = get_disease_metadata(obs.diagnosis)
            except Exception:
                disease_meta = None

        results.append(
            ObservationResponse(
                id=obs.id,
                field_id=obs.field_id,
                crop=obs.crop,
                image_url=obs.image_url,
                thumbnail_url=obs.thumbnail_url,
                symptoms=obs.symptoms,
                location={
                    "type": "Point",
                    "coordinates": coords,
                },
                diagnosis=obs.diagnosis,
                confidence=obs.confidence,
                severity=normalize_severity(obs.severity),
                expert_status=obs.expert_status,
                submitted_at=obs.submitted_at,
                created_at=obs.created_at,
                updated_at=obs.updated_at,
                disease_metadata=disease_meta,
            )
        )
    return results