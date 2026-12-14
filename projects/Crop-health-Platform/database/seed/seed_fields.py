# database/seeds/seed_fields.py

"""
Seed development/demo fields.

This script inserts deterministic demo field records for local
development and testing. It depends on seed_farmers.py having
already populated the demo farmer records.

It does NOT create or modify database schema.
Schema management is handled by Alembic.
"""

from datetime import date

from geoalchemy2.elements import WKTElement
from sqlalchemy import select

from backend.database.session import SessionLocal
from backend.models.farmer import Farmer
from backend.models.field import Field


# ---------------------------------------------------------------------------
# Demo field data
# ---------------------------------------------------------------------------

SEED_FIELDS = [
    {
        "farmer_phone_number": "9000000001",
        "name": "North Demo Field",
        "location": "POINT(76.5560 9.3850)",
        "boundary": (
            "POLYGON(("
            "76.5550 9.3840,"
            "76.5570 9.3840,"
            "76.5570 9.3860,"
            "76.5550 9.3860,"
            "76.5550 9.3840"
            "))"
        ),
        "crop_id": "tomato",
        "crop_name": "Tomato",
        "variety": "Arka Rakshak",
        "planting_date": date(2026, 7, 15),
    },
    {
        "farmer_phone_number": "9000000001",
        "name": "South Demo Field",
        "location": "POINT(76.5580 9.3820)",
        "boundary": (
            "POLYGON(("
            "76.5570 9.3810,"
            "76.5590 9.3810,"
            "76.5590 9.3830,"
            "76.5570 9.3830,"
            "76.5570 9.3810"
            "))"
        ),
        "crop_id": "tomato",
        "crop_name": "Tomato",
        "variety": "Arka Vikas",
        "planting_date": date(2026, 7, 20),
    },
    {
        "farmer_phone_number": "9000000002",
        "name": "Demo Wheat Field",
        "location": "POINT(76.5600 9.3900)",
        "boundary": (
            "POLYGON(("
            "76.5590 9.3890,"
            "76.5610 9.3890,"
            "76.5610 9.3910,"
            "76.5590 9.3910,"
            "76.5590 9.3890"
            "))"
        ),
        "crop_id": "wheat",
        "crop_name": "Wheat",
        "variety": "HD 2967",
        "planting_date": date(2026, 11, 10),
    },
    {
        "farmer_phone_number": "9000000003",
        "name": "Demo Soybean Field",
        "location": "POINT(76.5500 9.3800)",
        "boundary": (
            "POLYGON(("
            "76.5490 9.3790,"
            "76.5510 9.3790,"
            "76.5510 9.3810,"
            "76.5490 9.3810,"
            "76.5490 9.3790"
            "))"
        ),
        "crop_id": "soybean",
        "crop_name": "Soybean",
        "variety": "JS 335",
        "planting_date": date(2026, 6, 25),
    },
]


# ---------------------------------------------------------------------------
# Seed function
# ---------------------------------------------------------------------------

def seed_fields() -> None:
    """
    Insert demo fields if they do not already exist.
    Assumes demo farmers have already been seeded.
    """

    db = SessionLocal()

    try:
        inserted = 0
        skipped = 0

        for field_data in SEED_FIELDS:
            # Lookup farmer by phone number
            farmer = db.scalar(
                select(Farmer).where(
                    Farmer.phone_number == field_data["farmer_phone_number"]
                )
            )

            if farmer is None:
                raise RuntimeError(
                    f"Demo farmer {field_data['farmer_phone_number']} not found. "
                    f"Run seed_farmers.py first."
                )

            # Check if field already exists for this farmer (idempotency)
            existing_field = db.scalar(
                select(Field).where(
                    Field.farmer_id == farmer.id,
                    Field.name == field_data["name"],
                )
            )

            if existing_field is not None:
                skipped += 1
                continue

            # Construct spatial geometries
            location_geom = WKTElement(field_data["location"], srid=4326)
            boundary_geom = WKTElement(field_data["boundary"], srid=4326)

            field = Field(
                farmer_id=farmer.id,
                name=field_data["name"],
                location=location_geom,
                boundary=boundary_geom,
                crop_id=field_data["crop_id"],
                crop_name=field_data["crop_name"],
                variety=field_data["variety"],
                planting_date=field_data["planting_date"],
            )

            db.add(field)
            inserted += 1

        db.commit()

        print(
            f"Field seed completed: "
            f"{inserted} inserted, {skipped} already existed."
        )

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


# ---------------------------------------------------------------------------
# Script entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    seed_fields()