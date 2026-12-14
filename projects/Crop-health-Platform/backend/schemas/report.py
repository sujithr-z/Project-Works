# backend/schemas/report.py

"""
Pydantic schemas for field report API responses.

These schemas define the read-only projection of existing operational data
(field, observation, weather, priority_event, expert_validation) into a
cohesive report structure. Reports are computational responses, not database
records — there is no `report` table in the seven-table schema.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class FieldReportPeriod(BaseModel):
    """Time range covered by the report."""
    start: datetime
    end: datetime


class DiagnosisDistribution(BaseModel):
    """Count of observations per diagnosis within the report period."""
    diagnosis: Optional[str]  # None represents observations with no diagnosis
    count: int


class SeverityDistribution(BaseModel):
    """Count of observations per severity tier within the report period."""
    severity: Optional[str]  # None represents observations with no severity
    count: int


class ObservationSummary(BaseModel):
    """Summary of observations for the field within the report period."""
    total_count: int = 0
    validated_count: int = 0
    pending_count: int = 0
    diagnosis_distribution: list[DiagnosisDistribution] = []
    severity_distribution: list[SeverityDistribution] = []


class WeatherSummary(BaseModel):
    """Summary of weather observations for the field within the report period."""
    observation_count: int = 0
    latest_observed_at: Optional[datetime] = None
    latest_temperature_c: Optional[float] = None
    latest_relative_humidity: Optional[float] = None
    latest_rainfall_mm: Optional[float] = None
    latest_wind_speed_mps: Optional[float] = None
    latest_leaf_wetness: Optional[bool] = None


class PriorityEventSummary(BaseModel):
    """Summary of surveillance priority events for the field within the report period."""
    total_count: int = 0
    active_count: int = 0
    resolved_count: int = 0
    dismissed_count: int = 0
    highest_risk_score: Optional[float] = None


class ExpertValidationSummary(BaseModel):
    """Summary of expert validations for the field within the report period."""
    total_count: int = 0
    validated_count: int = 0
    rejected_count: int = 0
    retest_count: int = 0


class FieldReportResponse(BaseModel):
    """
    Response schema for a field health/surveillance report.

    This is a read-only projection of existing operational data. It does not
    represent a persistent database record — there is no `report` table.
    """
    field_id: UUID
    field_name: str
    crop: Optional[str] = None
    location: Optional[dict] = None  # GeoJSON Point
    boundary: Optional[dict] = None  # GeoJSON Polygon
    period: FieldReportPeriod
    observation_summary: ObservationSummary
    weather_summary: WeatherSummary
    priority_event_summary: PriorityEventSummary
    expert_validation_summary: ExpertValidationSummary
    generated_at: datetime