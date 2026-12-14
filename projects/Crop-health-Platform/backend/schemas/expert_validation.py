# backend/schemas/expert_validation.py

"""
Pydantic schemas for the Expert Validation workflow.
"""

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ExpertValidationCreate(BaseModel):
    """Payload for submitting an expert validation decision."""
    observation_id: UUID = Field(
        ...,
        description="UUID of the observation being validated",
    )
    decision: Literal["validated", "rejected", "retest", "confirmed", "corrected"] = Field(
        ...,
        description="Validation decision (validated/rejected/retest or confirmed/corrected)",
    )
    confidence_override: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Optional expert confidence override",
    )
    corrected_diagnosis: Optional[str] = Field(
        default=None,
        max_length=160,
        description="Corrected diagnosis name if decision is corrected/re-diagnosed",
    )
    notes: Optional[str] = Field(
        default=None,
        description="Agronomic notes, advisory guidance, or commentary",
    )


class ExpertValidationResponse(BaseModel):
    """Response returned when an expert decision is recorded."""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    observation_id: UUID
    validator_id: UUID
    status: str
    decision: Optional[str] = None
    confidence_override: Optional[float] = None
    corrected_diagnosis: Optional[str] = None
    notes: Optional[str] = None
    validated_at: datetime
    created_at: Optional[datetime] = None


class ExpertReviewQueueItem(BaseModel):
    """Item in the expert review queue."""
    model_config = ConfigDict(from_attributes=True, extra="allow")

    observation_id: UUID
    priority_event_id: Optional[UUID] = None
    field_id: Optional[UUID] = None
    farmer_id: Optional[UUID] = None
    crop_type: Optional[str] = None
    crop: Optional[str] = None
    diagnosis: Optional[str] = None
    disease: Optional[str] = None
    confidence: Optional[float] = None
    severity: Optional[str] = None
    coverage: Optional[float] = None
    image_path: Optional[str] = None
    image_url: Optional[str] = None
    thumbnail_url: Optional[str] = None
    submitted_at: Optional[datetime] = None
    risk_score: Optional[float] = None
    event_type: Optional[str] = None
    validation_status: Optional[str] = "pending"
