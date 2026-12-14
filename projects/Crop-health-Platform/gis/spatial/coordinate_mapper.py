# gis/spatial/coordinate_mapper.py

"""
Coordinate reference system (CRS) transformation utility for the GIS subsystem.

This module provides pure coordinate transformation between WGS84 geographic
coordinates (EPSG:4326) and the Kerala-specific UTM Zone 43N projected CRS
(EPSG:32643), where distances, areas, buffers, and spatial calculations can
be expressed in meters.

Responsibilities:
- Transform WGS84 lat/lon to UTM 43N x/y meters
- Transform projected x/y back to WGS84 lat/lon
- Validate input coordinates and EPSG codes

This module does NOT:
- Access databases or PostGIS
- Perform EXIF parsing or image processing
- Execute clustering, risk calculations, or spatial analysis
- Use GeoPandas, Shapely, or SQLAlchemy
- Auto-select UTM zones based on longitude

V1.1 is locked to the Kerala deployment region (UTM Zone 43N / EPSG:32643).
"""

import math
from functools import lru_cache
from typing import Tuple

from pyproj import Transformer


# ---------------------------------------------------------------------------
# CRS constants
# ---------------------------------------------------------------------------

WGS84_EPSG: int = 4326
KERALA_UTM_EPSG: int = 32643


# ---------------------------------------------------------------------------
# Module-level transformer instances (constructed once, reused forever)
# ---------------------------------------------------------------------------

# WGS84 → Kerala UTM 43N
# always_xy=True ensures x=longitude, y=latitude for geographic CRS input,
# and x=easting, y=northing for projected CRS output.
_WGS84_TO_UTM_TRANSFORMER: Transformer = Transformer.from_crs(
    WGS84_EPSG,
    KERALA_UTM_EPSG,
    always_xy=True,
)


@lru_cache(maxsize=None)
def _get_reverse_transformer(source_epsg: int) -> Transformer:
    """
    Return a cached Transformer for source_epsg → WGS84.

    Uses lru_cache so each unique source_epsg produces exactly one
    Transformer instance, avoiding per-call construction overhead.
    """
    return Transformer.from_crs(
        source_epsg,
        WGS84_EPSG,
        always_xy=True,
    )


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------


def _validate_finite_number(value, name: str) -> float:
    """
    Validate that a value is a finite numeric (not NaN, not infinite).
    Returns the value as a float.
    Raises ValueError if invalid.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(
            f"{name} must be a numeric value, got {type(value).__name__}"
        )
    if math.isnan(value) or math.isinf(value):
        raise ValueError(f"{name} must be finite, got {value}")
    return float(value)


def _validate_latitude(lat: float) -> None:
    """Validate latitude is within [-90, 90]."""
    if lat < -90.0 or lat > 90.0:
        raise ValueError(
            f"latitude must be in the range [-90, 90], got {lat}"
        )


def _validate_longitude(lon: float) -> None:
    """Validate longitude is within [-180, 180]."""
    if lon < -180.0 or lon > 180.0:
        raise ValueError(
            f"longitude must be in the range [-180, 180], got {lon}"
        )


def _validate_source_epsg(source_epsg) -> int:
    """Validate source_epsg is an integer (not a bool)."""
    if isinstance(source_epsg, bool) or not isinstance(source_epsg, int):
        raise ValueError(
            f"source_epsg must be an integer, got {type(source_epsg).__name__}"
        )
    return source_epsg


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def to_metric(lat: float, lon: float) -> Tuple[float, float]:
    """
    Transform WGS84 geographic coordinates (EPSG:4326) to Kerala UTM 43N
    (EPSG:32643) projected coordinates in meters.

    Args:
        lat: Latitude in decimal degrees (WGS84). Must be in [-90, 90].
        lon: Longitude in decimal degrees (WGS84). Must be in [-180, 180].

    Returns:
        (x, y) tuple where x = easting (meters) and y = northing (meters)
        in EPSG:32643 (UTM Zone 43N).

    Raises:
        ValueError: If lat/lon are out of range, NaN, infinite, or non-numeric.

    Example:
        >>> x, y = to_metric(9.9312, 76.2673)
        >>> # x ≈ 197xxx meters, y ≈ 109xxxx meters (Kerala, UTM 43N)
    """
    # Validate inputs
    lat = _validate_finite_number(lat, "latitude")
    lon = _validate_finite_number(lon, "longitude")
    _validate_latitude(lat)
    _validate_longitude(lon)

    # Public API is (lat, lon), but pyproj with always_xy=True expects
    # (longitude, latitude) for geographic CRS input.
    x, y = _WGS84_TO_UTM_TRANSFORMER.transform(lon, lat)
    return (float(x), float(y))


def to_wgs84(x: float, y: float, source_epsg: int) -> Tuple[float, float]:
    """
    Transform projected coordinates from a source CRS back to WGS84
    geographic coordinates (EPSG:4326).

    Args:
        x: Easting or x-coordinate in the source CRS.
        y: Northing or y-coordinate in the source CRS.
        source_epsg: EPSG code of the source projected CRS (e.g., 32643).
            Must be a valid integer recognized by the PROJ database.

    Returns:
        (lat, lon) tuple in decimal degrees (WGS84).

    Raises:
        ValueError: If x/y are NaN/infinite/non-numeric, or source_epsg
            is not an integer.
        pyproj.exceptions.ProjError: If source_epsg is not a recognized CRS.

    Example:
        >>> lat, lon = to_wgs84(200000.0, 1100000.0, 32643)
        >>> # lat ≈ 9.93, lon ≈ 76.27 (Kerala)
    """
    # Validate inputs
    x = _validate_finite_number(x, "x")
    y = _validate_finite_number(y, "y")
    source_epsg = _validate_source_epsg(source_epsg)

    # Get cached transformer for this source_epsg → WGS84
    transformer = _get_reverse_transformer(source_epsg)

    # With always_xy=True, transformer.transform expects (x, y) for projected
    # CRS input and returns (longitude, latitude) for geographic CRS output.
    lon, lat = transformer.transform(x, y)
    return (float(lat), float(lon))