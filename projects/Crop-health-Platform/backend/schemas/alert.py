# backend/schemas/alert.py

"""
Pydantic schemas for surveillance alert operations.

These schemas define the request/response contracts for the alert API,
separating API concerns from database models and service logic.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class AlertResponse(BaseModel):
    """
    Response schema for a surveillance alert (priority_event).
    
    Contains the full priority event data with observation enrichment.
    This represents a detected hotspot/surveillance event, not a notification.
    """
    model_config = ConfigDict(from_attributes=True)

    # Priority event fields (from priority_event table)
    id: UUID
    observation_id: UUID
    event_type: str
    risk_score: float
    spatial_score: Optional[float]
    weather_score: Optional[float]
    confidence_score: Optional[float]
    severity_score: Optional[float]
    case_count: int
    radius_km: float
    window_days: int
    location: dict  # GeoJSON Point
    status: str
    detected_at: datetime
    resolved_at: Optional[datetime]
    
    # Observation enrichment (joined from observation table)
    crop: Optional[str]
    diagnosis: Optional[str]
    confidence: Optional[float]
    severity: Optional[str]
    observation_location: Optional[dict]  # GeoJSON Point from observation
    
    # Field enrichment (joined through observation → field)
    field_id: Optional[UUID]
    field_name: Optional[str]
    
    # Farmer enrichment (joined through field → farmer)
    farmer_id: Optional[UUID]
    farmer_name: Optional[str]


class AlertStatusUpdate(BaseModel):
    """
    Request schema for updating an alert's status.
    
    Only allows transitioning to 'resolved' or 'dismissed'.
    The 'active' status is system-generated and cannot be set manually.
    """
    status: str = Field(
        ...,
        description="New status: 'resolved' or 'dismissed'",
    )

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        """Ensure status is one of the allowed terminal states."""
        allowed = {"resolved", "dismissed"}
        if v not in allowed:
            raise ValueError(
                f"status must be one of {sorted(allowed)}, got '{v}'. "
                f"The 'active' status is system-generated and cannot be set manually."
            )
        return v