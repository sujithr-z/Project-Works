# gis/spatial/postgis_queries.py

"""
PostGIS spatial queries for the Crop Health surveillance platform.

This module contains optimized raw SQL for spatial proximity and density
clustering operations, using PostGIS functions (ST_DWithin, ST_ClusterDBSCAN,
ST_Transform, ST_Distance, ST_AsGeoJSON) against the observation table's
geometry(Point, 4326) column.

Key design decisions:
- Stored geometries are EPSG:4326 (degrees), but metric operations require
  EPSG:32643 (UTM Zone 43N, meters). All metric predicates use ST_Transform.
- The existing GiST index on observation.location (EPSG:4326) is used as a
  bounding-box candidate prefilter via ST_Expand + && operator, followed by
  the authoritative metric ST_DWithin test.
- Sessions are always injected by callers — this module never creates its own.
- Results are returned as plain Python dicts, never as SQLAlchemy Row or
  ORM objects.

This module does NOT:
- Create database sessions
- Import ORM models
- Perform Haversine calculations
- Perform risk scoring or hotspot triggering
- Generate advisories
- Render maps or GeoJSON for frontend consumption
"""

from typing import Any, Optional

from sqlalchemy import text


# ---------------------------------------------------------------------------
# Internal constants
# ---------------------------------------------------------------------------

KERALA_UTM_EPSG: int = 32643
DEFAULT_RADIUS_METERS: float = 15_000.0
DEFAULT_LOOKBACK_DAYS: int = 7
DEFAULT_MIN_POINTS: int = 2
DEFAULT_LIMIT: int = 1000

# Conservative conversion factor: 1 degree latitude ≈ 111,320 meters.
# Used only for the bounding-box index prefilter (ST_Expand), never as
# the authoritative distance metric.
_METERS_PER_DEGREE: float = 111_320.0


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------


def _validate_latitude(latitude: float) -> None:
    """Validate latitude is within [-90, 90]."""
    if isinstance(latitude, bool) or not isinstance(latitude, (int, float)):
        raise ValueError(f"latitude must be numeric, got {type(latitude).__name__}")
    if latitude < -90.0 or latitude > 90.0:
        raise ValueError(f"latitude must be in [-90, 90], got {latitude}")


def _validate_longitude(longitude: float) -> None:
    """Validate longitude is within [-180, 180]."""
    if isinstance(longitude, bool) or not isinstance(longitude, (int, float)):
        raise ValueError(f"longitude must be numeric, got {type(longitude).__name__}")
    if longitude < -180.0 or longitude > 180.0:
        raise ValueError(f"longitude must be in [-180, 180], got {longitude}")


def _validate_radius(radius_meters: float) -> None:
    """Validate radius_meters is positive."""
    if isinstance(radius_meters, bool) or not isinstance(radius_meters, (int, float)):
        raise ValueError(
            f"radius_meters must be numeric, got {type(radius_meters).__name__}"
        )
    if radius_meters <= 0:
        raise ValueError(f"radius_meters must be > 0, got {radius_meters}")


def _validate_limit(limit: int) -> None:
    """Validate limit is positive."""
    if isinstance(limit, bool) or not isinstance(limit, int):
        raise ValueError(f"limit must be an integer, got {type(limit).__name__}")
    if limit <= 0:
        raise ValueError(f"limit must be > 0, got {limit}")


def _validate_lookback_days(lookback_days: int) -> None:
    """Validate lookback_days is positive."""
    if isinstance(lookback_days, bool) or not isinstance(lookback_days, int):
        raise ValueError(
            f"lookback_days must be an integer, got {type(lookback_days).__name__}"
        )
    if lookback_days <= 0:
        raise ValueError(f"lookback_days must be > 0, got {lookback_days}")


def _validate_min_points(min_points: int) -> None:
    """Validate min_points is >= 2 (DBSCAN requirement)."""
    if isinstance(min_points, bool) or not isinstance(min_points, int):
        raise ValueError(
            f"min_points must be an integer, got {type(min_points).__name__}"
        )
    if min_points < 2:
        raise ValueError(f"min_points must be >= 2, got {min_points}")


def _rows_to_dicts(result) -> list[dict[str, Any]]:
    """Convert SQLAlchemy Result rows to plain Python dicts."""
    return [dict(row) for row in result.mappings()]


# ---------------------------------------------------------------------------
# SQL templates
# ---------------------------------------------------------------------------

_FIND_WITHIN_RADIUS_SQL = """
WITH reference AS (
    SELECT ST_SetSRID(ST_MakePoint(:longitude, :latitude), 4326) AS geom
)
SELECT
    o.id AS observation_id,
    o.field_id,
    o.diagnosis,
    o.confidence,
    o.severity,
    o.submitted_at,
    ST_Distance(
        ST_Transform(o.location, :target_srid),
        ST_Transform(reference.geom, :target_srid)
    ) AS distance_meters
FROM observation AS o
CROSS JOIN reference
WHERE o.location IS NOT NULL
  AND o.location && ST_Expand(reference.geom, :search_radius_degrees)
  AND ST_DWithin(
      ST_Transform(o.location, :target_srid),
      ST_Transform(reference.geom, :target_srid),
      :radius_meters
  )
  AND (:since IS NULL OR o.submitted_at >= :since)
  AND (:until IS NULL OR o.submitted_at < :until)
  AND (:diagnosis IS NULL OR o.diagnosis = :diagnosis)
  AND (:exclude_observation_id IS NULL OR o.id <> :exclude_observation_id)
ORDER BY distance_meters ASC
LIMIT :limit
"""

_FIND_NEIGHBORS_SQL = """
WITH target AS (
    SELECT id, diagnosis, location, submitted_at
    FROM observation
    WHERE id = :observation_id
)
SELECT
    o.id AS observation_id,
    o.field_id,
    o.diagnosis,
    o.confidence,
    o.severity,
    o.submitted_at,
    ST_Distance(
        ST_Transform(o.location, :target_srid),
        ST_Transform(t.location, :target_srid)
    ) AS distance_meters
FROM observation AS o
CROSS JOIN target AS t
WHERE o.id <> t.id
  AND o.location IS NOT NULL
  AND o.submitted_at >= t.submitted_at - (:lookback_days * INTERVAL '1 day')
  AND (:same_diagnosis = FALSE OR o.diagnosis = t.diagnosis)
  AND o.location && ST_Expand(t.location, :search_radius_degrees)
  AND ST_DWithin(
      ST_Transform(o.location, :target_srid),
      ST_Transform(t.location, :target_srid),
      :radius_meters
  )
ORDER BY distance_meters ASC
"""

_CLUSTER_RECENT_SQL = """
WITH recent_observations AS (
    SELECT
        o.id,
        o.field_id,
        o.diagnosis,
        o.confidence,
        o.severity,
        o.submitted_at,
        o.location,
        ST_Transform(o.location, :target_srid) AS metric_location
    FROM observation AS o
    WHERE o.submitted_at >= :since
      AND (:until IS NULL OR o.submitted_at < :until)
      AND o.location IS NOT NULL
),
clustered AS (
    SELECT
        id AS observation_id,
        field_id,
        diagnosis,
        confidence,
        severity,
        submitted_at,
        location,
        ST_ClusterDBSCAN(metric_location, :radius_meters, :min_points) OVER (
            PARTITION BY diagnosis
        ) AS cluster_id
    FROM recent_observations
)
SELECT
    observation_id,
    field_id,
    diagnosis,
    confidence,
    severity,
    submitted_at,
    ST_AsGeoJSON(location)::json AS location,
    cluster_id
FROM clustered
WHERE cluster_id IS NOT NULL
ORDER BY diagnosis, cluster_id, submitted_at
"""


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def find_observations_within_radius(
    session,
    latitude: float,
    longitude: float,
    radius_meters: float,
    *,
    since: Optional[Any] = None,
    until: Optional[Any] = None,
    diagnosis: Optional[str] = None,
    exclude_observation_id: Optional[Any] = None,
    limit: int = DEFAULT_LIMIT,
) -> list[dict[str, Any]]:
    """
    Find observations within a metric radius of a WGS84 reference point.

    Uses a two-stage filter:
      1. Bounding-box prefilter via ST_Expand + && (uses GiST index on
         observation.location in EPSG:4326).
      2. Authoritative metric test via ST_DWithin on geometries transformed
         to EPSG:32643 (UTM Zone 43N, meters).

    Args:
        session: Injected SQLAlchemy Session.
        latitude: Reference point latitude in decimal degrees (WGS84).
        longitude: Reference point longitude in decimal degrees (WGS84).
        radius_meters: Search radius in meters (must be > 0).
        since: Optional lower bound on submitted_at (inclusive).
        until: Optional upper bound on submitted_at (exclusive).
        diagnosis: Optional disease label filter.
        exclude_observation_id: Optional observation ID to exclude (e.g. self).
        limit: Maximum number of results to return (default 1000).

    Returns:
        List of dicts with keys:
            observation_id, field_id, diagnosis, confidence, severity,
            submitted_at, distance_meters
        Ordered by distance_meters ASC.

    Raises:
        ValueError: If latitude/longitude/radius/limit are out of range.
        SQLAlchemyError: Propagated from database/PostGIS failures.
    """
    _validate_latitude(latitude)
    _validate_longitude(longitude)
    _validate_radius(radius_meters)
    _validate_limit(limit)

    search_radius_degrees = radius_meters / _METERS_PER_DEGREE

    params = {
        "latitude": float(latitude),
        "longitude": float(longitude),
        "radius_meters": float(radius_meters),
        "search_radius_degrees": float(search_radius_degrees),
        "target_srid": KERALA_UTM_EPSG,
        "since": since,
        "until": until,
        "diagnosis": diagnosis,
        "exclude_observation_id": exclude_observation_id,
        "limit": int(limit),
    }

    result = session.execute(text(_FIND_WITHIN_RADIUS_SQL), params)
    return _rows_to_dicts(result)


def find_observation_neighbors(
    session,
    observation_id: Any,
    *,
    radius_meters: float = DEFAULT_RADIUS_METERS,
    lookback_days: int = DEFAULT_LOOKBACK_DAYS,
    same_diagnosis: bool = True,
) -> list[dict[str, Any]]:
    """
    Find observations near a target observation within a temporal window.

    Implements the surveillance primitive: "What observations occurred near
    this observation during the lookback window?"

    Uses the same two-stage spatial filter (bounding-box prefilter + metric
    ST_DWithin) as find_observations_within_radius, with the target
    observation's own location as the reference point.

    Args:
        session: Injected SQLAlchemy Session.
        observation_id: ID of the target observation.
        radius_meters: Search radius in meters (default 15000.0).
        lookback_days: Temporal window in days before target's submitted_at
            (default 7).
        same_diagnosis: If True (default), only return observations with the
            same diagnosis as the target.

    Returns:
        List of dicts with the same shape as find_observations_within_radius,
        excluding the target observation itself. Ordered by distance_meters ASC.

    Raises:
        ValueError: If radius_meters or lookback_days are out of range.
        SQLAlchemyError: Propagated from database/PostGIS failures.
    """
    _validate_radius(radius_meters)
    _validate_lookback_days(lookback_days)

    search_radius_degrees = radius_meters / _METERS_PER_DEGREE

    params = {
        "observation_id": observation_id,
        "radius_meters": float(radius_meters),
        "search_radius_degrees": float(search_radius_degrees),
        "lookback_days": int(lookback_days),
        "same_diagnosis": bool(same_diagnosis),
        "target_srid": KERALA_UTM_EPSG,
    }

    result = session.execute(text(_FIND_NEIGHBORS_SQL), params)
    return _rows_to_dicts(result)


def cluster_recent_observations(
    session,
    *,
    since: Any,
    until: Optional[Any] = None,
    radius_meters: float = DEFAULT_RADIUS_METERS,
    min_points: int = DEFAULT_MIN_POINTS,
) -> list[dict[str, Any]]:
    """
    Cluster recent observations using PostGIS ST_ClusterDBSCAN.

    Groups observations by diagnosis within a temporal window [since, until),
    then applies DBSCAN clustering on metric-transformed geometries
    (EPSG:32643) with the given eps (radius_meters) and min_points.

    Noise points (cluster_id IS NULL) are excluded from the result.

    Args:
        session: Injected SQLAlchemy Session.
        since: Lower bound on submitted_at (inclusive). Required.
        until: Optional upper bound on submitted_at (exclusive).
        radius_meters: DBSCAN eps parameter in meters (default 15000.0).
        min_points: DBSCAN min_points parameter (default 2, must be >= 2).

    Returns:
        List of dicts with keys:
            observation_id, field_id, diagnosis, confidence, severity,
            submitted_at, location (GeoJSON dict), cluster_id
        Ordered by diagnosis, cluster_id, submitted_at.

    Raises:
        ValueError: If radius_meters or min_points are out of range.
        SQLAlchemyError: Propagated from database/PostGIS failures.
    """
    _validate_radius(radius_meters)
    _validate_min_points(min_points)

    params = {
        "since": since,
        "until": until,
        "radius_meters": float(radius_meters),
        "min_points": int(min_points),
        "target_srid": KERALA_UTM_EPSG,
    }

    result = session.execute(text(_CLUSTER_RECENT_SQL), params)
    return _rows_to_dicts(result)