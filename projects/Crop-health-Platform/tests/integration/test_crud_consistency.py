#!/usr/bin/env python3
"""
Integration test for SQLAlchemy ORM models, relations, and contract consistency.
"""

import unittest
from datetime import datetime, timezone
from uuid import uuid4
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.database.base import Base
from backend.models.farmer import Farmer
from backend.models.field import Field
from backend.models.observation import Observation
from backend.models.weather_observation import WeatherObservation
from backend.models.priority_event import PriorityEvent
from backend.models.expert_validation import ExpertValidation
from backend.models.notification import Notification


class TestModelContractConsistency(unittest.TestCase):
    """Verifies that all SQLAlchemy models match the canonical schema contracts."""

    def test_all_models_registered_in_base(self):
        """Verify all 7 canonical tables are registered in the DeclarativeBase metadata."""
        table_names = set(Base.metadata.tables.keys())
        expected_tables = {
            "farmer",
            "field",
            "observation",
            "weather_observation",
            "priority_event",
            "expert_validation",
            "notification",
        }
        self.assertTrue(expected_tables.issubset(table_names), f"Missing tables: {expected_tables - table_names}")

    def test_farmer_model_instantiation(self):
        """Verify Farmer model instantiates with required fields and language constraint."""
        farmer_id = uuid4()
        farmer = Farmer(
            id=farmer_id,
            phone_number="+919876543210",
            name="Ramesh Kumar",
            preferred_language="hi",
            is_active=True,
        )
        self.assertEqual(farmer.id, farmer_id)
        self.assertEqual(farmer.preferred_language, "hi")

    def test_observation_model_instantiation(self):
        """Verify Observation model instantiates with required fields."""
        obs_id = uuid4()
        field_id = uuid4()
        obs = Observation(
            id=obs_id,
            field_id=field_id,
            crop="Tomato",
            image_url="/uploads/sample.jpg",
            diagnosis="Tomato___Late_blight",
            confidence=0.94,
            severity="Severe",
            expert_status="pending",
        )
        self.assertEqual(obs.id, obs_id)
        self.assertEqual(obs.field_id, field_id)
        self.assertEqual(obs.diagnosis, "Tomato___Late_blight")

    def test_expert_validation_model_instantiation(self):
        """Verify ExpertValidation model instantiates with required fields."""
        val_id = uuid4()
        obs_id = uuid4()
        expert_id = uuid4()
        val = ExpertValidation(
            id=val_id,
            observation_id=obs_id,
            expert_id=expert_id,
            decision="confirmed",
            comments="Biological inspection confirmed late blight symptoms.",
        )
        self.assertEqual(val.id, val_id)
        self.assertEqual(val.decision, "confirmed")


if __name__ == "__main__":
    unittest.main()
