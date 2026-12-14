# backend/services/field_service.py

"""
Field-domain service layer for the Crop Health Surveillance Platform.

This module provides business-logic operations for field management, sitting
between the FastAPI routes (backend/api/routes/fields.py) and the SQLAlchemy
field model. It owns transaction decisions (commit/rollback) for field writes
but does NOT own session lifecycle (that belongs to get_db()).

Responsibilities:
- Validate field ownership/access (farmer_id checks)
- Create, retrieve, list, and update fields
- Convert GeoJSON spatial input to PostGIS geometry representations
- Enforce domain constraints beyond Pydantic schema validation

This module does NOT:
- Create or close database sessions
- Perform GIS calculations (distance, clustering, risk)
- Handle HTTP requests or FastAPI dependencies
- Generate advisories or notifications
"""

from typing import Optional
from uuid import UUID

from geoalchemy2 import WKTElement
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from backend.models.farmer import Farmer
from backend.models.field import Field
from backend.schemas.field import FieldCreate, FieldUpdate


# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------

class FieldServiceError(Exception):
    """Base exception for field service failures."""
    pass


class FieldNotFoundError(FieldServiceError):
    """The requested field does not exist or does not belong to the farmer."""
    pass


class FieldValidationError(FieldServiceError):
    """Field data failed domain-level validation."""
    pass


# ---------------------------------------------------------------------------
# Spatial Conversion Helpers
# ---------------------------------------------------------------------------

def _geojson_point_to_wkt_element(point) -> WKTElement:
    """
    Convert a Pydantic GeoJSONPoint to a GeoAlchemy2 WKTElement.
    
    GeoJSONPoint has coordinates as (longitude, latitude) tuple.
    PostGIS WKT format: POINT(lon lat)
    """
    lon, lat = point.coordinates
    wkt = f"POINT({lon} {lat})"
    return WKTElement(wkt, srid=4326)


def _geojson_polygon_to_wkt_element(polygon) -> WKTElement:
    """
    Convert a Pydantic GeoJSONPolygon to a GeoAlchemy2 WKTElement.
    
    GeoJSONPolygon has coordinates as list of rings, where each ring is
    a list of (longitude, latitude) tuples. The first ring is the exterior.
    PostGIS WKT format: POLYGON((lon1 lat1, lon2 lat2, ...))
    """
    if not polygon.coordinates or not polygon.coordinates[0]:
        raise FieldValidationError("Polygon must have at least one ring with coordinates.")
    
    # Take the first (exterior) ring
    exterior_ring = polygon.coordinates[0]
    coords_str = ", ".join(f"{lon} {lat}" for lon, lat in exterior_ring)
    wkt = f"POLYGON(({coords_str}))"
    return WKTElement(wkt, srid=4326)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def create_field(
    session: Session,
    farmer_id: UUID,
    data: FieldCreate,
) -> Field:
    """
    Create a new field for the specified farmer.
    
    Args:
        session: Injected SQLAlchemy session.
        farmer_id: UUID of the farmer who will own the field (from auth context).
        data: FieldCreate schema with field details.
    
    Returns:
        Field: The newly created field ORM object.
    
    Raises:
        FieldValidationError: If the farmer does not exist or spatial data is invalid.
        SQLAlchemyError: If database operation fails.
    """
    # 1. Verify farmer exists
    farmer = session.get(Farmer, farmer_id)
    if farmer is None:
        raise FieldValidationError(f"Farmer with id {farmer_id} does not exist.")
    
    # 2. Convert spatial data to PostGIS geometry representations
    try:
        location_geom = _geojson_point_to_wkt_element(data.location)
        boundary_geom = None
        if data.boundary is not None:
            boundary_geom = _geojson_polygon_to_wkt_element(data.boundary)
    except Exception as e:
        raise FieldValidationError(f"Invalid spatial geometry: {e}") from e
    
    # 3. Construct Field ORM object
    # Use the farmer_id parameter (from auth context), not data.farmer_id
    field = Field(
        farmer_id=farmer_id,
        name=data.name,
        location=location_geom,
        boundary=boundary_geom,
        crop_id=data.crop_id,
        crop_name=data.crop_name,
        variety=data.variety,
        planting_date=data.planting_date,
    )
    
    # 4. Persist with transaction ownership
    try:
        session.add(field)
        session.commit()
        session.refresh(field)
    except SQLAlchemyError:
        session.rollback()
        raise
    
    return field


def get_field(
    session: Session,
    field_id: UUID,
    farmer_id: Optional[UUID] = None,
) -> Field:
    """
    Retrieve a field by ID, optionally scoped to a specific farmer.
    
    Args:
        session: Injected SQLAlchemy session.
        field_id: UUID of the field to retrieve.
        farmer_id: Optional UUID to enforce ownership check.
    
    Returns:
        Field: The requested field ORM object.
    
    Raises:
        FieldNotFoundError: If the field does not exist or does not belong to farmer_id.
    """
    # Build query with optional farmer_id filter
    query = select(Field).where(Field.id == field_id)
    if farmer_id is not None:
        query = query.where(Field.farmer_id == farmer_id)
    
    result = session.execute(query).scalar_one_or_none()
    
    if result is None:
        if farmer_id is not None:
            raise FieldNotFoundError(
                f"Field {field_id} not found or does not belong to farmer {farmer_id}."
            )
        else:
            raise FieldNotFoundError(f"Field {field_id} not found.")
    
    return result


def list_fields(
    session: Session,
    farmer_id: UUID,
) -> list[Field]:
    """
    List all fields owned by the specified farmer.
    
    Args:
        session: Injected SQLAlchemy session.
        farmer_id: UUID of the farmer whose fields to list.
    
    Returns:
        list[Field]: List of field ORM objects, ordered by created_at DESC.
    """
    query = (
        select(Field)
        .where(Field.farmer_id == farmer_id)
        .order_by(Field.created_at.desc())
    )
    
    result = session.execute(query).scalars().all()
    return list(result)


def update_field(
    session: Session,
    field_id: UUID,
    farmer_id: UUID,
    data: FieldUpdate,
) -> Field:
    """
    Update an existing field owned by the specified farmer.
    
    Uses PATCH-style semantics: only fields explicitly set in the update
    payload are modified. Unset fields remain unchanged.
    
    Args:
        session: Injected SQLAlchemy session.
        field_id: UUID of the field to update.
        farmer_id: UUID of the farmer who owns the field (ownership check).
        data: FieldUpdate schema with partial update data.
    
    Returns:
        Field: The updated field ORM object.
    
    Raises:
        FieldNotFoundError: If the field does not exist or does not belong to farmer_id.
        FieldValidationError: If spatial data is invalid.
        SQLAlchemyError: If database operation fails.
    """
    # 1. Fetch the field with ownership check
    field = get_field(session, field_id, farmer_id)
    
    # 2. Extract only the fields that were explicitly set in the update
    update_data = data.model_dump(exclude_unset=True)
    
    # 3. Apply updates, converting spatial data if present
    if "location" in update_data and update_data["location"] is not None:
        try:
            field.location = _geojson_point_to_wkt_element(update_data["location"])
        except Exception as e:
            raise FieldValidationError(f"Invalid location geometry: {e}") from e
    
    if "boundary" in update_data:
        if update_data["boundary"] is not None:
            try:
                field.boundary = _geojson_polygon_to_wkt_element(update_data["boundary"])
            except Exception as e:
                raise FieldValidationError(f"Invalid boundary geometry: {e}") from e
        else:
            field.boundary = None
    
    # Apply non-spatial fields
    if "name" in update_data:
        field.name = update_data["name"]
    if "crop_id" in update_data:
        field.crop_id = update_data["crop_id"]
    if "crop_name" in update_data:
        field.crop_name = update_data["crop_name"]
    if "variety" in update_data:
        field.variety = update_data["variety"]
    if "planting_date" in update_data:
        field.planting_date = update_data["planting_date"]
    
    # 4. Commit the transaction
    try:
        session.commit()
        session.refresh(field)
    except SQLAlchemyError:
        session.rollback()
        raise
    
    return field