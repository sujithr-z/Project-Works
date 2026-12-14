# surveillance/risk/risk_engine.py

"""
Composite surveillance risk score calculator.

This module evaluates the normalized composite risk formula for a disease
cluster by integrating spatial density, environmental suitability,
diagnostic confidence, and severity factors.

DISCLAIMER: The four-factor weighted formula and the severity-string-to-numeric
mapping (Low=0.25, Moderate=0.50, High=0.75, Severe=1.00) are V1.1 engineering
contracts. The architecture locks the formula structure but does not prescribe
the specific aggregation rules for confidence/severity or the exact numeric
mapping for severity tiers.
"""

import math
from typing import Any, Dict, List


# ---------------------------------------------------------------------------
# Module-Level Constants
# ---------------------------------------------------------------------------

SEVERITY_SCORES: Dict[str, float] = {
    "Low": 0.25,
    "Moderate": 0.50,
    "High": 0.75,
    "Severe": 1.00,
}

_WEIGHTS = {
    "spatial": 0.35,
    "weather": 0.25,
    "confidence": 0.20,
    "severity": 0.20,
}


# ---------------------------------------------------------------------------
# Private Helpers
# ---------------------------------------------------------------------------

def _validate_normalized_score(value: float, name: str) -> None:
    """
    Validate that a score is finite and within [0.0, 1.0].
    Raises ValueError otherwise.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be numeric, got {type(value).__name__}")
    if not math.isfinite(value):
        raise ValueError(f"{name} must be finite, got {value}")
    if value < 0.0 or value > 1.0:
        raise ValueError(f"{name} must be in [0.0, 1.0], got {value}")


def _calculate_confidence_score(observations: List[Dict[str, Any]]) -> float:
    """
    Calculate C_confidence as the arithmetic mean of all valid observation
    confidence values.
    
    - Skip None values (do not treat as 0.0)
    - Raise ValueError for values outside [0.0, 1.0] or non-finite
    - Return 0.0 if all values are None/missing
    - Do NOT use the 'coverage' field
    """
    valid_confidences: List[float] = []
    
    for obs in observations:
        if not isinstance(obs, dict):
            continue
        conf = obs.get("confidence")
        if conf is None:
            continue
        
        if isinstance(conf, bool) or not isinstance(conf, (int, float)):
            raise ValueError(
                f"observation confidence must be numeric, got {type(conf).__name__}"
            )
        if not math.isfinite(conf):
            raise ValueError(f"observation confidence must be finite, got {conf}")
        if conf < 0.0 or conf > 1.0:
            raise ValueError(
                f"observation confidence must be in [0.0, 1.0], got {conf}"
            )
        
        valid_confidences.append(float(conf))
    
    if not valid_confidences:
        return 0.0
    
    return sum(valid_confidences) / len(valid_confidences)


def _calculate_severity_score(observations: List[Dict[str, Any]]) -> float:
    """
    Calculate V_severity as the arithmetic mean of all valid mapped severity
    values.
    
    - Skip None values (do not treat as 0.0)
    - Raise ValueError for unknown non-None severity strings
    - Return 0.0 if all values are None/missing
    - Mapping: Low=0.25, Moderate=0.50, High=0.75, Severe=1.00
    """
    valid_severities: List[float] = []
    
    for obs in observations:
        if not isinstance(obs, dict):
            continue
        severity = obs.get("severity")
        if severity is None:
            continue
        
        if not isinstance(severity, str):
            raise ValueError(
                f"observation severity must be a string, got {type(severity).__name__}"
            )
        
        if severity not in SEVERITY_SCORES:
            raise ValueError(
                f"unknown severity string: {severity!r}. "
                f"Expected one of {list(SEVERITY_SCORES.keys())}"
            )
        
        valid_severities.append(SEVERITY_SCORES[severity])
    
    if not valid_severities:
        return 0.0
    
    return sum(valid_severities) / len(valid_severities)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def calculate_risk(
    cluster: Dict[str, Any],
    spatial_score: float,
    weather_score: float,
) -> float:
    """
    Calculate the composite surveillance risk score for a disease cluster.
    
    Formula:
        R = 0.35 * S_spatial + 0.25 * W_weather + 0.20 * C_confidence + 0.20 * V_severity
    
    Args:
        cluster: Cluster dict from cluster_engine.py containing 'observations' list.
        spatial_score: S_spatial from risk_calculator.py, must be in [0.0, 1.0].
        weather_score: W_weather from spore_index.py, must be in [0.0, 1.0].
    
    Returns:
        float: Composite risk score in [0.0, 1.0].
    
    Raises:
        ValueError: If cluster is empty, scores are invalid, or observation
                    confidence/severity values are malformed.
    """
    # 1. Validate cluster has observations
    if not isinstance(cluster, dict):
        raise ValueError("cluster must be a dict")
    
    observations = cluster.get("observations")
    if not isinstance(observations, list) or len(observations) == 0:
        raise ValueError(
            "cluster must contain a non-empty 'observations' list"
        )
    
    # 2. Validate spatial_score
    _validate_normalized_score(spatial_score, "spatial_score")
    
    # 3. Validate weather_score
    _validate_normalized_score(weather_score, "weather_score")
    
    # 4. Calculate confidence component
    C = _calculate_confidence_score(observations)
    
    # 5. Calculate severity component
    V = _calculate_severity_score(observations)
    
    # 6. Apply locked formula
    risk = (
        _WEIGHTS["spatial"] * spatial_score
        + _WEIGHTS["weather"] * weather_score
        + _WEIGHTS["confidence"] * C
        + _WEIGHTS["severity"] * V
    )
    
    # 7. Clamp and return
    return max(0.0, min(1.0, risk))