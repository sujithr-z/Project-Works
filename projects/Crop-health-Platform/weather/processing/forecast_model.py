# weather/processing/forecast_model.py

"""
Thermal degree-day accumulation and pathogen incubation progress calculator.

This module converts chronological weather observations into accumulated
thermal units (degree-days) and a normalized incubation progress value.
It supports the surveillance risk engine with thermal-development context
for fungal pathogen modeling.

DISCLAIMER: The default thermal parameters (Tbase=10°C, Tcutoff=30°C) are
supported by the AgroClimate reference's tomato base-temperature example
and the commonly used 86°F upper cutoff methodology. However,
_DEFAULT_INCUBATION_DD = 100.0 is a V1.1 engineering calibration parameter;
the uploaded AgroClimate reference supports the degree-day concept and the
10°C/30°C defaults but does NOT prescribe 100 °C·days as a universal
pathogen incubation requirement. Pathogen-specific calibration is required
for production epidemiological accuracy.
"""

import math
from datetime import datetime
from typing import Any, Dict, List


# ---------------------------------------------------------------------------
# Module-Level Constants
# ---------------------------------------------------------------------------

_MAX_TRUSTED_INTERVAL_SECONDS = 7200  # 2 hours
_DEFAULT_BASE_TEMP = 10.0   # °C — tomato Tbase from AgroClimate reference
_DEFAULT_CUTOFF_TEMP = 30.0  # °C — upper cutoff from AgroClimate reference
_DEFAULT_INCUBATION_DD = 100.0  # V1.1 engineering placeholder — NOT a book-prescribed value


# ---------------------------------------------------------------------------
# Internal Helpers
# ---------------------------------------------------------------------------

def _is_valid_temperature(value: Any) -> bool:
    """Check if a value is a valid, finite numeric temperature."""
    if value is None or isinstance(value, bool):
        return False
    if not isinstance(value, (int, float)):
        return False
    return math.isfinite(value)


def _is_valid_timestamp(value: Any) -> bool:
    """Check if a value is a timezone-aware datetime."""
    if not isinstance(value, datetime):
        return False
    return value.tzinfo is not None


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def calculate_degree_days(
    observations: List[Dict[str, Any]],
    *,
    base_temperature_celsius: float = _DEFAULT_BASE_TEMP,
    upper_cutoff_celsius: float = _DEFAULT_CUTOFF_TEMP,
) -> float:
    """
    Calculate accumulated thermal degree-days from a time-series of weather
    observations using trapezoidal integration.

    For each consecutive pair of observations, the interval-average temperature
    is computed, capped at the upper cutoff, subtracted by the base temperature,
    and multiplied by the interval duration in days. Only intervals of 2 hours
    or less are trusted (to avoid inventing thermal history across large gaps).

    Args:
        observations: List of weather observation dicts, each containing at
            least 'temperature_celsius' (float) and 'recorded_at' (timezone-aware
            datetime).
        base_temperature_celsius: Lower developmental baseline (°C). Default 10.0.
        upper_cutoff_celsius: Upper thermal cutoff (°C). Default 30.0.

    Returns:
        float: Accumulated degree-days in °C·days (>= 0.0).

    Raises:
        ValueError: If base_temperature_celsius >= upper_cutoff_celsius.
    """
    # Validate parameters
    if base_temperature_celsius >= upper_cutoff_celsius:
        raise ValueError(
            f"base_temperature_celsius ({base_temperature_celsius}) must be "
            f"less than upper_cutoff_celsius ({upper_cutoff_celsius})"
        )

    # Empty or too few observations
    if not observations or len(observations) < 2:
        return 0.0

    # Filter valid observations and sort by recorded_at ascending (do not mutate input)
    valid_obs: List[tuple] = []
    for obs in observations:
        if not isinstance(obs, dict):
            continue
        t = obs.get("temperature_celsius")
        ts = obs.get("recorded_at")
        if _is_valid_temperature(t) and _is_valid_timestamp(ts):
            valid_obs.append((ts, float(t)))

    if len(valid_obs) < 2:
        return 0.0

    valid_obs.sort(key=lambda x: x[0])

    # Trapezoidal integration over consecutive pairs
    total_degree_days = 0.0

    for i in range(len(valid_obs) - 1):
        ts_i, t_i = valid_obs[i]
        ts_j, t_j = valid_obs[i + 1]

        delta_seconds = (ts_j - ts_i).total_seconds()

        # Skip invalid ordering or gaps too large
        if delta_seconds <= 0:
            continue
        if delta_seconds > _MAX_TRUSTED_INTERVAL_SECONDS:
            continue

        delta_days = delta_seconds / 86400.0
        tmean = (t_i + t_j) / 2.0
        t_effective = min(tmean, upper_cutoff_celsius)
        contribution = max(0.0, t_effective - base_temperature_celsius) * delta_days
        total_degree_days += contribution

    return total_degree_days


def calculate_incubation_progress(
    accumulated_degree_days: float,
    *,
    incubation_degree_days: float = _DEFAULT_INCUBATION_DD,
) -> float:
    """
    Calculate the fraction of modeled pathogen incubation completed, based on
    accumulated thermal degree-days.

    Uses a piecewise linear model:
        DD <= 0              → 0.0
        0 < DD < incubation  → DD / incubation
        DD >= incubation     → 1.0

    The returned value represents incubation_progress — the fraction of the
    configured thermal accumulation requirement that has been reached. It is
    NOT an incubation_probability.

    Args:
        accumulated_degree_days: Accumulated thermal degree-days (°C·days).
        incubation_degree_days: Thermal requirement for full incubation (°C·days).
            Default 100.0 — V1.1 engineering placeholder, not a universal
            pathogen constant.

    Returns:
        float: Incubation progress in [0.0, 1.0].

    Raises:
        ValueError: If incubation_degree_days <= 0 or accumulated_degree_days
            is NaN or infinite.
    """
    # Validate incubation parameter
    if isinstance(incubation_degree_days, bool) or not isinstance(incubation_degree_days, (int, float)):
        raise ValueError(
            f"incubation_degree_days must be numeric, got {type(incubation_degree_days).__name__}"
        )
    if incubation_degree_days <= 0:
        raise ValueError(
            f"incubation_degree_days must be > 0, got {incubation_degree_days}"
        )

    # Validate accumulated degree-days
    if isinstance(accumulated_degree_days, bool) or not isinstance(accumulated_degree_days, (int, float)):
        raise ValueError(
            f"accumulated_degree_days must be numeric, got {type(accumulated_degree_days).__name__}"
        )
    if not math.isfinite(accumulated_degree_days):
        raise ValueError(
            f"accumulated_degree_days must be finite, got {accumulated_degree_days}"
        )

    # Negative accumulation treated as zero progress
    if accumulated_degree_days <= 0.0:
        return 0.0

    progress = accumulated_degree_days / float(incubation_degree_days)
    return min(1.0, progress)