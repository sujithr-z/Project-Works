# weather/ingestion/kerala_baseline.py

"""
Localized monsoon climate baseline fallback for the Kerala V1.1 deployment.

This module provides a synchronous, deterministic static-weather fallback 
when external weather providers (e.g., Open-Meteo) are unavailable. It ensures 
that downstream surveillance calculations (like spore index modeling) receive 
plausible environmental inputs rather than zeros or missing measurements.

DISCLAIMER: These are V1.1 engineering baseline values, not validated Kerala 
government climatology. The values represent regional monthly climatological 
approximations, not field-level microclimate measurements. They are designed 
to preserve the basic seasonal structure (dry, pre-monsoon, monsoon, post-monsoon) 
for epidemiological continuity during API outages.
"""

import math
from datetime import datetime, timezone
from typing import Any


# ---------------------------------------------------------------------------
# Module-Level Constants
# ---------------------------------------------------------------------------

# Immutable baseline matrix for Kerala, India.
# Keys are calendar months (1 = January, 12 = December).
# Values are floats representing regional monthly climatological approximations.
KERALA_MONTHLY_BASELINE: dict[int, dict[str, float]] = {
    1:  {"temperature_celsius": 27.0, "humidity_percent": 74.0, "precipitation_mm": 20.0,  "wind_speed_kmh": 9.0,  "dew_point_celsius": 22.0},
    2:  {"temperature_celsius": 27.8, "humidity_percent": 75.0, "precipitation_mm": 25.0,  "wind_speed_kmh": 9.0,  "dew_point_celsius": 22.9},
    3:  {"temperature_celsius": 28.5, "humidity_percent": 78.0, "precipitation_mm": 65.0,  "wind_speed_kmh": 9.5,  "dew_point_celsius": 24.2},
    4:  {"temperature_celsius": 29.0, "humidity_percent": 81.0, "precipitation_mm": 110.0, "wind_speed_kmh": 10.0, "dew_point_celsius": 25.2},
    5:  {"temperature_celsius": 28.8, "humidity_percent": 84.0, "precipitation_mm": 220.0, "wind_speed_kmh": 10.5, "dew_point_celsius": 25.8},
    6:  {"temperature_celsius": 27.0, "humidity_percent": 89.0, "precipitation_mm": 650.0, "wind_speed_kmh": 12.0, "dew_point_celsius": 25.1},
    7:  {"temperature_celsius": 26.5, "humidity_percent": 90.0, "precipitation_mm": 600.0, "wind_speed_kmh": 12.0, "dew_point_celsius": 25.0},
    8:  {"temperature_celsius": 26.7, "humidity_percent": 89.0, "precipitation_mm": 450.0, "wind_speed_kmh": 11.5, "dew_point_celsius": 24.9},
    9:  {"temperature_celsius": 27.2, "humidity_percent": 86.0, "precipitation_mm": 250.0, "wind_speed_kmh": 10.5, "dew_point_celsius": 24.6},
    10: {"temperature_celsius": 27.5, "humidity_percent": 85.0, "precipitation_mm": 300.0, "wind_speed_kmh": 9.5,  "dew_point_celsius": 24.6},
    11: {"temperature_celsius": 27.2, "humidity_percent": 82.0, "precipitation_mm": 160.0, "wind_speed_kmh": 8.5,  "dew_point_celsius": 23.9},
    12: {"temperature_celsius": 26.8, "humidity_percent": 77.0, "precipitation_mm": 40.0,  "wind_speed_kmh": 8.5,  "dew_point_celsius": 22.4},
}


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def get_kerala_baseline(month: int | None = None) -> dict[str, Any]:
    """Return dictionary of baseline weather parameters for Kerala."""
    if month is None:
        month = datetime.now(timezone.utc).month
    month_data = KERALA_MONTHLY_BASELINE.get(month, KERALA_MONTHLY_BASELINE[1])
    return {
        "temperature_c": month_data["temperature_celsius"],
        "relative_humidity": month_data["humidity_percent"],
        "rainfall_mm": month_data["precipitation_mm"],
        "wind_speed_mps": round(month_data["wind_speed_kmh"] / 3.6, 2),
        "leaf_wetness": month_data["humidity_percent"] >= 85.0,
    }


def get_baseline_observation(
    field_id: str,
    latitude: float,
    longitude: float,
    observation_id: str | None = None,
    recorded_at: datetime | None = None,
) -> dict[str, Any]:
    """
    Generate a deterministic baseline weather observation for the Kerala region.

    This function serves as a synchronous fallback when external weather APIs 
    are unavailable. It uses the provided timestamp (or current UTC time) to 
    select the appropriate monthly climatological baseline.

    Args:
        field_id: The identifier of the field being monitored.
        latitude: WGS84 latitude in decimal degrees [-90, 90].
        longitude: WGS84 longitude in decimal degrees [-180, 180].
        observation_id: Optional linked crop observation ID.
        recorded_at: Optional timezone-aware datetime. If None, defaults to 
                     current UTC time. Must be timezone-aware if provided.

    Returns:
        A normalized weather observation dict matching the application schema.

    Raises:
        ValueError: If inputs are invalid (e.g., empty field_id, out-of-range 
                    coordinates, or naive datetime).
    """
    # ── 1. Validate inputs ──────────────────────────────────────────────
    if not isinstance(field_id, str) or not field_id.strip():
        raise ValueError("field_id must be a non-empty string")

    if not isinstance(latitude, (int, float)) or not math.isfinite(latitude):
        raise ValueError(f"latitude must be a finite number, got {latitude}")
    if latitude < -90.0 or latitude > 90.0:
        raise ValueError(f"latitude must be in [-90, 90], got {latitude}")

    if not isinstance(longitude, (int, float)) or not math.isfinite(longitude):
        raise ValueError(f"longitude must be a finite number, got {longitude}")
    if longitude < -180.0 or longitude > 180.0:
        raise ValueError(f"longitude must be in [-180, 180], got {longitude}")

    # ── 2. Establish UTC timestamp ──────────────────────────────────────
    if recorded_at is None:
        recorded_at = datetime.now(timezone.utc)
    else:
        if recorded_at.tzinfo is None:
            raise ValueError(
                "recorded_at must be a timezone-aware datetime; "
                "naive datetimes are not allowed to prevent timezone guessing."
            )
        # Normalize to UTC
        recorded_at = recorded_at.astimezone(timezone.utc)

    # ── 3. Month selection ──────────────────────────────────────────────
    month = recorded_at.month

    # ── 4. Baseline lookup ──────────────────────────────────────────────
    baseline = KERALA_MONTHLY_BASELINE[month]

    # ── 5. Extract values ───────────────────────────────────────────────
    temperature_celsius = float(baseline["temperature_celsius"])
    humidity_percent = float(baseline["humidity_percent"])
    precipitation_mm = float(baseline["precipitation_mm"])
    wind_speed_kmh = float(baseline["wind_speed_kmh"])
    dew_point_celsius = float(baseline["dew_point_celsius"])  # Internal use only

    # ── 6. Derive leaf_wetness (identical proxy logic to provider_client.py) ─
    leaf_wetness = (
        precipitation_mm > 0.0
        or (
            humidity_percent >= 90.0
            and (temperature_celsius - dew_point_celsius) <= 2.0
        )
    )

    # ── 7. Return exact schema ──────────────────────────────────────────
    return {
        "id": None,
        "field_id": field_id,
        "observation_id": observation_id,
        "temperature_celsius": temperature_celsius,
        "humidity_percent": humidity_percent,
        "precipitation_mm": precipitation_mm,
        "wind_speed_kmh": wind_speed_kmh,
        "leaf_wetness": leaf_wetness,
        "recorded_at": recorded_at,
        "location": {
            "type": "Point",
            "coordinates": [float(longitude), float(latitude)],
        },
    }