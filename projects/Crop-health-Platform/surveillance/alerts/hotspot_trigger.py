# surveillance/alerts/hotspot_trigger.py

"""
Hotspot event trigger for the surveillance pipeline.

This module is the final surveillance decision/write boundary. It converts
already-filtered, already-scored hotspot candidates (from disease_filter.py)
into persisted active priority_event records.

This module does NOT:
- Calculate composite risk (that's risk_engine.py)
- Calculate spatial/weather/severity/confidence components
- Perform spatial clustering or distance calculations
- Classify diseases or filter by priority taxonomy
- Generate advisories or dispatch notifications
- Create database sessions or commit transactions

The actual locked priority_event schema contains event_type, four component
score columns (spatial_score, weather_score, confidence_score, severity_score),
case_count, radius_km, window_days, location, status, detected_at, and
resolved_at. The table does NOT contain field_id or created_at — field
identity is reachable through observation_id → observation.field_id.

DISCLAIMER: HOTSPOT_RISK_THRESHOLD = 0.50, HOTSPOT_RADIUS_KM = 15.0, and
HOTSPOT_WINDOW_DAYS = 7 are V1.1 engineering decision thresholds for
controlling alert frequency, not calibrated biological probabilities.
"""

import math
from datetime import datetime, timezone
from typing import Any, List, Tuple

from geoalchemy2.elements import WKTElement
from sqlalchemy import text

from backend.models.priority_event import PriorityEvent


# ---------------------------------------------------------------------------
# Module-Level Constants
# ---------------------------------------------------------------------------

# V1.1 engineering decision thresholds — not calibrated biological probabilities.
HOTSPOT_RISK_THRESHOLD: float = 0.50
HOTSPOT_RADIUS_KM: float = 15.0
HOTSPOT_WINDOW_DAYS: int = 7
HOTSPOT_EVENT_TYPE: str = "hotspot"
HOTSPOT_STATUS_ACTIVE: str = "active"


# ---------------------------------------------------------------------------
# Private Helpers
# ---------------------------------------------------------------------------

def _validate_risk_score(risk_score: float) -> None:
    """
    Validate that a risk score is finite and within [0.0, 1.0].

    Raises:
        ValueError: If risk_score is NaN, infinite, or outside [0.0, 1.0].
    """
    if isinstance(risk_score, bool) or not isinstance(risk_score, (int, float)):
        raise ValueError(
            f"risk_score must be numeric, got {type(risk_score).__name__}"
        )
    if not math.isfinite(risk_score):
        raise ValueError(f"risk_score must be finite, got {risk_score}")
    if risk_score < 0.0 or risk_score > 1.0:
        raise ValueError(
            f"risk_score must be in [0.0, 1.0], got {risk_score}"
        )


def _select_representative_observation(
    observations: List[dict],
) -> dict | None:
    """
    Select the observation with the latest submitted_at as the event anchor.

    Returns None if observations is empty or no observation has a valid
    submitted_at timestamp.
    """
    if not observations:
        return None

    valid_obs = [
        obs for obs in observations
        if isinstance(obs, dict)
        and obs.get("submitted_at") is not None
    ]

    if not valid_obs:
        return None

    return max(valid_obs, key=lambda obs: obs["submitted_at"])


def _check_existing_active_hotspot(
    session,
    representative_obs_id: str,
) -> bool:
    """
    Check whether an active hotspot event already exists for the given
    representative observation ID.

    Returns True if an existing active hotspot event is found, False otherwise.
    """
    existing = session.execute(
        text(
            "SELECT id FROM priority_event "
            "WHERE event_type = :event_type "
            "AND status = :status "
            "AND observation_id = :obs_id "
            "LIMIT 1"
        ),
        {
            "event_type": HOTSPOT_EVENT_TYPE,
            "status": HOTSPOT_STATUS_ACTIVE,
            "obs_id": representative_obs_id,
        },
    ).fetchone()

    return existing is not None


def _build_location_geometry(location: dict) -> WKTElement:
    """
    Convert a GeoJSON Point dict into a PostGIS geometry via WKTElement.

    Args:
        location: GeoJSON Point dict with structure
            {"type": "Point", "coordinates": [longitude, latitude]}

    Returns:
        WKTElement representing SRID=4326 Point geometry.

    Raises:
        ValueError: If location is malformed or coordinates are out of range.
    """
    if not isinstance(location, dict):
        raise ValueError("location must be a GeoJSON Point dict")

    if location.get("type") != "Point":
        raise ValueError(
            f"location type must be 'Point', got {location.get('type')!r}"
        )

    coordinates = location.get("coordinates")
    if not isinstance(coordinates, list) or len(coordinates) != 2:
        raise ValueError(
            "location coordinates must be a list of length 2 [lon, lat]"
        )

    lon, lat = coordinates[0], coordinates[1]

    if not isinstance(lon, (int, float)) or not isinstance(lat, (int, float)):
        raise ValueError("location coordinates must be numeric")

    if lon < -180.0 or lon > 180.0:
        raise ValueError(f"longitude must be in [-180, 180], got {lon}")
    if lat < -90.0 or lat > 90.0:
        raise ValueError(f"latitude must be in [-90, 90], got {lat}")

    # WKTElement with SRID=4326 for PostGIS geometry(Point, 4326) column
    return WKTElement(f"POINT({lon} {lat})", srid=4326)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def trigger_hotspots(
    session,
    clusters_with_risk: List[Tuple[dict, float]],
) -> List[str]:
    """
    Create active priority_event records for hotspot clusters that satisfy
    the V1.1 surveillance thresholds.

    For each (cluster, risk_score) pair, the function:
      1. Validates the risk score and cluster eligibility
      2. Selects the latest observation as the event anchor
      3. Checks for existing active hotspot events (deduplication)
      4. Creates a new PriorityEvent if no duplicate exists
      5. Flushes to obtain the generated UUID

    Args:
        session: Injected SQLAlchemy Session. The caller owns the transaction.
        clusters_with_risk: List of (cluster_dict, risk_score) tuples from
            disease_filter.filter_priority_diseases().

    Returns:
        list[str]: UUID strings of newly created priority_event records.
            Returns [] if nothing was created or every candidate was
            filtered/deduplicated.

    Raises:
        ValueError: If any risk_score is NaN, infinite, or outside [0.0, 1.0].
        SQLAlchemyError: Propagated from database failures. The caller is
            responsible for rollback.
    """
    # Empty input → empty output
    if not clusters_with_risk:
        return []

    created_ids: List[str] = []

    for cluster, risk_score in clusters_with_risk:
        # ── Validate risk score (invalid upstream contract) ─────────────
        _validate_risk_score(risk_score)

        # ── Gate 1: minimum observation count ───────────────────────────
        observation_count = cluster.get("observation_count", 0)
        if not isinstance(observation_count, int) or observation_count < 2:
            continue

        # ── Gate 2: valid diagnosis ─────────────────────────────────────
        diagnosis = cluster.get("diagnosis")
        if not diagnosis or not isinstance(diagnosis, str) or not diagnosis.strip():
            continue

        # ── Gate 3: risk threshold ──────────────────────────────────────
        if risk_score < HOTSPOT_RISK_THRESHOLD:
            continue

        # ── Select representative observation (latest submitted_at) ─────
        observations = cluster.get("observations", [])
        representative = _select_representative_observation(observations)
        if representative is None:
            continue

        representative_obs_id = representative.get("observation_id")
        representative_location = representative.get("location")

        if not representative_obs_id or not representative_location:
            continue

        # ── Deduplication check ─────────────────────────────────────────
        if _check_existing_active_hotspot(session, representative_obs_id):
            continue

        # ── Build PostGIS geometry ──────────────────────────────────────
        try:
            location_geom = _build_location_geometry(representative_location)
        except ValueError:
            # Malformed location — skip this cluster rather than crash the batch
            continue

        # ── Create PriorityEvent ────────────────────────────────────────
        # The actual locked schema has: event_type, risk_score,
        # spatial_score, weather_score, confidence_score, severity_score,
        # case_count, radius_km, window_days, location, status, detected_at,
        # resolved_at. It does NOT have field_id or created_at.
        event = PriorityEvent(
            observation_id=representative_obs_id,
            event_type=HOTSPOT_EVENT_TYPE,
            risk_score=float(risk_score),
            spatial_score=None,
            weather_score=None,
            confidence_score=None,
            severity_score=None,
            case_count=observation_count,
            radius_km=HOTSPOT_RADIUS_KM,
            window_days=HOTSPOT_WINDOW_DAYS,
            location=location_geom,
            status=HOTSPOT_STATUS_ACTIVE,
            detected_at=datetime.now(timezone.utc),
            resolved_at=None,
        )

        session.add(event)
        session.flush()  # Make generated UUID available

        created_ids.append(str(event.id))

    return created_ids