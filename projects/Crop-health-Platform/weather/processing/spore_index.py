# weather/processing/spore_index.py

"""
Fungal spore germination environmental risk index calculator.

This module converts chronological weather observations into the normalized 
weather-risk component (W_weather) for the surveillance risk engine.

DISCLAIMER: The scoring curves and weights used here are V1.1 engineering 
calibrations designed to approximate fungal environmental suitability. They 
are not universal biological thresholds or disease-specific germination 
probabilities. Disease-specific models should be implemented in forecast_model.py.
"""

import math
from datetime import datetime, timezone
from typing import Any, Dict, List


# ---------------------------------------------------------------------------
# Module-Level Constants
# ---------------------------------------------------------------------------

_WEIGHTS = {
    "humidity": 0.40,
    "temperature": 0.25,
    "leaf_wetness": 0.20,
    "precipitation": 0.15,
}

_RH_HIGH_THRESHOLD = 85.0
_MAX_TRUSTED_INTERVAL_SECONDS = 7200  # 2 hours
_PRECIPITATION_NORMALIZATION = 5.0


# ---------------------------------------------------------------------------
# Internal Helpers
# ---------------------------------------------------------------------------

def _is_valid_numeric(value: Any) -> bool:
    """Check if a value is a valid, finite numeric (not None, NaN, inf, or bool)."""
    if value is None or isinstance(value, bool):
        return False
    if not isinstance(value, (int, float)):
        return False
    return math.isfinite(value)


def _get_humidity_score(rh: float) -> float:
    """Calculate instantaneous humidity suitability score."""
    if rh < 75.0:
        return 0.0
    if rh < 85.0:
        return 0.5 * (rh - 75.0) / 10.0
    if rh < 95.0:
        return 0.5 + 0.5 * (rh - 85.0) / 10.0
    return 1.0


def _get_temperature_score(t: float) -> float:
    """Calculate instantaneous temperature suitability score (V1.1 engineering curve)."""
    if t < 10.0:
        return 0.0
    if t < 15.0:
        return (t - 10.0) / 5.0
    if t <= 25.0:
        return 1.0
    if t < 30.0:
        return (30.0 - t) / 5.0
    return 0.0


def _get_precipitation_score(p: float) -> float:
    """Calculate instantaneous precipitation score."""
    return min(max(p, 0.0) / _PRECIPITATION_NORMALIZATION, 1.0)


def _get_leaf_wetness_score(lw: bool) -> float:
    """Calculate instantaneous leaf wetness score."""
    return 1.0 if lw else 0.0


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def calculate_spore_index(
    observations: List[Dict[str, Any]] | None = None,
    *,
    temperature_c: float | None = None,
    relative_humidity: float | None = None,
    rainfall_mm: float | None = None,
    leaf_wetness: bool | None = None,
) -> float:
    """
    Calculate the normalized weather-risk component (W_weather) for a list 
    of chronological weather observations or scalar parameters.
    """
    if observations is None:
        if temperature_c is None and relative_humidity is None:
            return 0.0
        observations = [{
            "recorded_at": datetime.now(timezone.utc),
            "temperature_celsius": temperature_c,
            "humidity_percent": relative_humidity,
            "precipitation_mm": rainfall_mm or 0.0,
            "leaf_wetness": leaf_wetness or False,
        }]

    # Step 1: Empty input
    if not observations:
        return 0.0

    # Step 2: Sort by recorded_at ascending (do not mutate input)
    sorted_obs = sorted(observations, key=lambda x: x["recorded_at"])

    # Validate timezones
    for obs in sorted_obs:
        if obs["recorded_at"].tzinfo is None:
            raise ValueError(
                "All observations must have timezone-aware 'recorded_at' datetimes. "
                "Naive datetimes are not allowed."
            )

    # Step 3: Per-observation instantaneous scores
    h_scores = []
    t_scores = []
    p_scores = []
    lw_scores = []

    for obs in sorted_obs:
        rh = obs.get("humidity_percent")
        if _is_valid_numeric(rh):
            h_scores.append(_get_humidity_score(float(rh)))

        t = obs.get("temperature_celsius")
        if _is_valid_numeric(t):
            t_scores.append(_get_temperature_score(float(t)))

        p = obs.get("precipitation_mm")
        if _is_valid_numeric(p):
            p_scores.append(_get_precipitation_score(float(p)))

        lw = obs.get("leaf_wetness")
        if isinstance(lw, bool):
            lw_scores.append(_get_leaf_wetness_score(lw))

    # Step 4: Duration fractions (over trusted intervals only)
    humid_duration = 0.0
    total_humidity_duration = 0.0
    wet_duration = 0.0
    total_wetness_duration = 0.0

    for i in range(len(sorted_obs) - 1):
        obs_i = sorted_obs[i]
        obs_j = sorted_obs[i + 1]
        
        gap_seconds = (obs_j["recorded_at"] - obs_i["recorded_at"]).total_seconds()
        
        # Only count intervals > 0 and <= 2 hours toward duration
        if 0 < gap_seconds <= _MAX_TRUSTED_INTERVAL_SECONDS:
            rh_i = obs_i.get("humidity_percent")
            rh_j = obs_j.get("humidity_percent")
            
            if _is_valid_numeric(rh_i) and _is_valid_numeric(rh_j):
                total_humidity_duration += gap_seconds
                if float(rh_i) > _RH_HIGH_THRESHOLD:
                    humid_duration += gap_seconds

            lw_i = obs_i.get("leaf_wetness")
            lw_j = obs_j.get("leaf_wetness")
            
            if isinstance(lw_i, bool) and isinstance(lw_j, bool):
                total_wetness_duration += gap_seconds
                if lw_i is True:
                    wet_duration += gap_seconds

    humidity_duration_fraction = (
        humid_duration / total_humidity_duration 
        if total_humidity_duration > 0 else 0.0
    )
    wetness_duration_fraction = (
        wet_duration / total_wetness_duration 
        if total_wetness_duration > 0 else 0.0
    )

    # Step 5: Aggregate component scores
    H = 0.0
    T = 0.0
    L = 0.0
    P = 0.0
    available_components = []

    n_obs = len(sorted_obs)

    if h_scores:
        h_mean = sum(h_scores) / len(h_scores)
        # For a single (scalar) observation there is no interval to measure duration.
        # Treat the instantaneous humidity reading as the duration fraction so that
        # the scalar API returns the full instantaneous suitability score.
        h_dur = humidity_duration_fraction if n_obs > 1 else h_mean
        H = 0.5 * h_mean + 0.5 * h_dur
        available_components.append("humidity")

    if t_scores:
        T = sum(t_scores) / len(t_scores)
        available_components.append("temperature")

    if lw_scores:
        lw_mean = sum(lw_scores) / len(lw_scores)
        # Same single-observation duration fallback for leaf wetness.
        lw_dur = wetness_duration_fraction if n_obs > 1 else lw_mean
        L = 0.5 * lw_mean + 0.5 * lw_dur
        available_components.append("leaf_wetness")

    if p_scores:
        P = sum(p_scores) / len(p_scores)
        available_components.append("precipitation")

    # Step 6: Missing component renormalization
    total_available_weight = sum(_WEIGHTS[c] for c in available_components)
    if total_available_weight == 0.0:
        return 0.0

    # Step 7: Final score
    score = 0.0
    for c in available_components:
        effective_weight = _WEIGHTS[c] / total_available_weight
        if c == "humidity":
            score += effective_weight * H
        elif c == "temperature":
            score += effective_weight * T
        elif c == "leaf_wetness":
            score += effective_weight * L
        elif c == "precipitation":
            score += effective_weight * P

    return max(0.0, min(1.0, score))