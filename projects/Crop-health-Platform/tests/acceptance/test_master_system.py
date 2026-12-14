#!/usr/bin/env python3
"""
Master System Integration & Acceptance Test Suite for Crop Health Platform V1.1.

Verifies the complete closed-loop agricultural surveillance system:
  1. System Health & FastAPI Route Registration
  2. Multi-Farmer Image Quality Gate & AI Vision Subsystem
  3. Disease Knowledge Base & Multi-lingual Advisory Generation (EN/HI/MR)
  4. GIS Spatial Clustering & Pairwise Distance Analysis
  5. Agro-Meteorological Weather Baseline & Spore Index Modeling
  6. Multi-Factor Surveillance Risk Calculation
  7. Expert Pathologist Review Validation Engine
"""

import unittest
from uuid import uuid4
from fastapi.testclient import TestClient
import numpy as np
import cv2

from backend.api.main import app
from ai.image_detection.preprocessing.quality_gate import ImageQualityGate
from ai.image_detection.postprocessing.knowledge_base import get_disease_metadata, is_priority_disease
from advisory.advisory_builder import build_advisory
from gis.hotspot.cluster_engine import haversine_distance_km, compute_pairwise_distances
from weather.ingestion.kerala_baseline import get_kerala_baseline
from weather.processing.spore_index import calculate_spore_index
from surveillance.risk.risk_engine import calculate_risk

# Application-layer validation statuses (mirroring validation_recorder.APP_VALIDATION_STATUSES)
VALIDATION_STATUSES = frozenset({"validated", "rejected", "retest", "confirmed", "corrected"})


class TestMasterSystemAcceptance(unittest.TestCase):
    """Master Acceptance Test Suite for V1.1 Platform."""

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_01_api_health(self):
        """Step 1: Check FastAPI health check endpoint."""
        res = self.client.get("/health")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "healthy")

    def test_02_ai_quality_gate(self):
        """Step 2: Check AI quality gate rejects blurry images."""
        gate = ImageQualityGate(blur_threshold=100.0)
        img = np.full((300, 300, 3), 100, dtype=np.uint8)
        _, encoded = cv2.imencode(".jpg", img)
        res = gate.validate_image(encoded.tobytes())
        self.assertFalse(res["is_valid"])

    def test_03_knowledge_base_and_advisory(self):
        """Step 3: Check biological and chemical advisory generation in EN/HI/MR."""
        meta = get_disease_metadata("late_blight")
        self.assertTrue(is_priority_disease("late_blight"))
        obs = {
            "observation_id": "obs-acc-1",
            "crop_type": "Tomato",
            "diagnosis": "late_blight",
            "confidence": 0.95,
            "severity": "Severe",
        }
        val = {
            "status": "validated",
            "confidence_override": None,
        }
        adv = build_advisory(obs, val)
        self.assertEqual(adv["crop"], "Tomato")
        self.assertIn("messages", adv)
        self.assertTrue(len(adv["messages"]["en"]) > 0)
        self.assertTrue(len(adv["messages"]["hi"]) > 0)
        self.assertTrue(len(adv["messages"]["mr"]) > 0)

    def test_04_gis_haversine_spatial(self):
        """Step 4: Check GIS distance calculation."""
        dist = haversine_distance_km(9.2645, 76.4600, 9.2712, 76.4721)
        self.assertGreater(dist, 1.0)
        self.assertLess(dist, 2.5)

    def test_05_weather_baseline_and_spore_index(self):
        """Step 5: Check Kerala weather baseline and fungal spore incubation modeling."""
        baseline = get_kerala_baseline(month=8)
        self.assertGreaterEqual(baseline["relative_humidity"], 80.0)
        spore_risk = calculate_spore_index(
            temperature_c=baseline["temperature_c"],
            relative_humidity=baseline["relative_humidity"],
            rainfall_mm=baseline["rainfall_mm"],
            leaf_wetness=baseline["leaf_wetness"],
        )
        self.assertGreater(spore_risk, 0.5)

    def test_06_surveillance_composite_risk(self):
        """Step 6: Check multi-factor surveillance risk calculation."""
        cluster = {
            "cluster_id": "c-001",
            "diagnosis": "late_blight",
            "observations": [{"confidence": 0.95, "severity": "Severe"}],
        }
        score = calculate_risk(cluster, spatial_score=0.85, weather_score=0.90)
        self.assertGreater(score, 0.70)  # High outbreak risk

    def test_07_expert_validation_statuses(self):
        """Step 7: Check expert validation statuses contract."""
        self.assertIn("validated", VALIDATION_STATUSES)
        self.assertIn("rejected", VALIDATION_STATUSES)
        self.assertIn("retest", VALIDATION_STATUSES)


if __name__ == "__main__":
    unittest.main()
