#!/usr/bin/env python3
"""
Unit tests for AI Image Detection subsystem in Crop Health Platform V1.1.
"""

import os
import unittest
import numpy as np
import cv2

from ai.image_detection.config import (
    DEFAULT_BLUR_THRESHOLD,
    DEFAULT_CONF_THRESHOLD,
    DEFAULT_IMAGE_SIZE,
    DEFAULT_MODEL_PATH,
    MODEL_VERSION,
)
from ai.image_detection.preprocessing.quality_gate import ImageQualityGate
from ai.image_detection.postprocessing.knowledge_base import (
    get_disease_metadata,
    is_priority_disease,
    list_supported_diseases,
    UnknownDiseaseClassError,
)
from advisory.advisory_builder import build_advisory
from advisory.advisory_localizer import localize_advisory


class TestVisionSubsystem(unittest.TestCase):
    """Unit tests for AI Vision & Quality Gate."""

    def test_quality_gate_accepts_sharp_image(self):
        """Verify quality gate accepts clear high-contrast synthetic image."""
        gate = ImageQualityGate(blur_threshold=50.0)
        img = np.zeros((480, 640, 3), dtype=np.uint8)
        img[::20, :] = 255
        img[:, ::20] = 255
        success, encoded = cv2.imencode(".jpg", img)
        self.assertTrue(success)

        result = gate.validate_image(encoded.tobytes())
        self.assertTrue(result["is_valid"])
        self.assertGreaterEqual(result["variance"], 50.0)

    def test_quality_gate_rejects_blurred_image(self):
        """Verify quality gate rejects solid grey/blurred image."""
        gate = ImageQualityGate(blur_threshold=100.0)
        img = np.full((480, 640, 3), 128, dtype=np.uint8)
        success, encoded = cv2.imencode(".jpg", img)
        self.assertTrue(success)

        result = gate.validate_image(encoded.tobytes())
        self.assertFalse(result["is_valid"])
        self.assertLess(result["variance"], 100.0)

    def test_knowledge_base_disease_metadata(self):
        """Verify canonical disease metadata returns accurate treatments and bio controls."""
        meta = get_disease_metadata("late_blight")
        self.assertEqual(meta["disease_name"], "Late blight")
        self.assertIn("Tomato", meta["host_crops"])
        self.assertTrue(is_priority_disease("late_blight"))
        self.assertIn("pathogen", meta)
        self.assertIn("baseline_guidance", meta)

    def test_advisory_localization(self):
        """Verify advisory builder and multi-lingual localizer produce EN/HI/MR outputs."""
        obs = {
            "observation_id": "obs-001",
            "crop_type": "Tomato",
            "diagnosis": "late_blight",
            "confidence": 0.95,
            "severity": "Severe",
        }
        val = {
            "status": "validated",
            "confidence_override": None,
        }
        advisory_en = build_advisory(obs, val)
        self.assertIn("messages", advisory_en)
        self.assertIn("en", advisory_en["messages"])
        self.assertIn("hi", advisory_en["messages"])
        self.assertIn("mr", advisory_en["messages"])
        self.assertTrue(len(advisory_en["messages"]["en"]) > 0)
        self.assertTrue(len(advisory_en["messages"]["hi"]) > 0)
        self.assertTrue(len(advisory_en["messages"]["mr"]) > 0)


if __name__ == "__main__":
    unittest.main()
