#!/usr/bin/env python3
"""
Unit tests for surveillance multi-factor composite risk engine.
"""

import unittest
from surveillance.risk.risk_engine import calculate_risk
from weather.processing.spore_index import calculate_spore_index


class TestRiskEngineSubsystem(unittest.TestCase):
    """Unit tests for composite risk scoring."""

    def test_composite_risk_calculation(self):
        """Verify 4-factor risk score calculation remains bounded in [0.0, 1.0]."""
        cluster = {
            "cluster_id": "test-c1",
            "diagnosis": "Tomato___Late_blight",
            "observations": [
                {"confidence": 0.94, "severity": "High"},
                {"confidence": 0.88, "severity": "Severe"},
            ],
        }

        # Spatial score: 0.75, Weather score: 0.80
        score = calculate_risk(cluster, spatial_score=0.75, weather_score=0.80)
        self.assertGreaterEqual(score, 0.0)
        self.assertLessEqual(score, 1.0)
        # Expected: 0.35*0.75 + 0.25*0.80 + 0.20*0.91 + 0.20*0.875 = 0.2625 + 0.20 + 0.182 + 0.175 = 0.8195
        self.assertAlmostEqual(score, 0.82, places=2)

    def test_spore_index_calculation(self):
        """Verify fungal spore incubation index calculation from weather."""
        spore_idx = calculate_spore_index(
            temperature_c=28.0,
            relative_humidity=90.0,
            rainfall_mm=12.0,
            leaf_wetness=True,
        )
        self.assertGreater(spore_idx, 0.7)  # High fungal risk in warm wet conditions


if __name__ == "__main__":
    unittest.main()
