# ai/image-detection/service.py

"""
AI Vision subsystem orchestration service.

This module provides the single public entry point `analyze_image(image_bytes)`
for the Crop Health AI Vision pipeline. It coordinates four specialized stages:

    image_bytes
        │
        ▼
    [1] quality_gate.py        — image sharpness validation
        │
        ▼
    [2] detector.py            — YOLOv8s inference
        │
        ▼
    [3] postprocessor.py       — bounding-box coverage & severity
        │
        ▼
    [4] knowledge_base.py      — disease metadata lookup
        │
        ▼
    structured AI result

This module is intentionally thin:
- Does NOT implement image processing or Laplacian calculation
- Does NOT execute YOLO inference
- Does NOT calculate coverage or severity math
- Does NOT contain disease taxonomy
- Does NOT access databases, PostGIS, or SQLAlchemy
- Does NOT handle HTTP, JWT, sessions, or notifications
- Does NOT generate advisories or TTS audio

Configuration is sourced from config.py and model_registry.py — no thresholds
are hardcoded in this file.

Error semantics:
- Quality-gate failure: structured 'rejected' result (NOT an exception)
- Zero detections: valid 'no_detection' result (NOT an exception)
- Corrupted bytes: InvalidImageError propagates from quality_gate
- Unknown class_label: UnknownDiseaseClassError propagates from knowledge_base
  (model/knowledge-base drift is a configuration error, not a silent fallback)
"""

from typing import Any

import cv2
import numpy as np

from ai.image_detection import config
from ai.image_detection.inference import detector, model_registry
from ai.image_detection.postprocessing import knowledge_base, postprocessor
from ai.image_detection.postprocessing.postprocessor import (
    HIGH_MAX,
    LOW_MAX,
    MODERATE_MAX,
)
from ai.image_detection.preprocessing import quality_gate


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def analyze_image(image_bytes: bytes) -> dict:
    """
    Run the full AI Vision pipeline on raw uploaded image bytes.

    This is the single entry point for the AI subsystem. Backend services
    (e.g., observation_service.py) call this function and receive a structured
    result dict without needing to understand YOLO, OpenCV, severity math,
    or disease taxonomy internals.

    Args:
        image_bytes: Raw bytes of the uploaded image file.

    Returns:
        Structured result dict with one of three statuses:

        'rejected':
            Image failed the quality gate (too blurry). Detector is NOT called.
            Contains quality metrics and null diagnosis fields.

        'no_detection':
            Image passed quality gate, but YOLO found no recognized targets.
            diagnosis=None, disease=None, severity=None, coverage=0.0.

        'success':
            Image passed quality gate, YOLO produced detections, postprocessing
            computed coverage/severity, and knowledge base returned metadata.
            Contains primary diagnosis plus full diagnoses list.

    Raises:
        InvalidImageError: If image_bytes are empty, corrupted, or non-image
            data. Propagated from quality_gate.py — service does not attempt
            inference on bytes that failed to decode.
        UnknownDiseaseClassError: If YOLO emits a class_label not registered
            in the knowledge base. Propagated uncaught — model/knowledge-base
            drift is a configuration error, not a silent fallback.
        ModelRegistryError / RuntimeError: If the model cannot be loaded or
            inference fails. These are system errors, not domain outcomes.

    Example:
        >>> result = analyze_image(image_bytes)
        >>> result["status"]
        'success'
        >>> result["diagnosis"]
        'late_blight'
        >>> result["severity"]
        'Moderate'
    """
    # ── Step 1: Quality gate ────────────────────────────────────────────
    # Uses the architecture-locked blur threshold from config.py (100.0).
    # InvalidImageError propagates if bytes are empty/corrupted/non-image.
    quality = quality_gate.evaluate_image_quality(
        image_bytes,
        threshold=config.BLUR_THRESHOLD,
    )

    if not quality["passed"]:
        # Quality failure is an expected domain outcome (farmer took a blurry
        # photo), NOT a system error. Return a structured result and STOP —
        # do NOT invoke the detector, postprocessor, or knowledge base.
        return _build_rejected_result(quality)

    # ── Step 2: Decode image for inference ──────────────────────────────
    # The quality gate decoded the image internally but did not expose it.
    # We decode again here; the small overhead keeps module boundaries clean.
    # If quality_gate passed, this decode should also succeed — but we still
    # raise InvalidImageError defensively if it fails.
    image = _decode_image_for_inference(image_bytes)

    # ── Step 3: YOLO inference ──────────────────────────────────────────
    # Detector uses configuration from model_registry.py (which sources
    # confidence/IoU/image_size from config.py). No thresholds hardcoded here.
    detections = detector.detect(image)

    # ── Step 4: Zero detections ─────────────────────────────────────────
    # A valid image with no recognized targets is a legitimate inference
    # outcome, NOT an error. Return a structured 'no_detection' result.
    if not detections:
        return _build_no_detection_result(quality)

    # ── Step 5: Postprocess detections ──────────────────────────────────
    # Postprocessor calculates per-detection coverage and severity, plus
    # aggregate union-based coverage and overall severity for the image.
    postprocessed = postprocessor.postprocess_detections(
        detections,
        image_width=config.IMAGE_SIZE,
        image_height=config.IMAGE_SIZE,
    )

    # ── Step 6: Knowledge base lookup per unique class_label ────────────
    # Look up pathology metadata for EACH unique disease class detected,
    # not just the first one. UnknownDiseaseClassError propagates uncaught
    # if the model emits a class the knowledge base doesn't recognize —
    # this is model/knowledge-base drift and must not be silently degraded.
    unique_classes = sorted({det["class_label"] for det in detections})
    disease_metadata = {
        class_label: knowledge_base.get_disease_metadata(class_label)
        for class_label in unique_classes
    }

    # ── Step 7: Build per-class diagnoses ───────────────────────────────
    diagnoses = _build_diagnoses_list(postprocessed["detections"])

    # ── Step 8: Select primary diagnosis ────────────────────────────────
    # The backend contract requires a singular diagnosis/confidence/severity/
    # coverage. Selection is deterministic (documented in _select_primary_diagnosis).
    primary = _select_primary_diagnosis(diagnoses)

    # ── Step 9: Assemble final result ───────────────────────────────────
    return _build_success_result(
        quality=quality,
        postprocessed=postprocessed,
        disease_metadata=disease_metadata,
        diagnoses=diagnoses,
        primary=primary,
    )


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _decode_image_for_inference(image_bytes: bytes) -> np.ndarray:
    """
    Decode image bytes to a BGR numpy array for YOLO inference.

    This is a separate decode from quality_gate.py's internal decode;
    the quality gate's decoded image is not exposed. The small overhead
    is acceptable and keeps module boundaries clean.

    Raises:
        InvalidImageError: If decoding fails (should not happen if
            quality_gate already validated the bytes).
    """
    img_array = np.frombuffer(image_bytes, dtype=np.uint8)
    img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
    if img is None:
        raise quality_gate.InvalidImageError(
            "Failed to decode image bytes for inference after quality gate passed. "
            "The bytes may be partially corrupted."
        )
    return img


def _build_diagnoses_list(enriched_detections: list[dict]) -> list[dict]:
    """
    Group enriched detections by class_label and aggregate metrics.

    For each unique class_label present in the detections:
    - confidence = max confidence among detections of this class
    - coverage = sum of per-detection coverage_percentage
    - severity = re-classified from aggregated coverage using the same
      thresholds as postprocessor.py (LOW_MAX, MODERATE_MAX, HIGH_MAX)
    - detection_count = number of detections of this class

    This preserves full multi-disease information rather than silently
    discarding all but the primary diagnosis.
    """
    class_data: dict[str, dict[str, Any]] = {}

    for det in enriched_detections:
        label = det["class_label"]
        if label not in class_data:
            class_data[label] = {
                "class_label": label,
                "class_id": det["class_id"],
                "max_confidence": 0.0,
                "total_coverage": 0.0,
                "detection_count": 0,
            }
        entry = class_data[label]
        entry["max_confidence"] = max(entry["max_confidence"], det["confidence"])
        entry["total_coverage"] += det["coverage_percentage"]
        entry["detection_count"] += 1

    diagnoses = []
    for entry in class_data.values():
        aggregated_coverage = round(entry["total_coverage"], 2)
        diagnoses.append(
            {
                "class_label": entry["class_label"],
                "class_id": entry["class_id"],
                "confidence": round(entry["max_confidence"], 4),
                "coverage": aggregated_coverage,
                "severity": _classify_aggregated_severity(aggregated_coverage),
                "detection_count": entry["detection_count"],
            }
        )

    return diagnoses


def _classify_aggregated_severity(coverage: float) -> str:
    """
    Classify severity from aggregated coverage using the same thresholds
    as postprocessor.py. Imported as constants (LOW_MAX, MODERATE_MAX,
    HIGH_MAX) to avoid duplicating magic numbers.
    """
    if coverage < LOW_MAX:
        return "Low"
    if coverage < MODERATE_MAX:
        return "Moderate"
    if coverage < HIGH_MAX:
        return "High"
    return "Severe"


def _select_primary_diagnosis(diagnoses: list[dict]) -> dict:
    """
    Select the primary diagnosis from the list of per-class diagnoses.

    Selection rule (deterministic, reproducible):
        1. Highest confidence (descending)
        2. Tiebreak: highest aggregated coverage (descending)
        3. Tiebreak: class_label alphabetical order (ascending)

    The alphabetical tiebreak ensures that if two classes have identical
    confidence and coverage (rare but possible), the result is still
    deterministic regardless of detection order or hash randomization.

    Example:
        diagnoses = [
            {"class_label": "late_blight",  "confidence": 0.91, "coverage": 14.7},
            {"class_label": "early_blight", "confidence": 0.91, "coverage": 14.7},
        ]
        → primary = early_blight (alphabetical tiebreak)
    """
    return sorted(
        diagnoses,
        key=lambda d: (-d["confidence"], -d["coverage"], d["class_label"]),
    )[0]


def _get_model_provenance() -> dict | None:
    """
    Retrieve runtime model provenance metadata.

    Returns a dict with model_name and version from model_registry.py,
    or None if the registry is unavailable.

    IMPORTANT: This is optional RUNTIME metadata. It is NOT persisted to
    the observation table — the seven-table database schema is frozen
    without a model_version column. If model provenance ever needs to be
    persisted, that requires an explicit schema/migration change, not a
    silent addition here.
    """
    try:
        metadata = model_registry.get_active_model()
        return {
            "model_name": metadata["model_name"],
            "version": metadata["version"],
        }
    except Exception:
        # Model registry failure should not break the analysis result.
        # The provenance is optional runtime metadata.
        return None


# ---------------------------------------------------------------------------
# Result builders
# ---------------------------------------------------------------------------


def _build_rejected_result(quality: dict) -> dict:
    """
    Build result for quality-gate rejection.

    Status 'rejected' means the image was too blurry for reliable inference.
    The detector was NOT called. This is an expected domain outcome (farmer
    took a blurry photo), not a system error.
    """
    return {
        "status": "rejected",
        "reason": "image_quality",
        "quality": quality,
        "diagnosis": None,
        "confidence": None,
        "severity": None,
        "coverage": None,
        "disease": None,
        "detections": [],
        "diagnoses": [],
        "total_coverage_percentage": 0.0,
        "overall_severity": None,
        "model": _get_model_provenance(),
    }


def _build_no_detection_result(quality: dict) -> dict:
    """
    Build result for valid image with zero detections.

    Status 'no_detection' means the image passed quality control and YOLO
    executed successfully, but found no recognized targets. This is a
    legitimate inference outcome.

    Note: severity is None (not 'Low') to avoid misleadingly implying
    that a disease is present at low severity. coverage=0.0 is definitive.
    """
    return {
        "status": "no_detection",
        "quality": quality,
        "diagnosis": None,
        "confidence": None,
        "severity": None,
        "coverage": 0.0,
        "disease": None,
        "detections": [],
        "diagnoses": [],
        "total_coverage_percentage": 0.0,
        "overall_severity": None,
        "model": _get_model_provenance(),
    }


def _build_success_result(
    quality: dict,
    postprocessed: dict,
    disease_metadata: dict,
    diagnoses: list[dict],
    primary: dict,
) -> dict:
    """
    Build result for successful analysis with detections.

    Contains:
    - Primary diagnosis (selected by highest confidence → coverage → class_label)
    - Full diagnoses list (all unique classes with aggregated metrics)
    - All postprocessed detections (with per-detection coverage/severity)
    - Disease metadata for the primary diagnosis
    - Aggregate coverage and overall severity from postprocessor
    """
    primary_label = primary["class_label"]
    return {
        "status": "success",
        "quality": quality,
        "diagnosis": primary_label,
        "confidence": primary["confidence"],
        "severity": primary["severity"],
        "coverage": primary["coverage"],
        "disease": disease_metadata[primary_label],
        "detections": postprocessed["detections"],
        "diagnoses": diagnoses,
        "total_coverage_percentage": postprocessed["total_coverage_percentage"],
        "overall_severity": postprocessed["overall_severity"],
        "model": _get_model_provenance(),
    }