# advisory/disease_advisory_map.py (RETROFITTED)

"""
Static chemical-control advisory map for the Crop Health Surveillance Platform.

This module provides verified chemical-treatment guidance keyed by canonical
disease class and crop. It is a pure domain-knowledge module with no database,
PostGIS, FastAPI, HTTP, or external service dependencies.

The canonical disease taxonomy is sourced from:
    ai/image-detection/postprocessing/knowledge_base.py

Chemical data is grounded in current registered product labels (e.g., PPQS/CIBRC).
Dosage, PHI, and formulation values are label-derived knowledge — NOT algorithmic
outputs of the AI risk model. Severity does not alter dose.

Architecture:
    knowledge_base.py  →  disease_advisory_map.py  →  advisory_builder.py
    (taxonomy)              (chemical facts)            (farmer-facing advisory)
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

class ChemicalGuidanceNotFoundError(LookupError):
    """Raised when a known disease class is missing from CHEMICAL_ADVISORY_MAP."""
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


# ---------------------------------------------------------------------------
# Static Advisory Data
# ---------------------------------------------------------------------------

CHEMICAL_ADVISORY_MAP: dict[str, dict[str, Any]] = {
    "late_blight": {
        "chemical_control_status": "verified",
        "crop_constraints": ["potato", "tomato"],
        "chemical_options": [
            {
                "applicable_crops": ["tomato"],
                "active_ingredient": "Azoxystrobin 18.2% w/w + Difenoconazole 11.4% w/w",
                "formulation": "SC",
                "dose": "0.03% a.i.; 0.1% formulation",
                "dose_unit": "percent concentration",
                "application_method": "foliar_spray",
                "frequency": (
                    "preventive or at disease initiation; "
                    "repeat once after 10–15 days; "
                    "maximum two applications per season"
                ),
                "phi_days": 5,
                "notes": "Follow the current registered product label.",
            },
            {
                "applicable_crops": ["potato"],
                "active_ingredient": "Metalaxyl-M 4% + Mancozeb 64%",
                "formulation": "WP",
                "dose": "0.17–0.25%",
                "dose_unit": "formulation concentration",
                "application_method": "foliar_spray",
                "frequency": (
                    "preventive or at initial appearance; "
                    "repeat per disease pressure; "
                    "500–1000 L water/ha"
                ),
                "phi_days": 24,
                "notes": "Use only for the crop/disease combination covered by the registered label.",
            },
        ],
    },
    "early_blight": {
        "chemical_control_status": "verified",
        "crop_constraints": ["tomato", "potato"],
        "chemical_options": [
            {
                "applicable_crops": ["tomato"],
                "active_ingredient": "Azoxystrobin 18.2% w/w + Difenoconazole 11.4% w/w",
                "formulation": "SC",
                "dose": "0.03% a.i.; 0.1% formulation",
                "dose_unit": "percent concentration",
                "application_method": "foliar_spray",
                "frequency": (
                    "preventive or at disease initiation; "
                    "repeat once after 10–15 days; "
                    "maximum two applications per season"
                ),
                "phi_days": 5,
                "notes": "Labeled for tomato early and late blight. Follow the current registered product label.",
            },
        ],
    },
    "bacterial_spot": {
        "chemical_control_status": "not_verified",
        "crop_constraints": ["tomato", "pepper"],
        "chemical_options": [],
    },
    "leaf_mold": {
        "chemical_control_status": "not_verified",
        "crop_constraints": ["tomato"],
        "chemical_options": [],
    },
    "septoria_leaf_spot": {
        "chemical_control_status": "not_verified",
        "crop_constraints": ["tomato"],
        "chemical_options": [],
    },
    "target_spot": {
        "chemical_control_status": "not_verified",
        "crop_constraints": ["tomato", "cucumber", "papaya"],
        "chemical_options": [],
    },
    "mosaic_virus": {
        "chemical_control_status": "not_applicable",
        "crop_constraints": ["tomato", "pepper", "tobacco"],
        "chemical_options": [],
    },
}


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def get_chemical_guidance(
    class_label: str,
    crop: str,
    severity: str | None = None,
) -> dict:
    """
    Retrieve verified chemical-control guidance for a disease/crop combination.

    Args:
        class_label: Canonical disease class from the AI model
            (e.g., "late_blight"). Must match knowledge_base.py.
        crop: The crop on which the disease was detected
            (e.g., "tomato"). Must be in the disease's crop_constraints.
        severity: Optional severity tier ("Low", "Moderate", "High", "Severe").
            Accepted for API completeness but does NOT alter dose, active
            ingredient, or option filtering.

    Returns:
        Dict with keys:
            - disease_class: str
            - crop: str
            - chemical_control_status: "verified" | "not_verified" | "not_applicable"
            - chemical_options: list[dict] (filtered to applicable_crops containing crop)

    Raises:
        UnknownDiseaseClassError: If class_label is not recognized by the canonical
            knowledge base (imported from knowledge_base.py, not redefined here).
        ChemicalGuidanceNotFoundError: If class_label is known but missing from the map.
        UnsupportedCropError: If crop is not in the disease's crop_constraints.
        ValueError: If severity is provided but not a valid tier.
    """
    # Step 1: Validate class_label against canonical knowledge base
    # UnknownDiseaseClassError propagates from knowledge_base — do not catch it here.
    get_disease_metadata(class_label)

    # Normalize crop name to lowercase for stable lookup against internal constraints
    if isinstance(crop, str):
        crop = crop.lower()

    # Step 2: Verify class_label exists in the advisory map
    if class_label not in CHEMICAL_ADVISORY_MAP:
        raise ChemicalGuidanceNotFoundError(
            f"Disease class {class_label!r} exists in the knowledge base "
            f"but has no entry in CHEMICAL_ADVISORY_MAP. "
            f"This is a configuration/data-integrity error."
        )

    entry = CHEMICAL_ADVISORY_MAP[class_label]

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

    # Step 5: Filter chemical_options to those applicable to the requested crop
    filtered_options = [
        option for option in entry["chemical_options"]
        if crop in option["applicable_crops"]
    ]

    # Step 6: Return structured result (crop_constraints is internal — not returned)
    return {
        "disease_class": class_label,
        "crop": crop,
        "chemical_control_status": entry["chemical_control_status"],
        "chemical_options": filtered_options,
    }


def validate_advisory_map() -> None:
    """
    Validate the structural integrity of CHEMICAL_ADVISORY_MAP.

    Checks:
        1. Map keys exactly equal the seven canonical disease classes.
        2. Every entry has required fields with correct types.
        3. Every chemical_control_status is a valid value.
        4. Every chemical option's applicable_crops is a subset of crop_constraints.

    Raises:
        AdvisoryMapConfigurationError: On any structural invariant violation.

    This function checks structure only — it does NOT validate agronomic
    correctness of doses, PHIs, or product registrations.
    """
    # Check 1: Exact class-set equality
    map_keys = set(CHEMICAL_ADVISORY_MAP.keys())
    if map_keys != _CANONICAL_CLASSES:
        missing = _CANONICAL_CLASSES - map_keys
        extra = map_keys - _CANONICAL_CLASSES
        parts = []
        if missing:
            parts.append(f"missing classes: {sorted(missing)}")
        if extra:
            parts.append(f"extra classes: {sorted(extra)}")
        raise AdvisoryMapConfigurationError(
            f"CHEMICAL_ADVISORY_MAP key mismatch. {'; '.join(parts)}. "
            f"Expected exactly: {sorted(_CANONICAL_CLASSES)}"
        )

    # Check 2–4: Per-entry structural validation
    required_option_keys = {
        "applicable_crops",
        "active_ingredient",
        "formulation",
        "dose",
        "dose_unit",
        "application_method",
        "frequency",
        "phi_days",
        "notes",
    }

    for class_label, entry in CHEMICAL_ADVISORY_MAP.items():
        # Check 2: Required top-level fields
        for field in ("chemical_control_status", "crop_constraints", "chemical_options"):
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

        # Check 2c: chemical_options type
        co = entry["chemical_options"]
        if not isinstance(co, list):
            raise AdvisoryMapConfigurationError(
                f"Entry {class_label!r}: chemical_options must be a list[dict], "
                f"got {type(co).__name__}."
            )

        # Check 3: Valid status
        status = entry["chemical_control_status"]
        if status not in _VALID_STATUSES:
            raise AdvisoryMapConfigurationError(
                f"Entry {class_label!r}: invalid chemical_control_status {status!r}. "
                f"Must be one of {sorted(_VALID_STATUSES)}."
            )

        # Check 4: Per-option structure and subset invariant
        cc_set = set(cc)
        for i, option in enumerate(co):
            if not isinstance(option, dict):
                raise AdvisoryMapConfigurationError(
                    f"Entry {class_label!r}, option {i}: must be a dict."
                )

            missing_keys = required_option_keys - set(option.keys())
            if missing_keys:
                raise AdvisoryMapConfigurationError(
                    f"Entry {class_label!r}, option {i}: missing keys {sorted(missing_keys)}."
                )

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