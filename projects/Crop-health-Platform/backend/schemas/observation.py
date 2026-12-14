from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from backend.schemas.field import GeoJSONPoint, FieldSummary, FieldDetailResponse


class ObservationBase(BaseModel):
    field_id: UUID
    crop: str = Field(..., max_length=120)
    image_url: str
    thumbnail_url: str | None = None
    symptoms: str | None = None
    location: GeoJSONPoint


class ObservationCreate(ObservationBase):
    pass


class ObservationUpdate(BaseModel):
    """
    Only symptoms can be updated via this schema. 
    Diagnosis, confidence, severity, and expert_status are managed 
    exclusively by the expert-validation workflow.
    """
    symptoms: str | None = None


class ObservationResponse(ObservationBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    diagnosis: str | None = None
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    severity: Literal["Low", "Moderate", "High", "Severe"] | None = None
    expert_status: str
    submitted_at: datetime
    created_at: datetime
    updated_at: datetime
    
    # Populated by the service layer from knowledge_base.get_disease_metadata(), 
    # not stored in the database. Mirrors the existing return shape.
    disease_metadata: dict[str, Any] | None = None


class ObservationDetailResponse(ObservationResponse):
    field: FieldSummary | None = None


class ObservationSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    diagnosis: str | None
    submitted_at: datetime


# Resolve the forward reference in field.py now that ObservationSummary is defined.
# This prevents any runtime validation errors when FieldDetailResponse is instantiated.
FieldDetailResponse.model_rebuild()