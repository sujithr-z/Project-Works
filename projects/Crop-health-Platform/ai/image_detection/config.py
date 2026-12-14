# ai/image-detection/config.py

"""
AI Vision subsystem configuration.

This module is the single source of truth for AI inference and preprocessing
parameters used by the Crop Health Vision pipeline. It is intentionally
module-local (separate from backend/config/settings.py) so the AI subsystem
remains independently importable and testable.

Responsibilities:
- Own model identity (path, name, version)
- Own image preprocessing size
- Own quality-gate blur threshold (architecture-locked at 100.0)
- Own inference hyperparameters (confidence / IoU thresholds)
- Support environment-variable overrides for deployment flexibility
- Validate structural correctness at import time

This module is SIDE-EFFECT-FREE:
- Does NOT load PyTorch models
- Does NOT run cv2.Laplacian or any image processing
- Does NOT import YOLO
- Does NOT validate that MODEL_PATH exists on disk (that's
  model_registry.py / detector.py's job at load time)

Environment variable overrides (all optional, fall back to defaults):
    AI_MODEL_PATH
    AI_MODEL_NAME
    AI_MODEL_VERSION
    AI_IMAGE_SIZE
    AI_BLUR_THRESHOLD
    AI_CONFIDENCE_THRESHOLD
    AI_IOU_THRESHOLD
"""

import os


# ---------------------------------------------------------------------------
# Environment-variable helpers (with strict type conversion)
# ---------------------------------------------------------------------------


def _get_float_env(name: str, default: float) -> float:
    """Read a float from the environment, falling back to default."""
    value = os.environ.get(name)
    if value is None or value == "":
        return default
    try:
        return float(value)
    except ValueError as e:
        raise ValueError(
            f"Environment variable {name}={value!r} is not a valid float"
        ) from e


def _get_int_env(name: str, default: int) -> int:
    """Read an integer from the environment, falling back to default."""
    value = os.environ.get(name)
    if value is None or value == "":
        return default
    try:
        return int(value)
    except ValueError as e:
        raise ValueError(
            f"Environment variable {name}={value!r} is not a valid integer"
        ) from e


# ---------------------------------------------------------------------------
# Model identity
# ---------------------------------------------------------------------------
# Architecture specifies: data/models/best.pt as the YOLOv8s weights file.
# MODEL_NAME / MODEL_VERSION are runtime provenance metadata (Option A:
# not persisted to the observation table — see model_registry.py).

MODEL_PATH: str = os.environ.get("AI_MODEL_PATH", "data/models/best.pt")
DEFAULT_MODEL_PATH: str = MODEL_PATH
FALLBACK_MODEL_PATH: str = MODEL_PATH
MODEL_NAME: str = os.environ.get("AI_MODEL_NAME", "crop-health-yolov8s")
MODEL_VERSION: str = os.environ.get("AI_MODEL_VERSION", "1.0.0")


# ---------------------------------------------------------------------------
# Image preprocessing
# ---------------------------------------------------------------------------
# Architecture specifies normalized/resized 640×640 images before YOLO.

IMAGE_SIZE: int = _get_int_env("AI_IMAGE_SIZE", 640)


# ---------------------------------------------------------------------------
# Quality gate
# ---------------------------------------------------------------------------
# Architecture-locked value: σ² (Laplacian variance) < 100.0 → reject.
# This threshold is specified by the V1.1 blueprint, not invented here.

BLUR_THRESHOLD: float = _get_float_env("AI_BLUR_THRESHOLD", 100.0)


# ---------------------------------------------------------------------------
# Inference hyperparameters
# ---------------------------------------------------------------------------
# IMPORTANT: These are PROJECT DEFAULTS, not architecture-locked values.
# The V1.1 blueprint does not specify numerical confidence/IoU thresholds.
# These defaults should be tuned against the labelled crop-disease dataset
# to balance precision/recall for the deployed YOLOv8s weights.
#
# Override via environment variables (AI_CONFIDENCE_THRESHOLD, AI_IOU_THRESHOLD)
# for different deployment stages (development / testing / production).

CONFIDENCE_THRESHOLD: float = _get_float_env("AI_CONFIDENCE_THRESHOLD", 0.25)
DEFAULT_CONF_THRESHOLD: float = CONFIDENCE_THRESHOLD
IOU_THRESHOLD: float = _get_float_env("AI_IOU_THRESHOLD", 0.45)
DEFAULT_IOU_THRESHOLD: float = IOU_THRESHOLD
DEFAULT_IMAGE_SIZE: int = IMAGE_SIZE
DEFAULT_IMG_SIZE: int = IMAGE_SIZE
DEFAULT_BLUR_THRESHOLD: float = BLUR_THRESHOLD


# ---------------------------------------------------------------------------
# Structural validation (at import time)
# ---------------------------------------------------------------------------
# These checks ensure the configuration is structurally sound before any
# downstream module attempts to use it. Note: we intentionally do NOT
# validate that MODEL_PATH exists on disk — that's the responsibility of
# model_registry.py / detector.py at model-load time, because this module
# must remain side-effect-free and importable even in environments where
# the weights file is not yet deployed (e.g., unit tests, CI).

if not MODEL_PATH or not MODEL_PATH.strip():
    raise ValueError(
        "AI_MODEL_PATH cannot be empty. "
        "Set the AI_MODEL_PATH environment variable or provide a default."
    )

if not MODEL_NAME or not MODEL_NAME.strip():
    raise ValueError(
        "AI_MODEL_NAME cannot be empty. "
        "Set the AI_MODEL_NAME environment variable or provide a default."
    )

if not MODEL_VERSION or not MODEL_VERSION.strip():
    raise ValueError(
        "AI_MODEL_VERSION cannot be empty. "
        "Set the AI_MODEL_VERSION environment variable or provide a default."
    )

if IMAGE_SIZE <= 0:
    raise ValueError(
        f"AI_IMAGE_SIZE must be > 0, got {IMAGE_SIZE}. "
        f"Check the AI_IMAGE_SIZE environment variable."
    )

if BLUR_THRESHOLD < 0.0:
    raise ValueError(
        f"AI_BLUR_THRESHOLD must be >= 0.0, got {BLUR_THRESHOLD}. "
        f"Check the AI_BLUR_THRESHOLD environment variable."
    )

if not (0.0 < CONFIDENCE_THRESHOLD < 1.0):
    raise ValueError(
        f"AI_CONFIDENCE_THRESHOLD must be in the open interval (0.0, 1.0), "
        f"got {CONFIDENCE_THRESHOLD}. "
        f"Check the AI_CONFIDENCE_THRESHOLD environment variable."
    )

if not (0.0 < IOU_THRESHOLD < 1.0):
    raise ValueError(
        f"AI_IOU_THRESHOLD must be in the open interval (0.0, 1.0), "
        f"got {IOU_THRESHOLD}. "
        f"Check the AI_IOU_THRESHOLD environment variable."
    )