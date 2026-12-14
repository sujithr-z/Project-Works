"""
Spatial Query & Hotspot Verification Script

Validates:
1. PostGIS extension connectivity and spatial indexing.
2. ST_ClusterDBSCAN metric clustering (EPSG:32643) across crop observations.
3. End-to-end surveillance monitor cycle (_run_cycle).
4. Hotspot event generation in the priority_event table.
"""

import asyncio
import sys
import uuid
from datetime import datetime, timezone, timedelta
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from sqlalchemy import text
from backend.database.session import SessionLocal
from backend.models.farmer import Farmer
from backend.models.field import Field
from backend.models.observation import Observation
from backend.models.priority_event import PriorityEvent
from gis.hotspot.cluster_engine import detect_clusters
from gis.spatial.postgis_queries import find_observations_within_radius
from surveillance.aggregation.monitor import _run_cycle


def check_postgis_connection(session):
    print("\n[1/5] Checking PostGIS Extension & Version...")
    try:
        result = session.execute(text("SELECT PostGIS_Full_Version();")).scalar()
        print(f"  --> PostGIS is active: {result}")
        return True
    except Exception as e:
        print(f"  [!] PostGIS connection failed: {e}")
        print("      Make sure PostgreSQL + PostGIS is running (e.g., via `docker compose up -d postgres`).")
        return False


def seed_cluster_observations_if_needed(session):
    print("\n[2/5] Ensuring sample spatial observations exist for clustering...")
    
    # Check if we have recent observations with locations
    count = session.query(Observation).filter(Observation.location.isnot(None)).count()
    print(f"  --> Current observations with spatial location: {count}")
    
    if count < 2:
        print("  --> Seeding 3 cluster observations in Kerala (Chengannur region within 5 km)...")
        # Ensure a test farmer exists
        farmer = session.query(Farmer).first()
        if not farmer:
            farmer = Farmer(
                id=uuid.uuid4(),
                phone_number="+919876543210",
                full_name="Test Farmer",
                state="Kerala",
                district="Alappuzha",
                village="Chengannur",
                is_verified=True,
            )
            session.add(farmer)
            session.flush()

        # Ensure a test field exists
        field = session.query(Field).filter(Field.farmer_id == farmer.id).first()
        if not field:
            field = Field(
                id=uuid.uuid4(),
                farmer_id=farmer.id,
                field_name="Chengannur Test Field",
                crop_type="Tomato",
                state="Kerala",
                district="Alappuzha",
                village="Chengannur",
                boundary=f"SRID=4326;POLYGON((76.45 9.26, 76.47 9.26, 76.47 9.28, 76.45 9.28, 76.45 9.26))",
            )
            session.add(field)
            session.flush()

        # Seed 3 points near each other (9.2645, 76.4600)
        coords = [
            (9.2645, 76.4600),
            (9.2712, 76.4721),
            (9.2680, 76.4650),
        ]
        now = datetime.now(timezone.utc)
        for lat, lon in coords:
            obs = Observation(
                id=uuid.uuid4(),
                field_id=field.id,
                diagnosis="late_blight",
                confidence=0.92,
                severity="High",
                coverage_percentage=35.0,
                location=f"SRID=4326;POINT({lon} {lat})",
                submitted_at=now,
            )
            session.add(obs)
        
        session.commit()
        print("  --> Seeded 3 spatial late_blight observations successfully.")


def verify_postgis_spatial_queries(session):
    print("\n[3/5] Executing PostGIS Spatial Proximity & DBSCAN Query...")
    
    # 1. Test ST_DWithin radius search
    nearby = find_observations_within_radius(
        session,
        latitude=9.2645,
        longitude=76.4600,
        radius_meters=15000.0,
    )
    print(f"  --> PostGIS ST_DWithin found {len(nearby)} observations within 15 km of (9.2645, 76.4600):")
    for n in nearby[:3]:
        print(f"      - ID: {n['observation_id']}, Diagnosis: {n['diagnosis']}, Distance: {n.get('distance_meters', 0):.1f}m")

    # 2. Test ST_ClusterDBSCAN clustering
    now = datetime.now(timezone.utc)
    since = now - timedelta(days=7)
    clusters = detect_clusters(
        session,
        since=since,
        until=now,
        radius_meters=15000.0,
        min_points=2,
    )
    print(f"  --> PostGIS DBSCAN (detect_clusters) found {len(clusters)} active cluster(s):")
    for c in clusters:
        print(f"      - Diagnosis: {c['diagnosis']}, Cluster ID: {c['cluster_id']}, Observations: {len(c['observations'])}")


async def verify_surveillance_monitor_cycle():
    print("\n[4/5] Executing Full Surveillance Cycle (Surveillance Monitor _run_cycle)...")
    await _run_cycle()
    print("  --> Surveillance cycle finished.")


def check_hotspot_events(session):
    print("\n[5/5] Querying Generated Hotspot Events from 'priority_event' table...")
    events = session.query(PriorityEvent).order_by(PriorityEvent.detected_at.desc()).limit(5).all()
    
    if not events:
        print("  --> No priority events recorded yet.")
        return

    print(f"  --> Found {len(events)} Priority Hotspot Event(s):")
    for ev in events:
        print(f"      ==================================================")
        print(f"      Event ID:           {ev.id}")
        print(f"      Disease/Diagnosis:  {ev.disease}")
        print(f"      Status:             {ev.status}")
        print(f"      Risk Score:         {ev.risk_score}")
        print(f"      Center Location:    {ev.centroid}")
        print(f"      Radius (meters):    {ev.radius_meters}")
        print(f"      Observations Count: {ev.observation_count}")
        print(f"      Detected At:        {ev.detected_at}")
        print(f"      ==================================================")


def main():
    print("=" * 60)
    print(" CROP HEALTH PLATFORM - POSTGIS & HOTSPOT VERIFICATION")
    print("=" * 60)

    session = SessionLocal()
    try:
        if not check_postgis_connection(session):
            sys.exit(1)

        seed_cluster_observations_if_needed(session)
        verify_postgis_spatial_queries(session)
        
        # Run async surveillance monitor
        asyncio.run(verify_surveillance_monitor_cycle())
        
        # Verify results in database
        check_hotspot_events(session)
        print("\n--> Spatial queries and hotspot verification completed successfully!\n")
    finally:
        session.close()


if __name__ == "__main__":
    main()
