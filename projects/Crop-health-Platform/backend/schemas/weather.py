from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from backend.schemas.field import GeoJSONPoint


class WeatherObservationBase(BaseModel):
    field_id: UUID | None = None
    location: GeoJSONPoint
    observed_at: datetime
    temperature_c: float | None = None
    relative_humidity: float | None = Field(default=None, ge=0.0, le=100.0)
    rainfall_mm: float | None = Field(default=None, ge=0.0)
    wind_speed_mps: float | None = Field(default=None, ge=0.0)
    leaf_wetness: bool | None = None
    source: str


class WeatherObservationCreate(WeatherObservationBase):
    pass


class WeatherObservationResponse(WeatherObservationBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    created_at: datetime