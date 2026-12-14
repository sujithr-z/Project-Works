# advisory/advisory_localizer.py

"""
Static template/localization module for farmer-facing advisory messages.

This module transforms structured advisory data into human-readable text
in supported locales (English, Hindi, Marathi). It does NOT:
- Calculate severity, risk, or confidence
- Branch on disease_class or disease name
- Alter treatment doses based on severity
- Access databases, HTTP, or external services
- Call chemical/biological guidance functions (it receives already-assembled data)

The module uses a status matrix keyed by (chemical.control_status, biological.control_status)
to select appropriate introductory templates, then appends rendered treatment options
when available.
"""

from typing import Any


# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------

class UnsupportedLocaleError(ValueError):
    """Raised when the requested advisory locale is not supported."""
    pass


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_SUPPORTED_LOCALES: frozenset[str] = frozenset({"en", "hi", "mr"})

# Status templates keyed by (chemical_status, biological_status)
# Currently English only — HI/MR text to be added before production deployment
STATUS_TEMPLATES: dict[tuple[str, str], dict[str, str]] = {
    ("verified", "verified"): {
        "en": "Chemical and biological/IPM control guidance are available for this diagnosis. Follow the recommended options below. The urgency of action is {urgency}.",
        "hi": "",  # TODO: Add Hindi translation
        "mr": "",  # TODO: Add Marathi translation
    },
    ("verified", "not_verified"): {
        "en": "Verified chemical control guidance is available for this diagnosis. No verified biological/IPM guidance is currently available. Follow the recommended chemical options and consult an agricultural expert regarding biological/IPM alternatives. The urgency of action is {urgency}.",
        "hi": "",  # TODO: Add Hindi translation
        "mr": "",  # TODO: Add Marathi translation
    },
    ("verified", "not_applicable"): {
        "en": "Verified chemical control guidance is available for this diagnosis. Biological control is not applicable for this condition. Follow the recommended chemical options. The urgency of action is {urgency}.",
        "hi": "",  # TODO: Add Hindi translation
        "mr": "",  # TODO: Add Marathi translation
    },
    ("not_verified", "verified"): {
        "en": "No verified chemical control guidance is currently available for this diagnosis. Verified biological/IPM guidance is available. Follow the recommended biological/IPM options and consult an agricultural expert before applying chemical treatment. The urgency of action is {urgency}.",
        "hi": "",  # TODO: Add Hindi translation
        "mr": "",  # TODO: Add Marathi translation
    },
    ("not_verified", "not_verified"): {
        "en": "No verified chemical or biological/IPM treatment guidance is currently available for this diagnosis. Please consult an agricultural expert before applying any treatment. The urgency of action is {urgency}.",
        "hi": "",  # TODO: Add Hindi translation
        "mr": "",  # TODO: Add Marathi translation
    },
    ("not_verified", "not_applicable"): {
        "en": "No verified chemical control guidance is currently available for this diagnosis, and biological control is not applicable. Please consult an agricultural expert before applying any treatment. The urgency of action is {urgency}.",
        "hi": "",  # TODO: Add Hindi translation
        "mr": "",  # TODO: Add Marathi translation
    },
    ("not_applicable", "verified"): {
        "en": "Chemical control is not applicable for this diagnosis. Verified biological/IPM guidance is available. Follow the recommended biological/IPM options. The urgency of action is {urgency}.",
        "hi": "",  # TODO: Add Hindi translation
        "mr": "",  # TODO: Add Marathi translation
    },
    ("not_applicable", "not_verified"): {
        "en": "Chemical control is not applicable for this diagnosis. No verified biological/IPM treatment guidance is currently available. Please consult an agricultural expert before applying any treatment. The urgency of action is {urgency}.",
        "hi": "",  # TODO: Add Hindi translation
        "mr": "",  # TODO: Add Marathi translation
    },
    ("not_applicable", "not_applicable"): {
        "en": "Neither chemical nor biological/IPM control is applicable for this diagnosis. Please consult an agricultural expert for appropriate management guidance. The urgency of action is {urgency}.",
        "hi": "",  # TODO: Add Hindi translation
        "mr": "",  # TODO: Add Marathi translation
    },
}

# Urgency phrases keyed by severity
URGENCY: dict[str, dict[str, str]] = {
    "Low": {
        "en": "routine monitoring is sufficient",
        "hi": "",  # TODO: Add Hindi translation
        "mr": "",  # TODO: Add Marathi translation
    },
    "Moderate": {
        "en": "timely action is recommended",
        "hi": "",  # TODO: Add Hindi translation
        "mr": "",  # TODO: Add Marathi translation
    },
    "High": {
        "en": "prompt action is recommended",
        "hi": "",  # TODO: Add Hindi translation
        "mr": "",  # TODO: Add Marathi translation
    },
    "Severe": {
        "en": "prompt expert intervention is recommended",
        "hi": "",  # TODO: Add Hindi translation
        "mr": "",  # TODO: Add Marathi translation
    },
}

# Disease display names (internal snake_case → human-readable)
DISEASE_DISPLAY_NAMES: dict[str, dict[str, str]] = {
    "late_blight": {"en": "Late blight", "hi": "", "mr": ""},
    "early_blight": {"en": "Early blight", "hi": "", "mr": ""},
    "bacterial_spot": {"en": "Bacterial spot", "hi": "", "mr": ""},
    "leaf_mold": {"en": "Leaf mold", "hi": "", "mr": ""},
    "septoria_leaf_spot": {"en": "Septoria leaf spot", "hi": "", "mr": ""},
    "target_spot": {"en": "Target spot", "hi": "", "mr": ""},
    "mosaic_virus": {"en": "Mosaic virus", "hi": "", "mr": ""},
}

# Crop display names
CROP_DISPLAY_NAMES: dict[str, dict[str, str]] = {
    "tomato": {"en": "tomato", "hi": "", "mr": ""},
    "potato": {"en": "potato", "hi": "", "mr": ""},
    "pepper": {"en": "pepper", "hi": "", "mr": ""},
    "cucumber": {"en": "cucumber", "hi": "", "mr": ""},
    "papaya": {"en": "papaya", "hi": "", "mr": ""},
    "tobacco": {"en": "tobacco", "hi": "", "mr": ""},
}


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def localize_advisory(advisory_data: dict, locale: str) -> str:
    """
    Transform structured advisory data into a human-readable localized message.

    Args:
        advisory_data: Pre-assembled advisory object with keys:
            - observation_id: str
            - disease_class: str
            - crop: str
            - severity: str
            - confidence: float
            - validation_status: str
            - chemical: {"control_status": str, "options": list[dict]}
            - biological: {"control_status": str, "options": list[dict]}
        locale: Target locale ("en", "hi", or "mr")

    Returns:
        Localized advisory message as a string.

    Raises:
        UnsupportedLocaleError: If locale is not in {"en", "hi", "mr"}
        ValueError: If advisory_data is malformed or missing required fields
    """
    # Validate locale
    if locale not in _SUPPORTED_LOCALES:
        raise UnsupportedLocaleError(
            f"Unsupported locale: {locale!r}. "
            f"Must be one of {sorted(_SUPPORTED_LOCALES)}"
        )

    # Validate advisory_data structure
    if not isinstance(advisory_data, dict):
        raise ValueError("advisory_data must be a dict")

    required_keys = {
        "disease_class", "crop", "severity", "chemical", "biological"
    }
    missing_keys = required_keys - set(advisory_data.keys())
    if missing_keys:
        raise ValueError(f"advisory_data missing required keys: {sorted(missing_keys)}")

    # Extract control statuses
    chemical_status = advisory_data["chemical"]["control_status"]
    biological_status = advisory_data["biological"]["control_status"]

    # Look up status template
    status_key = (chemical_status, biological_status)
    if status_key not in STATUS_TEMPLATES:
        raise ValueError(
            f"Invalid status combination: {status_key}. "
            f"Valid statuses: verified, not_verified, not_applicable"
        )

    status_template = STATUS_TEMPLATES[status_key][locale]

    # Get urgency phrase
    severity = advisory_data["severity"]
    if severity not in URGENCY:
        raise ValueError(f"Invalid severity: {severity!r}")

    urgency_phrase = URGENCY[severity][locale]

    # Substitute urgency into template
    intro_text = status_template.format(urgency=urgency_phrase)

    # Build treatment options sections
    sections = [intro_text]

    # Chemical options
    chemical_options = advisory_data["chemical"]["options"]
    if chemical_options and chemical_status == "verified":
        sections.append("\n\nChemical control options:")
        for i, option in enumerate(chemical_options, 1):
            sections.append(f"\n{i}. Active ingredient: {option.get('active_ingredient', 'N/A')}")
            if option.get("formulation"):
                sections.append(f"   Formulation: {option['formulation']}")
            if option.get("dose"):
                sections.append(f"   Dose: {option['dose']} {option.get('dose_unit', '')}".rstrip())
            if option.get("application_method"):
                sections.append(f"   Application: {option['application_method']}")
            if option.get("frequency"):
                sections.append(f"   Frequency: {option['frequency']}")
            if option.get("phi_days") is not None:
                sections.append(f"   PHI: {option['phi_days']} days")
            if option.get("notes"):
                sections.append(f"   Notes: {option['notes']}")

    # Biological options
    biological_options = advisory_data["biological"]["options"]
    if biological_options and biological_status == "verified":
        sections.append("\n\nBiological/IPM control options:")
        for i, option in enumerate(biological_options, 1):
            sections.append(f"\n{i}. Agent: {option.get('agent', 'N/A')}")
            if option.get("agent_type"):
                sections.append(f"   Type: {option['agent_type']}")
            if option.get("formulation"):
                sections.append(f"   Formulation: {option['formulation']}")
            if option.get("dose"):
                sections.append(f"   Dose: {option['dose']} {option.get('dose_unit', '')}".rstrip())
            if option.get("application_method"):
                sections.append(f"   Application: {option['application_method']}")
            if option.get("frequency"):
                sections.append(f"   Frequency: {option['frequency']}")
            if option.get("phi_days") is not None:
                sections.append(f"   PHI: {option['phi_days']} days")
            if option.get("notes"):
                sections.append(f"   Notes: {option['notes']}")

    return "\n".join(sections)