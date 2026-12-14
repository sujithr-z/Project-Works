# gis/hotspot/risk_calculator.py

"""
Spatial risk score calculator for disease clusters.

This module computes the spatial-density component (S_spatial) of the
platform's composite risk score. It receives an already-assembled cluster
from cluster_engine.py and performs pure Python spatial-density calculations
on the observation locations.

This module does NOT:
- Access databases or PostGIS
- Use confidence, severity, coverage, or weather data
- Compute centroids, bounding-box outputs, or distance queries
- Make hotspot decisions or create priority_event records
- Import coordinate_mapper, distance_calculator, or ORM models
- Render maps or GeoJSON

The composite risk formula is:
    R = 0.35 * S_spatial + 0.25 * W_weather + 0.20 * C_confidence + 0.20 * V_severity

This module owns ONLY S_spatial. The other components belong to risk_engine.py.
"""

import math


def calculate_spatial_score(cluster: dict) -> float:
    """
    Calculate the spatial-density component (S_spatial) of a disease cluster.

    The score quantifies how spatially concentrated and geographically
    distributed the cluster is, using three normalized components:
        - D_count: observation density (saturating exponential)
        - D_fields: cross-field spread (unique fields / observations)
        - D_geography: geographic extent (bounding-box diagonal / 15 km)

    Formula:
        S_spatial = 0.50 * D_count + 0.30 * D_fields + 0.20 * D_geography

    Args:
        cluster: Cluster dict from cluster_engine.py with keys:
            - cluster_id, diagnosis, observation_count, observation_ids,
              field_ids, observations, first_observed_at, last_observed_at
            Each observation must have:
            - observation_id, field_id, diagnosis, confidence, severity,
              submitted_at, location (GeoJSON Point dict), cluster_id

    Returns:
        float in [0.0, 1.0] representing the normalized spatial score.
        Returns 0.0 if observation_count < 2.

    Raises:
        ValueError: If cluster is malformed or any observation has an
            invalid/missing location (not a GeoJSON Point, coordinates
            out of range, etc.).

    Example:
        >>> cluster = {...}  # from cluster_engine.detect_clusters()
        >>> score = calculate_spatial_score(cluster)
        >>> 0.0 <= score <= 1.0
        True
    """
    # ── Validate cluster structure ──────────────────────────────────────
    if not isinstance(cluster, dict):
        raise ValueError("cluster must be a dict")

    observations = cluster.get("observations")
    if not isinstance(observations, list):
        raise ValueError("cluster must contain 'observations' as a list")

    N = len(observations)

    # ── Single-observation cluster: not spatially meaningful ────────────
    if N < 2:
        return 0.0

    # ── Validate every observation's location ───────────────────────────
    # Extract coordinates while validating GeoJSON Point structure.
    lats = []
    lons = []
    for obs in observations:
        if not isinstance(obs, dict):
            raise ValueError("each observation must be a dict")

        location = obs.get("location")
        if not isinstance(location, dict):
            raise ValueError(
                f"observation {obs.get('observation_id')} has no valid location"
            )

        if location.get("type") != "Point":
            raise ValueError(
                f"observation {obs.get('observation_id')} location is not a Point"
            )

        coordinates = location.get("coordinates")
        if not isinstance(coordinates, list) or len(coordinates) != 2:
            raise ValueError(
                f"observation {obs.get('observation_id')} coordinates must be "
                f"a list of length 2"
            )

        lon, lat = coordinates[0], coordinates[1]

        # Validate numeric and in-range
        if not isinstance(lon, (int, float)) or not isinstance(lat, (int, float)):
            raise ValueError(
                f"observation {obs.get('observation_id')} coordinates must be numeric"
            )

        if lon < -180.0 or lon > 180.0:
            raise ValueError(
                f"observation {obs.get('observation_id')} longitude {lon} "
                f"out of range [-180, 180]"
            )

        if lat < -90.0 or lat > 90.0:
            raise ValueError(
                f"observation {obs.get('observation_id')} latitude {lat} "
                f"out of range [-90, 90]"
            )

        lons.append(float(lon))
        lats.append(float(lat))

    # ── Component 1: Observation density (D_count) ──────────────────────
    # Saturating exponential: 1 - exp(-(N - 1) / 4)
    # N=2 → ~0.22, N=4 → ~0.53, N=10 → ~0.89, N=20 → ~0.99
    D_count = 1.0 - math.exp(-(N - 1) / 4.0)

    # ── Component 2: Field spread (D_fields) ────────────────────────────
    # Unique fields / observation count
    unique_fields = len({obs["field_id"] for obs in observations})
    D_fields = unique_fields / N

    # ── Component 3: Geographic spread (D_geography) ────────────────────
    # Bounding-box diagonal in km, normalized against 15 km surveillance radius.
    lat_range = max(lats) - min(lats)
    lon_range = max(lons) - min(lons)
    mean_lat = sum(lats) / N

    # Approximate km conversion using equirectangular projection at mean latitude
    delta_y_km = 111.32 * lat_range
    delta_x_km = 111.32 * math.cos(math.radians(mean_lat)) * lon_range

    bbox_diagonal_km = math.sqrt(delta_x_km ** 2 + delta_y_km ** 2)
    D_geography = min(1.0, bbox_diagonal_km / 15.0)

    # ── Weighted combination ────────────────────────────────────────────
    score = 0.50 * D_count + 0.30 * D_fields + 0.20 * D_geography

    # ── Clamp to [0, 1] ─────────────────────────────────────────────────
    return max(0.0, min(1.0, score))