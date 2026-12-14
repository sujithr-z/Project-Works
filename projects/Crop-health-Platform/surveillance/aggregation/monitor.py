# surveillance/aggregation/monitor.py

"""
Async background surveillance orchestrator for the Crop Health Platform.

This module coordinates the end-to-end surveillance pipeline:
1. Detects spatial disease clusters (cluster_engine)
2. Calculates spatial risk scores (risk_calculator)
3. Fetches weather observations with provider fallback (provider_client / kerala_baseline)
4. Calculates environmental risk indices (spore_index)
5. Computes composite multi-factor risk (risk_engine)
6. Filters for priority diseases (disease_filter)
7. Triggers active priority events (hotspot_trigger)

This module owns the database session lifecycle for the surveillance cycle.
It does NOT implement spatial calculations, weather APIs, risk formulas,
disease taxonomy, advisory generation, or notification dispatch.
"""

import asyncio
import logging
from datetime import datetime, timezone, timedelta

from backend.database.session import SessionLocal
from backend.config.settings import settings
from gis.hotspot.cluster_engine import detect_clusters
from gis.hotspot.risk_calculator import calculate_spatial_score
from surveillance.alerts.hotspot_trigger import trigger_hotspots
from surveillance.risk.disease_filter import filter_priority_diseases
from surveillance.risk.risk_engine import calculate_risk
from weather.ingestion.kerala_baseline import get_baseline_observation
from weather.ingestion.provider_client import WeatherProviderError, fetch_weather_observation
from weather.processing.spore_index import calculate_spore_index


# ---------------------------------------------------------------------------
# Module-Level Constants
# ---------------------------------------------------------------------------

# Configurable polling interval (default 15 minutes)
MONITOR_INTERVAL_SECONDS: int = getattr(settings, "MONITOR_INTERVAL_SECONDS", 900)
SURVEILLANCE_WINDOW_DAYS: int = 7
CLUSTER_RADIUS_METERS: float = 15_000.0
CLUSTER_MIN_POINTS: int = 2

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Private Helpers
# ---------------------------------------------------------------------------

async def _fetch_weather_for_cluster(cluster: dict) -> list[dict]:
    """
    Fetch weather observations for a cluster's representative location.
    
    This is the ONLY place where the weather provider fallback try/except lives,
    keeping weather-specific failure policy inside the weather subsystem.
    
    Args:
        cluster: Cluster dict from detect_clusters().
        
    Returns:
        List containing a single weather observation dict (either from the 
        live provider or the Kerala baseline fallback).
    """
    # Find latest observation to use as the representative anchor
    latest_obs = max(cluster["observations"], key=lambda o: o["submitted_at"])
    lon = latest_obs["location"]["coordinates"][0]
    lat = latest_obs["location"]["coordinates"][1]
    # SQLAlchemy returns UUID values for the canonical UUID field_id column,
    # while the weather ingestion boundary intentionally accepts a string ID.
    # Normalize here rather than weakening the provider contract.
    raw_field_id = latest_obs.get("field_id")
    field_id = str(raw_field_id).strip() if raw_field_id is not None else ""
    observation_id = latest_obs.get("observation_id")

    if not field_id:
        logger.warning(
            "Skipping weather lookup for cluster %s/%s: observation %s has no field_id",
            cluster.get("diagnosis"),
            cluster.get("cluster_id"),
            observation_id,
        )
        return []

    try:
        weather = await fetch_weather_observation(
            field_id=field_id,
            latitude=lat,
            longitude=lon,
            observation_id=observation_id,
        )
        return [weather]
    except WeatherProviderError:
        logger.warning(
            "Weather provider failed for cluster %s/%s — using Kerala baseline",
            cluster["diagnosis"],
            cluster["cluster_id"],
        )
        baseline = get_baseline_observation(
            field_id=field_id,
            latitude=lat,
            longitude=lon,
            observation_id=observation_id,
        )
        return [baseline]


async def _run_cycle() -> None:
    """
    Execute one complete surveillance cycle.
    
    Creates a fresh session, processes all pipeline stages, and commits
    the transaction. On any exception, rolls back and logs the failure
    without terminating the background monitor.
    """
    now = datetime.now(timezone.utc)
    since = now - timedelta(days=SURVEILLANCE_WINDOW_DAYS)
    session = SessionLocal()

    try:
        logger.info("Surveillance cycle started: %s", now.isoformat())

        # 1. Detect spatial clusters
        clusters = detect_clusters(
            session,
            since=since,
            until=now,
            radius_meters=CLUSTER_RADIUS_METERS,
            min_points=CLUSTER_MIN_POINTS,
        )

        if not clusters:
            logger.info("No clusters detected this cycle.")
            session.commit()
            return

        clusters_with_risk: list[tuple[dict, float]] = []

        # 2-5. Calculate scores for each cluster
        for cluster in clusters:
            s_spatial = calculate_spatial_score(cluster)
            weather_obs = await _fetch_weather_for_cluster(cluster)
            w_weather = calculate_spore_index(weather_obs)
            risk = calculate_risk(cluster, s_spatial, w_weather)
            clusters_with_risk.append((cluster, risk))

        # 6. Filter for priority diseases
        priority_clusters = filter_priority_diseases(clusters_with_risk)

        # 7. Trigger hotspot events
        event_ids = trigger_hotspots(session, priority_clusters)

        # Commit the entire cycle's transaction
        session.commit()

        logger.info(
            "Surveillance cycle completed: clusters=%d priority=%d events=%d",
            len(clusters),
            len(priority_clusters),
            len(event_ids),
        )

    except Exception as exc:
        logger.exception("Surveillance cycle failed: %s", exc)
        session.rollback()

    finally:
        session.close()


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

async def run_monitor() -> None:
    """
    Public entry point for the background surveillance monitor.
    
    Runs continuously, executing _run_cycle() and sleeping for the
    configured interval. Gracefully handles asyncio.CancelledError
    to allow clean application shutdown.
    """
    logger.info("Surveillance monitor starting. Interval=%ds", MONITOR_INTERVAL_SECONDS)
    try:
        while True:
            await _run_cycle()
            await asyncio.sleep(MONITOR_INTERVAL_SECONDS)
    except asyncio.CancelledError:
        logger.info("Surveillance monitor shutting down.")
        raise  # re-raise so application shutdown proceeds correctly
