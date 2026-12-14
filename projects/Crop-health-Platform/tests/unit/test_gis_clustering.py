#!/usr/bin/env python3
"""
Unit tests for GIS Geospatial Clustering and Haversine calculations.
"""

import unittest
from gis.hotspot.cluster_engine import haversine_distance_km, compute_pairwise_distances
from gis.spatial.distance_calculator import calculate_distance_km


class TestGISSubsystem(unittest.TestCase):
    """Unit tests for GIS spatial geometry & distance calculations."""

    def test_haversine_distance_known_points(self):
        """Test Haversine distance calculation between two known Kerala coordinates."""
        # Point 1: Chengannur (9.2645, 76.4600)
        # Point 2: Mavelikara (9.2712, 76.4721)
        dist = haversine_distance_km(9.2645, 76.4600, 9.2712, 76.4721)
        self.assertAlmostEqual(dist, 1.52, places=1)

    def test_zero_distance_same_point(self):
        """Distance between identical points must be exactly 0.0."""
        dist = haversine_distance_km(9.2645, 76.4600, 9.2645, 76.4600)
        self.assertEqual(dist, 0.0)

    def test_pairwise_distance_matrix(self):
        """Test pairwise distance calculation for a set of farm points."""
        detections = [
            {"latitude": 9.2645, "longitude": 76.4600, "farmer_id": "F1"},
            {"latitude": 9.2712, "longitude": 76.4721, "farmer_id": "F2"},
            {"latitude": 9.2800, "longitude": 76.4800, "farmer_id": "F3"},
        ]
        pairs = compute_pairwise_distances(detections)
        self.assertEqual(len(pairs), 3)  # C(3, 2) = 3 pairs
        for p in pairs:
            self.assertGreater(p["distance_km"], 0.0)


if __name__ == "__main__":
    unittest.main()
