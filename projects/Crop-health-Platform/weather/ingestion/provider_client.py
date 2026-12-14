# weather/ingestion/provider_client.py

"""
Async HTTP adapter for Open-Meteo weather data ingestion.

This module acts as the network boundary for the weather subsystem, fetching
current atmospheric conditions for a given field location and normalizing them
into the application's internal weather observation format.

This module does NOT:
- Access databases, SQLAlchemy, or PostGIS
- Calculate disease risk, spore indices, or degree-days
- Invoke the kerala_baseline fallback (failures propagate to the weather engine)
"""

import asyncio
import math
from datetime import datetime, timezone
from typing import Any

import httpx


# ---------------------------------------------------------------------------
# Public Exception
# ---------------------------------------------------------------------------

class WeatherProviderError(RuntimeError):
    """
    Raised when the weather provider fails to return valid data after retries,
    or returns malformed/unexpected payloads.
    
    The weather engine should catch this by name to decide whether to invoke
    the kerala_baseline.py fallback.
    """
    pass


# ---------------------------------------------------------------------------
# HTTP Client Configuration
# ---------------------------------------------------------------------------

_TIMEOUT = httpx.Timeout(connect=3.0, read=5.0, write=2.0, pool=2.0)
_client = httpx.AsyncClient(timeout=_TIMEOUT)

_OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
_MAX_ATTEMPTS = 3
_BACKOFF_SECONDS = [0.5, 1.0]

_RETRYABLE_STATUS_CODES = {408, 429, 500, 502, 503, 504}
_RETRYABLE_EXCEPTIONS = (
    httpx.ConnectError,
    httpx.ReadTimeout,
    httpx.ConnectTimeout,
    httpx.RemoteProtocolError,
)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

async def fetch_weather_observation(
    field_id: str,
    latitude: float,
    longitude: float,
    observation_id: str | None = None,
) -> dict[str, Any]:
    """
    Fetch current weather observation from Open-Meteo for a specific field location.

    Args:
        field_id: The identifier of the field being monitored.
        latitude: WGS84 latitude in decimal degrees [-90, 90].
        longitude: WGS84 longitude in decimal degrees [-180, 180].
        observation_id: Optional linked crop observation ID.

    Returns:
        Normalized weather observation dict matching the application schema.

    Raises:
        ValueError: If input coordinates or field_id are invalid.
        WeatherProviderError: If the provider is unreachable, returns non-retryable
            HTTP errors, or returns malformed/unexpected data after retries.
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

    # ── 2. Build params ─────────────────────────────────────────────────
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": "temperature_2m,relative_humidity_2m,dew_point_2m,precipitation,wind_speed_10m",
        "timezone": "UTC",
        "temperature_unit": "celsius",
        "wind_speed_unit": "kmh",
        "precipitation_unit": "mm",
    }

    # ── 3. Retry loop ───────────────────────────────────────────────────
    last_exception = None
    response = None

    for attempt in range(_MAX_ATTEMPTS):
        try:
            response = await _client.get(_OPEN_METEO_URL, params=params)

            if response.status_code == 200:
                break

            if response.status_code in _RETRYABLE_STATUS_CODES and attempt < _MAX_ATTEMPTS - 1:
                wait_time = _BACKOFF_SECONDS[attempt] if attempt < len(_BACKOFF_SECONDS) else 1.0
                if response.status_code == 429:
                    retry_after = response.headers.get("Retry-After")
                    if retry_after is not None:
                        try:
                            wait_time = float(retry_after)
                        except ValueError:
                            pass
                await asyncio.sleep(wait_time)
                continue

            # Non-retryable HTTP error, or retryable status on final attempt
            response.raise_for_status()

        except _RETRYABLE_EXCEPTIONS as e:
            last_exception = e
            if attempt < _MAX_ATTEMPTS - 1:
                wait_time = _BACKOFF_SECONDS[attempt] if attempt < len(_BACKOFF_SECONDS) else 1.0
                await asyncio.sleep(wait_time)
                continue
            raise WeatherProviderError(
                f"Network error after {_MAX_ATTEMPTS} attempts: {e}"
            ) from e

        except httpx.HTTPStatusError as e:
            raise WeatherProviderError(
                f"HTTP error {e.response.status_code} from weather provider"
            ) from e

        except Exception as e:
            raise WeatherProviderError(
                f"Unexpected error during HTTP request: {e}"
            ) from e
    else:
        # Loop finished without breaking (e.g., all retries exhausted on retryable status)
        raise WeatherProviderError(
            f"Failed to fetch weather after {_MAX_ATTEMPTS} attempts"
        ) from last_exception

    # ── 4. Parse JSON response ──────────────────────────────────────────
    try:
        data = response.json()
    except Exception as e:
        raise WeatherProviderError(
            f"Malformed JSON response from provider: {e}"
        ) from e

    # ── 5. Validate required fields ─────────────────────────────────────
    current = data.get("current")
    if not isinstance(current, dict):
        raise WeatherProviderError("Missing 'current' object in provider response")

    required_fields = [
        "temperature_2m",
        "relative_humidity_2m",
        "dew_point_2m",
        "precipitation",
        "wind_speed_10m",
        "time",
    ]
    for field in required_fields:
        if field not in current or current[field] is None:
            raise WeatherProviderError(
                f"Missing required field '{field}' in provider response"
            )

    # ── 6. Extract and validate values ──────────────────────────────────
    try:
        temperature_celsius = float(current["temperature_2m"])
        humidity_percent = float(current["relative_humidity_2m"])
        precipitation_mm = float(current["precipitation"])
        wind_speed_kmh = float(current["wind_speed_10m"])
        dew_point_celsius = float(current["dew_point_2m"])
    except (TypeError, ValueError) as e:
        raise WeatherProviderError(
            f"Invalid numeric value in provider response: {e}"
        ) from e

    if not math.isfinite(temperature_celsius):
        raise WeatherProviderError(
            f"temperature_celsius must be finite, got {temperature_celsius}"
        )
    if not (0.0 <= humidity_percent <= 100.0):
        raise WeatherProviderError(
            f"humidity_percent must be 0-100, got {humidity_percent}"
        )
    if precipitation_mm < 0.0:
        raise WeatherProviderError(
            f"precipitation_mm must be >= 0, got {precipitation_mm}"
        )
    if wind_speed_kmh < 0.0:
        raise WeatherProviderError(
            f"wind_speed_kmh must be >= 0, got {wind_speed_kmh}"
        )
    if not math.isfinite(dew_point_celsius):
        raise WeatherProviderError(
            f"dew_point_celsius must be finite, got {dew_point_celsius}"
        )

    # ── 7. Derive leaf_wetness ──────────────────────────────────────────
    # Atmospheric wetness proxy (NOT a measured leaf-surface sensor value)
    leaf_wetness = (
        precipitation_mm > 0.0
        or (
            humidity_percent >= 90.0
            and (temperature_celsius - dew_point_celsius) <= 2.0
        )
    )

    # ── 8. Parse recorded_at ────────────────────────────────────────────
    time_str = current["time"]
    try:
        # Open-Meteo with timezone=UTC returns strings like "2026-08-31T10:00"
        recorded_at = datetime.fromisoformat(time_str)
        if recorded_at.tzinfo is None:
            recorded_at = recorded_at.replace(tzinfo=timezone.utc)
        else:
            recorded_at = recorded_at.astimezone(timezone.utc)
    except (TypeError, ValueError) as e:
        raise WeatherProviderError(
            f"Invalid time format in provider response: {time_str}"
        ) from e

    # ── 9. Return ───────────────────────────────────────────────────────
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