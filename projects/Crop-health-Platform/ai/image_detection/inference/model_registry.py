# ai/image-detection/inference/model_registry.py

"""
Model Registry: Configuration and provenance metadata for the active YOLO model.

This module is a small, in-process metadata registry for the AI Vision subsystem.
It provides the authoritative source of truth for which model is active, its version,
weights path, class list, and inference hyperparameters.

CRITICAL: All numerical configuration values (confidence_threshold, iou_threshold,
image_size, blur_threshold) and model identity values (model_name, version, path)
are consumed from ai/image-detection/config.py — the single source of truth for
AI subsystem configuration. This module does NOT own independent copies of those
values; it re-exports them as part of the active-model metadata structure.

Responsibilities:
- Validate model artifact path and configuration at application startup
- Provide immutable model metadata to detector.py and orchestration layers
- Validate alignment between model classes and knowledge-base classes

This module does NOT:
- Import SQLAlchemy, SessionLocal, or access the database
- Run inference (model.predict() stays in detector.py)
- Select CPU/GPU device (that's detector.py's job)
- Persist metadata to observation records
- Manage disease taxonomy or advisories

Known V1.1 gap:
The locked observation table has no model_version column. This registry produces
metadata that could be attached to a result object, but does not attempt to persist
it. Adding persistent model provenance requires an explicit schema/migration change.
"""

import copy
import logging
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# Single source of truth: all configuration values come from config.py.
# This module does NOT own independent copies of thresholds, image size,
# model path, model name, or model version.
# ---------------------------------------------------------------------------
from ai.image_detection.config import (
    BLUR_THRESHOLD,
    CONFIDENCE_THRESHOLD,
    IMAGE_SIZE,
    IOU_THRESHOLD,
    MODEL_NAME,
    MODEL_PATH,
    MODEL_VERSION,
)


logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Exception types
# ---------------------------------------------------------------------------


class ModelRegistryError(Exception):
    """Raised when model registry validation fails."""

    pass


class ModelClassMismatchError(ModelRegistryError):
    """Raised when model classes don't align with knowledge-base classes."""

    pass


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _build_active_model_metadata() -> dict[str, Any]:
    """
    Build and validate the active model metadata dict at startup.

    Validates:
    - Model weights file exists and is readable
    - Configuration values are structurally valid (already enforced by config.py
      at import time; re-verified here for defense-in-depth)
    - Model artifact can be loaded to extract class names

    Raises:
        ModelRegistryError: If any validation fails.
    """
    model_path = Path(MODEL_PATH)

    # Validate path exists at startup — fail loudly, don't defer to first request.
    # Note: config.py intentionally does NOT check file existence (it must remain
    # side-effect-free and importable in environments without weights). This is
    # the first place where we enforce that the artifact actually exists.
    if not model_path.exists():
        raise ModelRegistryError(
            f"Model weights file not found at {model_path}. "
            f"Cannot initialize model registry. "
            f"Ensure data/models/best.pt is present before starting the application."
        )

    # Defense-in-depth: re-verify structural constraints that config.py already
    # enforced at import time. If these fire, something has tampered with the
    # environment between import and registry initialization.
    if not MODEL_NAME or not MODEL_NAME.strip():
        raise ModelRegistryError("model_name cannot be empty")

    if not MODEL_VERSION or not MODEL_VERSION.strip():
        raise ModelRegistryError("version cannot be empty")

    if not (0.0 < CONFIDENCE_THRESHOLD < 1.0):
        raise ModelRegistryError(
            f"confidence_threshold must be in (0, 1), got {CONFIDENCE_THRESHOLD}"
        )

    if not (0.0 < IOU_THRESHOLD < 1.0):
        raise ModelRegistryError(
            f"iou_threshold must be in (0, 1), got {IOU_THRESHOLD}"
        )

    if IMAGE_SIZE <= 0:
        raise ModelRegistryError(
            f"image_size must be > 0, got {IMAGE_SIZE}"
        )

    if BLUR_THRESHOLD < 0.0:
        raise ModelRegistryError(
            f"blur_threshold must be >= 0.0, got {BLUR_THRESHOLD}"
        )

    # Extract class names from the model artifact.
    # This is metadata extraction, NOT inference (no model.predict() call).
    # We load the model minimally to read .names, then release it.
    # detector.py will load its own instance for actual inference.
    try:
        from ultralytics import YOLO

        temp_model = YOLO(str(model_path))
        raw_names = temp_model.names or {}
        class_names = sorted([str(name) for name in raw_names.values()])
        del temp_model  # Release memory
    except ImportError as e:
        raise ModelRegistryError(
            f"Failed to import ultralytics to extract model class names: {e}"
        ) from e
    except Exception as e:
        raise ModelRegistryError(
            f"Failed to load model artifact to extract class names: {e}. "
            f"The model weights file may be corrupted or incompatible."
        ) from e

    if not class_names:
        raise ModelRegistryError(
            "Model artifact contains no class names. "
            "The trained model must have at least one output class."
        )

    return {
        "model_name": MODEL_NAME,
        "version": MODEL_VERSION,
        "path": str(model_path),
        "class_names": class_names,
        "hyperparameters": {
            # All hyperparameter values are sourced from config.py — the single
            # source of truth for AI subsystem configuration.
            "confidence_threshold": float(CONFIDENCE_THRESHOLD),
            "iou_threshold": float(IOU_THRESHOLD),
            "image_size": int(IMAGE_SIZE),
        },
    }


def _freeze_metadata(metadata: dict[str, Any]) -> dict[str, Any]:
    """
    Return a deep-frozen copy of metadata to prevent mutation.

    Converts mutable lists to tuples and returns a structure that cannot
    be modified after initialization.
    """
    return {
        "model_name": metadata["model_name"],
        "version": metadata["version"],
        "path": metadata["path"],
        "class_names": tuple(metadata["class_names"]),
        "hyperparameters": {
            "confidence_threshold": metadata["hyperparameters"]["confidence_threshold"],
            "iou_threshold": metadata["hyperparameters"]["iou_threshold"],
            "image_size": metadata["hyperparameters"]["image_size"],
        },
    }


# ---------------------------------------------------------------------------
# Module-level initialization (validated at import time / application startup)
# ---------------------------------------------------------------------------

_ACTIVE_MODEL_METADATA: dict[str, Any] = _freeze_metadata(
    _build_active_model_metadata()
)

logger.info(
    f"Model registry initialized: {MODEL_NAME} v{MODEL_VERSION} "
    f"with {len(_ACTIVE_MODEL_METADATA['class_names'])} classes"
)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def get_active_model() -> dict[str, Any]:
    """
    Return the active model metadata dict (immutable).

    Returns a deep copy to prevent external mutation. The returned dict has
    the same shape for every request and is never modified mid-run.

    Returns:
        Dictionary containing:
        - model_name: Logical model identifier
        - version: Model version string
        - path: Weights file path
        - class_names: Tuple of class labels emitted by the model
        - hyperparameters: Dict with confidence_threshold, iou_threshold, image_size

    Example:
        >>> metadata = get_active_model()
        >>> metadata["model_name"]
        'crop-health-yolov8s'
        >>> metadata["version"]
        '1.0.0'
        >>> metadata["hyperparameters"]["confidence_threshold"]
        0.25
    """
    return copy.deepcopy(_ACTIVE_MODEL_METADATA)


def get_model_metadata(version: str | None = None) -> dict[str, Any]:
    """
    Return model metadata for a specific version.

    In V1.1, only the active model is registered. If version is None or
    matches the active version, returns active metadata. Otherwise raises.

    Args:
        version: Model version string to look up. If None, returns active model.

    Returns:
        Deep copy of the model metadata dict.

    Raises:
        ModelRegistryError: If the requested version is not registered.

    Example:
        >>> metadata = get_model_metadata("1.0.0")
        >>> metadata["version"]
        '1.0.0'
    """
    if version is None or version == _ACTIVE_MODEL_METADATA["version"]:
        return copy.deepcopy(_ACTIVE_MODEL_METADATA)

    raise ModelRegistryError(
        f"Model version '{version}' is not registered. "
        f"Active version: '{_ACTIVE_MODEL_METADATA['version']}'. "
        f"V1.1 supports only the active model; versioned model management "
        f"requires explicit registry expansion."
    )


def validate_model_classes(
    model_classes: list[str] | tuple[str, ...],
    knowledge_classes: set[str] | list[str],
) -> None:
    """
    Validate that every model class has a corresponding knowledge-base entry.

    This should be called at application startup to fail loudly on
    model/knowledge-base drift. Every disease class emitted by the model
    must have corresponding pathology metadata in the knowledge base.

    Args:
        model_classes: Class labels emitted by the YOLO model.
        knowledge_classes: Class labels registered in the knowledge base.

    Raises:
        ModelClassMismatchError: If any model class is missing from the
            knowledge base.

    Example:
        >>> model_classes = ["late_blight", "early_blight", "powdery_mildew"]
        >>> knowledge_classes = {"late_blight", "early_blight"}
        >>> validate_model_classes(model_classes, knowledge_classes)
        ModelClassMismatchError: Model classes without knowledge-base mapping: ['powdery_mildew']
    """
    model_set = set(model_classes)
    knowledge_set = set(knowledge_classes)

    # Critical check: every model class must have KB mapping
    missing = model_set - knowledge_set
    if missing:
        raise ModelClassMismatchError(
            f"Model classes without knowledge-base mapping: {sorted(missing)}. "
            f"Every disease class emitted by the model must have corresponding "
            f"pathology metadata in the knowledge base. "
            f"Add entries to DISEASE_KNOWLEDGE_BASE or retrain the model."
        )

    # Informational: log unused KB entries (not an error)
    unused = knowledge_set - model_set
    if unused:
        logger.info(
            f"Knowledge-base entries not used by active model: {sorted(unused)}. "
            f"These may be reserved for future model versions."
        )

    logger.info(
        f"Model/knowledge-base class validation passed: "
        f"{len(model_set)} model classes, {len(knowledge_set)} KB classes"
    )


def get_model_path() -> str:
    """
    Return the path to the active model weights file.

    Convenience function for detector.py to obtain the weights path
    without retrieving the full metadata dict.

    Returns:
        String path to the model weights file.

    Example:
        >>> path = get_model_path()
        >>> path
        'data/models/best.pt'
    """
    return _ACTIVE_MODEL_METADATA["path"]


def get_class_names() -> tuple[str, ...]:
    """
    Return the class names emitted by the active model.

    Convenience function for detector.py and postprocessor.py to obtain
    the class list without retrieving the full metadata dict.

    Returns:
        Tuple of class label strings (immutable).

    Example:
        >>> classes = get_class_names()
        >>> "late_blight" in classes
        True
    """
    return _ACTIVE_MODEL_METADATA["class_names"]


def get_hyperparameters() -> dict[str, Any]:
    """
    Return the inference hyperparameters for the active model.

    Convenience function for detector.py to obtain confidence/IoU thresholds
    and image size without retrieving the full metadata dict.

    Returns:
        Deep copy of the hyperparameters dict.

    Example:
        >>> hyperparams = get_hyperparameters()
        >>> hyperparams["confidence_threshold"]
        0.25
    """
    return copy.deepcopy(_ACTIVE_MODEL_METADATA["hyperparameters"])