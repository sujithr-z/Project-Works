# advisory/advisory_builder.py

"""
Advisory composition layer for the Crop Health Surveillance Platform.

This module assembles complete farmer-facing advisories from validated observations
and expert validation records. It does NOT:
- Calculate risk, confidence, or severity
- Write to expert_validation or any database
- Call SMS/TTS/push/communication code
- Access PostgreSQL/PostGIS/SQLAlchemy directly
- Branch on disease_class or disease name

The builder composes facts from chemical and biological guidance modules,
resolves confidence (expert override vs AI confidence), and calls the localizer
to produce multilingual messages.
"""

from typing import Any

# Import exceptions from their canonical sources
from ai.image_detection.postprocessing.knowledge_base import UnknownDiseaseClassError
from advisory.disease_advisory_map import (
    get_chemical_guidance,
    ChemicalGuidanceNotFoundError,
    UnsupportedCropError,
)
from advisory.bio_fungicide_guidance import (
    get_biological_guidance,
    BiologicalGuidanceNotFoundError,
)
from advisory.advisory_localizer import localize_advisory, UnsupportedLocaleError


# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------

class AdvisoryNotEligibleError(ValueError):
    """Raised when an observation is not eligible for advisory generation."""
    pass


class InvalidObservationDataError(ValueError):
    """Raised when required observation/validation data is missing or invalid."""
    pass


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def build_advisory(observation: dict, validation: dict) -> dict:
    """
    Build a complete farmer-facing advisory from a validated observation.

    Args:
        observation: Observation dict with keys:
            - observation_id: str
            - crop_type: str
            - diagnosis: str
            - confidence: float
            - severity: str
            (other fields may be present but are not required)
        validation: Validation dict with keys:
            - status: str (must be "validated")
            - confidence_override: float | None
            (other fields may be present)

    Returns:
        Complete advisory dict with keys:
            - observation_id: str
            - disease_class: str
            - crop: str
            - severity: str
            - confidence: float (resolved from validation override or observation)
            - validation_status: "validated"
            - chemical: {"control_status": str, "options": list[dict]}
            - biological: {"control_status": str, "options": list[dict]}
            - messages: {"en": str, "hi": str, "mr": str}

    Raises:
        InvalidObservationDataError: If observation is missing required fields
        AdvisoryNotEligibleError: If validation status is not "validated"
        UnknownDiseaseClassError: If diagnosis is not recognized (propagated)
        UnsupportedCropError: If crop is not supported for the disease (propagated)
        ChemicalGuidanceNotFoundError: If chemical map entry is missing (propagated)
        BiologicalGuidanceNotFoundError: If biological map entry is missing (propagated)
    """
    # Step 1: Validate observation has required fields
    required_obs_keys = {"observation_id", "crop_type", "diagnosis", "confidence", "severity"}
    missing_obs_keys = required_obs_keys - set(observation.keys())
    if missing_obs_keys:
        raise InvalidObservationDataError(
            f"observation missing required keys: {sorted(missing_obs_keys)}"
        )

    # Step 2: Validate validation status
    if validation.get("status") != "validated":
        raise AdvisoryNotEligibleError(
            f"Observation is not eligible for advisory generation. "
            f"Validation status must be 'validated', got {validation.get('status')!r}"
        )

    # Step 3: Extract key fields
    class_label = observation["diagnosis"]
    crop = observation["crop_type"]
    severity = observation["severity"]

    # Validate severity
    valid_severities = {"Low", "Moderate", "High", "Severe"}
    if severity not in valid_severities:
        raise InvalidObservationDataError(
            f"Invalid severity: {severity!r}. Must be one of {sorted(valid_severities)}"
        )

    # Step 4: Call guidance modules
    # Let exceptions propagate — do not catch and convert
    chemical = get_chemical_guidance(class_label, crop, severity)
    biological = get_biological_guidance(class_label, crop, severity)

    # Step 5: Resolve confidence
    confidence_override = validation.get("confidence_override")
    if confidence_override is not None:
        confidence = float(confidence_override)
    else:
        confidence = float(observation["confidence"])

    # Step 6: Assemble advisory_data
    advisory_data = {
        "observation_id": str(observation["observation_id"]),
        "disease_class": class_label,
        "crop": crop,
        "severity": severity,
        "confidence": confidence,
        "validation_status": "validated",
        "chemical": {
            "control_status": chemical["chemical_control_status"],
            "options": chemical["chemical_options"],
        },
        "biological": {
            "control_status": biological["biological_control_status"],
            "options": biological["biological_options"],
        },
    }

    # Step 7: Localize for all three supported locales
    messages = {}
    for locale in ("en", "hi", "mr"):
        try:
            messages[locale] = localize_advisory(advisory_data, locale)
        except UnsupportedLocaleError:
            # This should never happen since we only use supported locales
            raise
        except Exception as e:
            # Localization failure for one locale should not block others
            # Log and continue with error message for that locale
            messages[locale] = f"[Localization error for {locale}: {e}]"

    # Step 8: Return complete advisory
    return {
        **advisory_data,
        "messages": messages,
    }