# database/seeds/seed_farmers.py

"""
Seed development and demo farmers.

This script inserts deterministic demo farmer records for local development
and automated testing. It also inserts the well-known placeholder UUIDs used
by the route-layer authentication placeholders during local development.

It does NOT create or modify database schema.
Schema management is handled by Alembic and database/schema/schema.sql.
"""

from uuid import UUID

from sqlalchemy import select

from backend.database.session import SessionLocal
from backend.models.farmer import Farmer


# ---------------------------------------------------------------------------
# Placeholder UUIDs referenced by backend route-level authentication
# placeholders while the full JWT/OAuth2 implementation is being wired up.
# These rows MUST exist in the farmer table for the dev-mode auth shims to resolve
# a valid farmer identity.
# ---------------------------------------------------------------------------

DEV_PLACEHOLDER_FARMER_ID = UUID("00000000-0000-0000-0000-000000000001")
DEV_PLACEHOLDER_EXPERT_ID = UUID("00000000-0000-0000-0000-0000000000ff")


# ---------------------------------------------------------------------------
# Demo farmer dataset
# ---------------------------------------------------------------------------

SEED_FARMERS = [
    {
        "id": DEV_PLACEHOLDER_FARMER_ID,
        "phone_number": "9000000001",
        "name": "Demo Farmer One",
        "preferred_language": "en",
    },
    {
        "phone_number": "9000000002",
        "name": "Demo Farmer Two",
        "preferred_language": "hi",
    },
    {
        "phone_number": "9000000003",
        "name": "Demo Farmer Three",
        "preferred_language": "mr",
    },
    {
        "id": DEV_PLACEHOLDER_EXPERT_ID,
        "phone_number": "9000000004",
        "name": "Demo Agronomist / Expert",
        "preferred_language": "en",
    },
]


# ---------------------------------------------------------------------------
# Seed function
# ---------------------------------------------------------------------------

def seed_farmers() -> None:
    """Insert the demo farmers if they do not already exist."""

    db = SessionLocal()

    try:
        inserted = 0
        skipped = 0

        for farmer_data in SEED_FARMERS:
            existing_farmer = db.scalar(
                select(Farmer).where(
                    Farmer.phone_number == farmer_data["phone_number"]
                )
            )

            if existing_farmer is not None:
                skipped += 1
                continue

            kwargs = {
                "phone_number": farmer_data["phone_number"],
                "name": farmer_data["name"],
                "preferred_language": farmer_data["preferred_language"],
                "is_active": True,
            }
            if "id" in farmer_data:
                kwargs["id"] = farmer_data["id"]

            farmer = Farmer(**kwargs)
            db.add(farmer)
            inserted += 1

        db.commit()

        print(
            f"Farmer seed completed: "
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
    seed_farmers()


# Alias for backward compatibility
main = seed_farmers
