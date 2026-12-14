# surveillance/risk/disease_filter.py

"""
Priority-disease filter for the surveillance pipeline.

This module acts as a narrow gate between the composite risk calculation
(risk_engine.py) and the hotspot/outbreak triggering stage (hotspot_trigger.py).
It answers:

    "Is this cluster both a recognized priority disease AND does its
     composite risk meet the V1.1 priority threshold?"

This module does NOT:
- Calculate composite risk (that's risk_engine.py)
- Calculate spatial/weather/severity/confidence components
- Determine whether an outbreak exists (that's hotspot_trigger.py)
- Apply the ≥2 observations / 15 km / 7-day hotspot rule
- Create priority_event records
- Access databases or PostGIS
- Generate advisories or alerts

The priority-disease taxonomy is imported from the AI knowledge base —
this module maintains no independent disease list.

DISCLAIMER: PRIORITY_RISK_THRESHOLD = 0.50 is a V1.1 engineering decision
threshold for controlling alert frequency, not a biological probability.
The priority-disease allowlist is owned by knowledge_base.py.
"""

import math
from typing import List, Tuple

from ai.image_detection.postprocessing.knowledge_base import PRIORITY_DISEASES


# ---------------------------------------------------------------------------
# Module-Level Constants
# ---------------------------------------------------------------------------

# V1.1 engineering threshold: composite risk >= 0.50 qualifies a priority
# disease cluster for downstream hotspot evaluation. This is a decision
# threshold, not a calibrated probability.
PRIORITY_RISK_THRESHOLD: float = 0.50


# ---------------------------------------------------------------------------
# Private Helpers
# ---------------------------------------------------------------------------

def _is_priority_diagnosis(diagnosis: str) -> bool:
    """
    Check whether a diagnosis string belongs to the priority-disease allowlist.

    Args:
        diagnosis: Disease class label from the cluster.

    Returns:
        True if diagnosis is in PRIORITY_DISEASES, False otherwise.
        Never raises — unknown/unrecognized diagnoses simply return False.
    """
    if not isinstance(diagnosis, str):
        return False
    return diagnosis in PRIORITY_DISEASES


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


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def filter_priority_diseases(
    clusters_with_risk: List[Tuple[dict, float]],
) -> List[Tuple[dict, float]]:
    """
    Filter a list of (cluster, risk_score) pairs to those representing
    recognized priority diseases whose composite risk meets the V1.1
    priority threshold.

    A cluster passes the filter if and only if BOTH conditions hold:
        1. cluster["diagnosis"] is in PRIORITY_DISEASES (the allowlist
           owned by knowledge_base.py)
        2. risk_score >= PRIORITY_RISK_THRESHOLD

    Args:
        clusters_with_risk: List of (cluster_dict, risk_score) tuples,
            where cluster_dict is the output of cluster_engine.detect_clusters()
            and risk_score is the pre-computed output of risk_engine.calculate_risk().

    Returns:
        Filtered list of (cluster_dict, risk_score) tuples, preserving
        the original input order. Returns [] if the input is empty or
        if no clusters pass the filter.

    Raises:
        ValueError: If any risk_score is NaN, infinite, or outside [0.0, 1.0].
            Unknown/unrecognized diagnoses are silently rejected (do not raise).
    """
    # Empty input → empty output (normal no-candidates condition)
    if not clusters_with_risk:
        return []

    filtered: List[Tuple[dict, float]] = []

    for cluster, risk_score in clusters_with_risk:
        # Validate the risk score — invalid scores are a contract violation
        # from upstream and must surface loudly.
        _validate_risk_score(risk_score)

        # Extract diagnosis — unknown diagnoses are silently rejected
        # (do not crash the entire batch for one unrecognized label).
        diagnosis = cluster.get("diagnosis") if isinstance(cluster, dict) else None
        if not _is_priority_diagnosis(diagnosis):
            continue

        # Apply the V1.1 priority-risk threshold
        if risk_score < PRIORITY_RISK_THRESHOLD:
            continue

        # Preserve the original cluster reference and validated risk score
        # without mutating the cluster dict.
        filtered.append((cluster, risk_score))

    return filtered