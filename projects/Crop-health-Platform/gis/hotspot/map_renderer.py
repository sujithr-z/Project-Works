# gis/hotspot/map_renderer.py

"""
GeoJSON serialization layer for the GIS hotspot subsystem.

This module converts already-computed hotspot clusters and observations
into frontend-consumable GeoJSON FeatureCollections. It is purely a
serialization boundary — it does NOT perform spatial computation,
risk calculation, CRS transformation, or database access.

This module does NOT:
- Calculate S_spatial (that's risk_calculator.py's job)
- Perform convex hull / computational geometry
- Transform CRS (coordinates remain WGS84 lon/lat)
- Access databases, PostGIS, or SQLAlchemy
- Import Shapely, GeoPandas, pyproj, or any spatial library
- Add frontend-specific styling (colors, icons, Leaflet/Mapbox keys)

Architecture role:
    PostGIS → cluster_engine → risk_calculator → map_renderer → GeoJSON
                                                        ↓
                                            HotspotMap.jsx / HeatmapLayer.jsx
"""

from typing import Any


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _validate_and_extract_coordinates(observation: dict) -> tuple[float, float]:
    """
    Validate an observation's location and return (longitude, latitude).

    Raises ValueError if:
    - location is missing or not a dict
    - type != "Point"
    - coordinates is not a list of length 2
    - longitude outside [-180, 180]
    - latitude outside [-90, 90]
    """
    if not isinstance(observation, dict):
        raise ValueError("observation must be a dict")

    location = observation.get("location")
    if not isinstance(location, dict):
        raise ValueError(
            f"observation {observation.get('observation_id')} has no valid location"
        )

    if location.get("type") != "Point":
        raise ValueError(
            f"observation {observation.get('observation_id')} location is not a Point"
        )

    coordinates = location.get("coordinates")
    if not isinstance(coordinates, list) or len(coordinates) != 2:
        raise ValueError(
            f"observation {observation.get('observation_id')} coordinates must be "
            f"a list of length 2"
        )

    lon, lat = coordinates[0], coordinates[1]

    if not isinstance(lon, (int, float)) or not isinstance(lat, (int, float)):
        raise ValueError(
            f"observation {observation.get('observation_id')} coordinates must be numeric"
        )

    if lon < -180.0 or lon > 180.0:
        raise ValueError(
            f"observation {observation.get('observation_id')} longitude {lon} "
            f"out of range [-180, 180]"
        )

    if lat < -90.0 or lat > 90.0:
        raise ValueError(
            f"observation {observation.get('observation_id')} latitude {lat} "
            f"out of range [-90, 90]"
        )

    return float(lon), float(lat)


def _build_cluster_geometry(observations: list[dict]) -> dict:
    """
    Build the geometry for a cluster Feature.

    Returns:
    - Point geometry if all observations share one unique coordinate
    - Bounding Polygon geometry otherwise

    Never returns a zero-area polygon.
    """
    # Extract and deduplicate coordinates
    coords = [_validate_and_extract_coordinates(obs) for obs in observations]
    unique_coords = list({(lon, lat) for lon, lat in coords})

    # Single unique coordinate → Point
    if len(unique_coords) == 1:
        lon, lat = unique_coords[0]
        return {
            "type": "Point",
            "coordinates": [lon, lat],
        }

    # Multiple coordinates → bounding Polygon
    lons = [c[0] for c in coords]
    lats = [c[1] for c in coords]

    min_lon, max_lon = min(lons), max(lons)
    min_lat, max_lat = min(lats), max(lats)

    # Closed linear ring: P1 → P2 → P3 → P4 → P1
    return {
        "type": "Polygon",
        "coordinates": [
            [
                [min_lon, min_lat],
                [max_lon, min_lat],
                [max_lon, max_lat],
                [min_lon, max_lat],
                [min_lon, min_lat],
            ]
        ],
    }


def _lookup_spatial_score(
    spatial_scores: dict[tuple[str, int], float] | None,
    diagnosis: str,
    cluster_id: int,
) -> float | None:
    """
    Look up the spatial score for a cluster from the provided dict.

    Returns None if spatial_scores is None or key is missing.
    Raises ValueError if score is outside [0.0, 1.0].
    """
    if spatial_scores is None:
        return None

    key = (diagnosis, cluster_id)
    if key not in spatial_scores:
        return None

    score = spatial_scores[key]
    if not isinstance(score, (int, float)) or isinstance(score, bool):
        raise ValueError(
            f"spatial_score for {key} must be numeric, got {type(score).__name__}"
        )

    if score < 0.0 or score > 1.0:
        raise ValueError(
            f"spatial_score for {key} must be in [0.0, 1.0], got {score}"
        )

    return float(score)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def render_hotspot_clusters(
    clusters: list[dict],
    spatial_scores: dict[tuple[str, int], float] | None = None,
) -> dict:
    """
    Render hotspot clusters as a GeoJSON FeatureCollection.

    Each cluster becomes a Feature with:
    - Polygon geometry (bounding rectangle of observation coordinates), or
    - Point geometry (if all observations share one unique coordinate)
    - Properties: cluster_id, diagnosis, observation_count, observation_ids,
      field_ids, first_observed_at, last_observed_at, spatial_score

    Args:
        clusters: List of cluster dicts from cluster_engine.detect_clusters().
        spatial_scores: Optional dict mapping (diagnosis, cluster_id) → S_spatial.
            If None or key missing, spatial_score is emitted as None.

    Returns:
        GeoJSON FeatureCollection dict.

    Raises:
        ValueError: If any cluster has empty observations, invalid location,
            or invalid spatial_score.
    """
    # Empty input → valid empty FeatureCollection
    if not clusters:
        return {"type": "FeatureCollection", "features": []}

    # Sort clusters deterministically without mutating input
    sorted_clusters = sorted(
        clusters,
        key=lambda c: (c.get("diagnosis", ""), c.get("cluster_id", 0)),
    )

    features: list[dict] = []

    for cluster in sorted_clusters:
        # Validate cluster structure
        observations = cluster.get("observations")
        if not isinstance(observations, list) or len(observations) == 0:
            raise ValueError(
                f"cluster (diagnosis={cluster.get('diagnosis')}, "
                f"cluster_id={cluster.get('cluster_id')}) has no observations"
            )

        diagnosis = cluster["diagnosis"]
        cluster_id = cluster["cluster_id"]

        # Build geometry (Point or Polygon)
        geometry = _build_cluster_geometry(observations)

        # Lookup spatial score (does NOT calculate it)
        spatial_score = _lookup_spatial_score(spatial_scores, diagnosis, cluster_id)

        # Build Feature
        feature = {
            "type": "Feature",
            "id": f"{diagnosis}:{cluster_id}",
            "geometry": geometry,
            "properties": {
                "cluster_id": cluster_id,
                "diagnosis": diagnosis,
                "observation_count": cluster["observation_count"],
                "observation_ids": list(cluster["observation_ids"]),
                "field_ids": list(cluster["field_ids"]),
                "first_observed_at": cluster["first_observed_at"].isoformat(),
                "last_observed_at": cluster["last_observed_at"].isoformat(),
                "spatial_score": spatial_score,
            },
        }
        features.append(feature)

    return {"type": "FeatureCollection", "features": features}


def render_observation_points(clusters: list[dict]) -> dict:
    """
    Render individual observation points as a GeoJSON FeatureCollection.

    Each observation becomes a Point Feature with properties:
    observation_id, field_id, diagnosis, confidence, severity,
    submitted_at, cluster_id.

    Args:
        clusters: List of cluster dicts from cluster_engine.detect_clusters().

    Returns:
        GeoJSON FeatureCollection dict.

    Raises:
        ValueError: If any observation has an invalid location.
    """
    # Empty input → valid empty FeatureCollection
    if not clusters:
        return {"type": "FeatureCollection", "features": []}

    # Flatten all observations from all clusters
    all_observations: list[tuple[str, Any, dict]] = []
    for cluster in clusters:
        observations = cluster.get("observations", [])
        for obs in observations:
            # Collect sort keys: (diagnosis, submitted_at, observation_id)
            all_observations.append(
                (
                    obs.get("diagnosis", ""),
                    obs.get("submitted_at"),
                    obs.get("observation_id", ""),
                    obs,
                )
            )

    # Sort deterministically without mutating input
    all_observations.sort(key=lambda item: (item[0], item[1], item[2]))

    features: list[dict] = []

    for _, _, _, observation in all_observations:
        # Validate and extract coordinates
        lon, lat = _validate_and_extract_coordinates(observation)

        # Build Point Feature
        feature = {
            "type": "Feature",
            "id": str(observation["observation_id"]),
            "geometry": {
                "type": "Point",
                "coordinates": [lon, lat],
            },
            "properties": {
                "observation_id": str(observation["observation_id"]),
                "field_id": str(observation["field_id"]),
                "diagnosis": observation["diagnosis"],
                "confidence": observation["confidence"],
                "severity": observation["severity"],
                "submitted_at": observation["submitted_at"].isoformat(),
                "cluster_id": observation["cluster_id"],
            },
        }
        features.append(feature)

    return {"type": "FeatureCollection", "features": features}