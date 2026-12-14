# advisory/bio_fungicide_guidance.py (RETROFITTED)

"""
Static biological/organic-control advisory map for the Crop Health Surveillance Platform.

This module provides verified biological/IPM control guidance keyed by canonical
disease class and crop. It is a pure domain-knowledge module with no database,
PostGIS, FastAPI, HTTP, or external service dependencies.

It is the structural sibling of advisory/disease_advisory_map.py (chemical control)
but NEVER imports it, and is NEVER imported by it. advisory_builder.py is the only
module that combines both sources of guidance.

The canonical disease taxonomy is sourced from:
    ai/image-detection/postprocessing/knowledge_base.py

Current evidence state (V1.1):
    All seven disease entries currently have biological_control_status = "not_verified"
    with empty biological_options lists. The knowledge_base.py contains baseline IPM
    principles (e.g., resistant varieties, sanitation, tool disinfection for mosaic_virus)
    but those facts are explicitly marked TODO for authoritative verification. Once
    authoritative Kerala/Indian/pathology sources verify specific biological agents,
    doses, and application methods, entries can be upgraded to "verified" and populated
    with structured options.
"""

from typing import Any

# RETROFIT: Import canonical exception and metadata function from knowledge_base.
# UnknownDiseaseClassError is NOT redefined here — it's imported from the source of truth.
from ai.image_detection.postprocessing.knowledge_base import (
    get_disease_metadata,
    UnknownDiseaseClassError,
)


# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------

# UnknownDiseaseClassError is imported from knowledge_base.py — NOT redefined here.

class BiologicalGuidanceNotFoundError(LookupError):
    """Raised when a known disease class is missing from BIOLOGICAL_ADVISORY_MAP."""
    pass


class UnsupportedCropError(ValueError):
    """Raised when the requested crop is not a recognized host for the disease."""
    pass


class AdvisoryMapConfigurationError(RuntimeError):
    """Raised by validate_advisory_map() when structural invariants are violated."""
    pass


# ---------------------------------------------------------------------------
# Canonical class set (must exactly match knowledge_base.py keys)
# ---------------------------------------------------------------------------

_CANONICAL_CLASSES: frozenset[str] = frozenset({
    "late_blight",
    "early_blight",
    "bacterial_spot",
    "leaf_mold",
    "septoria_leaf_spot",
    "target_spot",
    "mosaic_virus",
})

_VALID_STATUSES: frozenset[str] = frozenset({
    "verified",
    "not_verified",
    "not_applicable",
})

_VALID_SEVERITIES: frozenset[str] = frozenset({
    "Low",
    "Moderate",
    "High",
    "Severe",
})

_VALID_ROLES: frozenset[str] = frozenset({
    "primary",
    "supplementary",
})


# ---------------------------------------------------------------------------
# Static Advisory Data
# ---------------------------------------------------------------------------

BIOLOGICAL_ADVISORY_MAP: dict[str, dict[str, Any]] = {
    "late_blight": {
        "biological_control_status": "not_verified",
        "crop_constraints": ["potato", "tomato"],
        "biological_options": [],
    },
    "early_blight": {
        "biological_control_status": "not_verified",
        "crop_constraints": ["tomato", "potato"],
        "biological_options": [],
    },
    "bacterial_spot": {
        "biological_control_status": "not_verified",
        "crop_constraints": ["tomato", "pepper"],
        "biological_options": [],
    },
    "leaf_mold": {
        "biological_control_status": "not_verified",
        "crop_constraints": ["tomato"],
        "biological_options": [],
    },
    "septoria_leaf_spot": {
        "biological_control_status": "not_verified",
        "crop_constraints": ["tomato"],
        "biological_options": [],
    },
    "target_spot": {
        "biological_control_status": "not_verified",
        "crop_constraints": ["tomato", "cucumber", "papaya"],
        "biological_options": [],
    },
    "mosaic_virus": {
        "biological_control_status": "not_verified",
        "crop_constraints": ["tomato", "pepper", "tobacco"],
        "biological_options": [],
    },
}


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def get_biological_guidance(
    class_label: str,
    crop: str,
    severity: str | None = None,
) -> dict:
    """
    Retrieve verified biological/IPM control guidance for a disease/crop combination.

    Args:
        class_label: Canonical disease class from the AI model
            (e.g., "late_blight"). Must match knowledge_base.py.
        crop: The crop on which the disease was detected
            (e.g., "tomato"). Must be in the disease's crop_constraints.
        severity: Optional severity tier ("Low", "Moderate", "High", "Severe").
            Accepted for API completeness but does NOT affect dose, agent,
            or option filtering.

    Returns:
        Dict with keys:
            - disease_class: str
            - crop: str
            - biological_control_status: "verified" | "not_verified" | "not_applicable"
            - biological_options: list[dict] (filtered to applicable_crops containing crop)

    Raises:
        UnknownDiseaseClassError: If class_label is not recognized by the canonical
            knowledge base (imported from knowledge_base.py, not redefined here).
        BiologicalGuidanceNotFoundError: If class_label is known but missing from the map.
        UnsupportedCropError: If crop is not in the disease's crop_constraints.
        ValueError: If severity is provided but not a valid tier.
    """
    # Step 1: Validate class_label against canonical knowledge base
    # UnknownDiseaseClassError propagates from knowledge_base — do not catch it here.
    get_disease_metadata(class_label)

    # Normalize crop name to lowercase for stable lookup against internal constraints
    if isinstance(crop, str):
        crop = crop.lower()

    # Step 2: Verify class_label exists in the biological advisory map
    if class_label not in BIOLOGICAL_ADVISORY_MAP:
        raise BiologicalGuidanceNotFoundError(
            f"Disease class {class_label!r} exists in the knowledge base "
            f"but has no entry in BIOLOGICAL_ADVISORY_MAP. "
            f"This is a configuration/data-integrity error."
        )

    entry = BIOLOGICAL_ADVISORY_MAP[class_label]

    # Step 3: Verify crop is in the disease's crop_constraints
    crop_constraints = entry["crop_constraints"]
    if crop not in crop_constraints:
        raise UnsupportedCropError(
            f"Crop {crop!r} is not a recognized host for {class_label!r}. "
            f"Supported crops: {sorted(crop_constraints)}"
        )

    # Step 4: Validate severity if provided (does NOT affect dose or filtering)
    if severity is not None:
        if severity not in _VALID_SEVERITIES:
            raise ValueError(
                f"Invalid severity: {severity!r}. "
                f"Must be one of {sorted(_VALID_SEVERITIES)}"
            )

    # Step 5: Filter biological_options to those applicable to the requested crop
    filtered_options = [
        option for option in entry["biological_options"]
        if crop in option["applicable_crops"]
    ]

    # Step 6: Return structured result (crop_constraints is internal — not returned)
    return {
        "disease_class": class_label,
        "crop": crop,
        "biological_control_status": entry["biological_control_status"],
        "biological_options": filtered_options,
    }


def validate_advisory_map() -> None:
    """
    Validate the structural integrity of BIOLOGICAL_ADVISORY_MAP.

    Checks:
        1. Map keys exactly equal the seven canonical disease classes.
        2. Every entry has required fields with correct types.
        3. Every biological_control_status is a valid value.
        4. Every biological option has all required fields.
        5. Every option's applicable_crops is a subset of crop_constraints.
        6. Every option's role is "primary" or "supplementary".

    Raises:
        AdvisoryMapConfigurationError: On any structural invariant violation.

    This function checks structure only — it does NOT validate agronomic
    correctness of agents, doses, or application methods.
    """
    # Check 1: Exact class-set equality
    map_keys = set(BIOLOGICAL_ADVISORY_MAP.keys())
    if map_keys != _CANONICAL_CLASSES:
        missing = _CANONICAL_CLASSES - map_keys
        extra = map_keys - _CANONICAL_CLASSES
        parts = []
        if missing:
            parts.append(f"missing classes: {sorted(missing)}")
        if extra:
            parts.append(f"extra classes: {sorted(extra)}")
        raise AdvisoryMapConfigurationError(
            f"BIOLOGICAL_ADVISORY_MAP key mismatch. {'; '.join(parts)}. "
            f"Expected exactly: {sorted(_CANONICAL_CLASSES)}"
        )

    # Required option keys
    required_option_keys = {
        "applicable_crops",
        "agent",
        "agent_type",
        "role",
        "formulation",
        "application_method",
        "dose",
        "dose_unit",
        "frequency",
        "phi_days",
        "notes",
    }

    # Check 2–6: Per-entry structural validation
    for class_label, entry in BIOLOGICAL_ADVISORY_MAP.items():
        # Check 2: Required top-level fields
        for field in ("biological_control_status", "crop_constraints", "biological_options"):
            if field not in entry:
                raise AdvisoryMapConfigurationError(
                    f"Entry {class_label!r} is missing required field {field!r}."
                )

        # Check 2b: crop_constraints type
        cc = entry["crop_constraints"]
        if not isinstance(cc, list) or len(cc) == 0:
            raise AdvisoryMapConfigurationError(
                f"Entry {class_label!r}: crop_constraints must be a non-empty list[str], "
                f"got {type(cc).__name__}."
            )
        if not all(isinstance(c, str) for c in cc):
            raise AdvisoryMapConfigurationError(
                f"Entry {class_label!r}: all crop_constraints must be strings."
            )

        # Check 2c: biological_options type
        bo = entry["biological_options"]
        if not isinstance(bo, list):
            raise AdvisoryMapConfigurationError(
                f"Entry {class_label!r}: biological_options must be a list[dict], "
                f"got {type(bo).__name__}."
            )

        # Check 3: Valid status
        status = entry["biological_control_status"]
        if status not in _VALID_STATUSES:
            raise AdvisoryMapConfigurationError(
                f"Entry {class_label!r}: invalid biological_control_status {status!r}. "
                f"Must be one of {sorted(_VALID_STATUSES)}."
            )

        # Check 4–6: Per-option structure and invariants
        cc_set = set(cc)
        for i, option in enumerate(bo):
            if not isinstance(option, dict):
                raise AdvisoryMapConfigurationError(
                    f"Entry {class_label!r}, option {i}: must be a dict."
                )

            # Check 4: Required option keys
            missing_keys = required_option_keys - set(option.keys())
            if missing_keys:
                raise AdvisoryMapConfigurationError(
                    f"Entry {class_label!r}, option {i}: missing keys {sorted(missing_keys)}."
                )

            # Check 5: applicable_crops type and subset invariant
            ac = option["applicable_crops"]
            if not isinstance(ac, list) or not all(isinstance(c, str) for c in ac):
                raise AdvisoryMapConfigurationError(
                    f"Entry {class_label!r}, option {i}: applicable_crops must be list[str]."
                )

            if not set(ac).issubset(cc_set):
                invalid = set(ac) - cc_set
                raise AdvisoryMapConfigurationError(
                    f"Entry {class_label!r}, option {i}: applicable_crops {sorted(invalid)} "
                    f"are not a subset of crop_constraints {sorted(cc)}."
                )

            # Check 6: Valid role
            role = option["role"]
            if role not in _VALID_ROLES:
                raise AdvisoryMapConfigurationError(
                    f"Entry {class_label!r}, option {i}: invalid role {role!r}. "
                    f"Must be one of {sorted(_VALID_ROLES)}."
                )