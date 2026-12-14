# backend/schemas/digital_twin.py

"""
Pydantic schemas for digital twin API responses.

These schemas define the request/response contracts for the digital twin API,
separating API concerns from service logic and database models.
"""

from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class DigitalTwinCurrentState(BaseModel):
    """Current state of the digital twin."""
    latest_observation: Optional[dict[str, Any]] = None
    latest_weather: Optional[dict[str, Any]] = None
    active_diseases: list[dict[str, Any]] = []


class DigitalTwinHistory(BaseModel):
    """Historical statistics for the digital twin."""
    observation_count: int = 0
    first_observed_at: Optional[datetime] = None
    last_observed_at: Optional[datetime] = None


class DigitalTwinResponse(BaseModel):
    """
    Response schema for the current digital twin state of a field.
    
    Contains field metadata, current state, and historical statistics.
    This is a computational response, not a database record.
    """
    field_id: UUID
    crop: Optional[str] = None
    location: Optional[dict[str, Any]] = None  # GeoJSON Point
    boundary: Optional[dict[str, Any]] = None  # GeoJSON Polygon
    current_state: DigitalTwinCurrentState
    history: DigitalTwinHistory
    updated_at: Optional[datetime] = None


class DigitalTwinObservation(BaseModel):
    """Observation data point in the digital twin history."""
    observation_id: UUID
    diagnosis: Optional[str] = None
    confidence: Optional[float] = None
    severity: Optional[str] = None
    submitted_at: datetime
    location: Optional[dict[str, Any]] = None  # GeoJSON Point


class DigitalTwinWeather(BaseModel):
    """Weather data point in the digital twin history."""
    observed_at: datetime
    temperature_c: Optional[float] = None
    relative_humidity: Optional[float] = None
    rainfall_mm: Optional[float] = None
    wind_speed_mps: Optional[float] = None
    leaf_wetness: Optional[bool] = None


class DigitalTwinHistoryResponse(BaseModel):
    """
    Response schema for the historical digital twin data of a field.
    
    Contains time-series observations and weather data within a specified range.
    """
    field_id: UUID
    from_: datetime  # 'from' is a Python keyword, so we use from_
    until: datetime
    observations: list[DigitalTwinObservation] = []
    weather: list[DigitalTwinWeather] = []

    model_config = ConfigDict(populate_by_name=True)