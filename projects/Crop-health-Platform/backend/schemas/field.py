from datetime import date, datetime
from typing import Any, Literal, Tuple, TYPE_CHECKING
from uuid import UUID
import struct
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


def _parse_wkb_point(raw_wkb) -> tuple[float, float] | None:
    try:
        data = bytes(raw_wkb.data) if hasattr(raw_wkb, 'data') else bytes.fromhex(str(raw_wkb))
        byte_order = '<' if data[0] == 1 else '>'
        geom_type = struct.unpack(f'{byte_order}I', data[1:5])[0]
        offset = 5
        if geom_type & 0x20000000:
            offset += 4  # skip srid
        x, y = struct.unpack(f'{byte_order}dd', data[offset:offset+16])
        return (float(x), float(y))
    except Exception:
        return None


class GeoJSONPoint(BaseModel):
    type: Literal["Point"] = "Point"
    coordinates: Tuple[float, float]

    @model_validator(mode='before')
    @classmethod
    def parse_from_raw(cls, data: Any) -> Any:
        if isinstance(data, dict):
            return data
        if hasattr(data, 'data') or isinstance(data, (bytes, str)):
            coords = _parse_wkb_point(data)
            if coords:
                return {"type": "Point", "coordinates": coords}
        return data

    @field_validator('coordinates')
    @classmethod
    def validate_coordinates(cls, v: Tuple[float, float]) -> Tuple[float, float]:
        lon, lat = v
        if not (-180.0 <= lon <= 180.0):
            raise ValueError('Longitude must be between -180 and 180')
        if not (-90.0 <= lat <= 90.0):
            raise ValueError('Latitude must be between -90 and 90')
        return v


class GeoJSONPolygon(BaseModel):
    type: Literal["Polygon"] = "Polygon"
    coordinates: list[list[Tuple[float, float]]]

    @model_validator(mode='before')
    @classmethod
    def parse_from_raw(cls, data: Any) -> Any:
        if isinstance(data, dict):
            return data
        return data



class FieldBase(BaseModel):
    name: str = Field(..., max_length=120)
    location: GeoJSONPoint
    boundary: GeoJSONPolygon | None = None
    crop_id: str | None = Field(default=None, max_length=100)
    crop_name: str | None = Field(default=None, max_length=120)
    variety: str | None = Field(default=None, max_length=120)
    planting_date: date | None = None


class FieldCreate(FieldBase):
    # NOTE: The service layer should verify/derive farmer_id from the authenticated 
    # user context (e.g., JWT claims) rather than trusting the client-supplied value blindly.
    farmer_id: UUID


class FieldUpdate(BaseModel):
    """
    PATCH-style update schema. 
    NOTE for service layer: Use `model_dump(exclude_unset=True)` to distinguish 
    between fields omitted from the request and fields explicitly set to null.
    """
    name: str | None = None
    location: GeoJSONPoint | None = None
    boundary: GeoJSONPolygon | None = None
    crop_id: str | None = None
    crop_name: str | None = None
    variety: str | None = None
    planting_date: date | None = None


class FieldResponse(FieldBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    farmer_id: UUID
    created_at: datetime
    updated_at: datetime


class FieldSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    name: str
    crop_name: str | None
    variety: str | None


class FieldDetailResponse(FieldResponse):
    # Forward reference string resolved via model_rebuild() in observation.py
    observations: list["ObservationSummary"] = []