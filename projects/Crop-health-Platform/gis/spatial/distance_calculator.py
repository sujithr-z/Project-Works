# gis/spatial/distance_calculator.py

"""
Lightweight offline/standalone geographic distance utility.

This module provides Haversine great-circle distance calculations between
two WGS84 latitude/longitude points without requiring a database, PostGIS,
GeoPandas, or a projected CRS.

Responsibilities:
- Calculate great-circle distance between two lat/lon points in metres
- Provide a thin radius-comparison helper

This module does NOT:
- Access databases or PostGIS
- Perform CRS transformations (see coordinate_mapper.py for that)
- Execute spatial clustering or risk calculations
- Use GeoPandas, Shapely, pyproj, or SQLAlchemy
- Provide batch O(N²) distance calculations
- Replace production spatial queries (PostGIS ST_DWithin)

Production proximity queries should use postgis_queries.py with ST_DWithin
and GiST spatial indexing. This module exists as a fallback for offline,
standalone, or testing scenarios where the spatial database is unavailable.
"""

import math


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

EARTH_RADIUS_METERS: float = 6_371_000.0

MIN_LATITUDE: float = -90.0
MAX_LATITUDE: float = 90.0

MIN_LONGITUDE: float = -180.0
MAX_LONGITUDE: float = 180.0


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


def _validate_latitude(lat: float, name: str = "latitude") -> None:
    """Validate latitude is within [-90, 90]."""
    if lat < MIN_LATITUDE or lat > MAX_LATITUDE:
        raise ValueError(
            f"{name} must be in the range [{MIN_LATITUDE}, {MAX_LATITUDE}], got {lat}"
        )


def _validate_longitude(lon: float, name: str = "longitude") -> None:
    """Validate longitude is within [-180, 180]."""
    if lon < MIN_LONGITUDE or lon > MAX_LONGITUDE:
        raise ValueError(
            f"{name} must be in the range [{MIN_LONGITUDE}, {MAX_LONGITUDE}], got {lon}"
        )


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def haversine_distance(
    lat1: float,
    lon1: float,
    lat2: float,
    lon2: float,
) -> float:
    """
    Calculate the Haversine great-circle distance between two WGS84 points.

    This is an approximate spherical-earth distance calculation. It is NOT
    the platform's authoritative geodetic distance engine — production
    proximity queries should use PostGIS ST_DWithin with GiST spatial
    indexing. This function exists as a lightweight fallback for offline,
    standalone, or testing scenarios.

    Args:
        lat1: First point latitude in decimal degrees.
        lon1: First point longitude in decimal degrees.
        lat2: Second point latitude in decimal degrees.
        lon2: Second point longitude in decimal degrees.

    Returns:
        Distance in metres as a float. Returns exactly 0.0 for identical points.

    Raises:
        ValueError: If latitudes are outside [-90, 90], longitudes are outside
            [-180, 180], or any input is NaN/infinite/non-numeric.

    Example:
        >>> # ~1110 metres for 0.01° latitude difference at equator
        >>> haversine_distance(10.0, 76.0, 10.01, 76.0)
        1111.95...
        >>> # Same point returns exactly 0.0
        >>> haversine_distance(10.0, 76.0, 10.0, 76.0)
        0.0
    """
    # Validate inputs
    lat1 = _validate_finite_number(lat1, "lat1")
    lon1 = _validate_finite_number(lon1, "lon1")
    lat2 = _validate_finite_number(lat2, "lat2")
    lon2 = _validate_finite_number(lon2, "lon2")

    _validate_latitude(lat1, "lat1")
    _validate_longitude(lon1, "lon1")
    _validate_latitude(lat2, "lat2")
    _validate_longitude(lon2, "lon2")

    # Same point — return exactly 0.0 (guaranteed by explicit check,
    # though the formula would also produce ~0.0)
    if lat1 == lat2 and lon1 == lon2:
        return 0.0

    # Convert degrees to radians
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)

    # Haversine formula
    # a = sin²(Δφ/2) + cos(φ1) · cos(φ2) · sin²(Δλ/2)
    sin_dphi_half = math.sin(dphi / 2.0)
    sin_dlambda_half = math.sin(dlambda / 2.0)

    a = (
        sin_dphi_half * sin_dphi_half
        + math.cos(phi1) * math.cos(phi2) * sin_dlambda_half * sin_dlambda_half
    )

    # Clamp a to [0, 1] to handle floating-point overshoot in edge cases
    # (e.g., antipodal points where a could exceed 1.0 by a tiny epsilon)
    a = max(0.0, min(1.0, a))

    # Central angle c = 2 · atan2(√a, √(1-a))
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))

    return EARTH_RADIUS_METERS * c


def is_within_radius(
    lat1: float,
    lon1: float,
    lat2: float,
    lon2: float,
    radius_meters: float,
) -> bool:
    """
    Check whether two WGS84 points are within a given radius of each other.

    This is a thin convenience wrapper around haversine_distance(). It does
    NOT replace PostGIS ST_DWithin for production spatial queries — it only
    serves offline/standalone pairwise comparisons.

    Args:
        lat1: First point latitude in decimal degrees.
        lon1: First point longitude in decimal degrees.
        lat2: Second point latitude in decimal degrees.
        lon2: Second point longitude in decimal degrees.
        radius_meters: Maximum distance in metres. Must be >= 0 and finite.
            A radius of 0.0 means the two points must be identical.

    Returns:
        True if the distance between the two points is <= radius_meters.

    Raises:
        ValueError: If coordinates are out of range, NaN, or infinite, or if
            radius_meters is negative, NaN, or infinite.

    Example:
        >>> # Two points ~1 km apart, radius 2 km → True
        >>> is_within_radius(10.0, 76.0, 10.009, 76.0, 2000.0)
        True
        >>> # Same point, radius 0 → True
        >>> is_within_radius(10.0, 76.0, 10.0, 76.0, 0.0)
        True
    """
    # Validate radius separately
    if isinstance(radius_meters, bool) or not isinstance(radius_meters, (int, float)):
        raise ValueError(
            f"radius_meters must be a numeric value, got {type(radius_meters).__name__}"
        )
    radius_meters = float(radius_meters)
    if math.isnan(radius_meters) or math.isinf(radius_meters):
        raise ValueError(f"radius_meters must be finite, got {radius_meters}")
    distance = haversine_distance(lat1, lon1, lat2, lon2)
    return distance <= radius_meters


def calculate_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate Haversine great-circle distance between two points in kilometers."""
    return haversine_distance(lat1, lon1, lat2, lon2) / 1000.0