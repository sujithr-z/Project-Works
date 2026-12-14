# expert_validation/notes_templates.py

"""
Standard agronomic note snippets for the expert-validation workflow.

This module provides static, expert-facing commentary templates that an 
agronomist can select and adapt during observation validation. It does NOT 
contain treatment prescriptions, dosages, or farmer-facing advisory text.

The canonical disease taxonomy is sourced from knowledge_base.py. This module
only validates against it to ensure template consistency.
"""

from types import MappingProxyType

from ai.image_detection.postprocessing.knowledge_base import (
    get_disease_metadata,
    UnknownDiseaseClassError,
)


# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------

class NoteTemplateNotFoundError(KeyError):
    """Raised when a known disease lacks a template for the specified severity."""
    pass


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

VALID_SEVERITIES: frozenset[str] = frozenset({"Low", "Moderate", "High", "Severe"})


# ---------------------------------------------------------------------------
# Template Data
# ---------------------------------------------------------------------------

# Keyed by (diagnosis, severity) tuples.
# Diagnosis strings match class labels in knowledge_base.py.
# Content is expert-facing diagnostic commentary only.
# No mandatory runtime placeholders; each entry is a complete plain string.
NOTE_TEMPLATES: MappingProxyType[tuple[str, str], str] = MappingProxyType({
    # late_blight
    ("late_blight", "Low"): "Visual findings are consistent with early or limited late blight. Lesions are small and localized. Field-level confirmation is recommended to rule out other early-stage foliar spots.",
    ("late_blight", "Moderate"): "Visual findings indicate moderate late blight infection with expanding water-soaked lesions. Field-level confirmation is strongly recommended to assess canopy spread.",
    ("late_blight", "High"): "Visual findings are consistent with high-severity late blight. Extensive necrotic lesions and potential sporulation observed. Immediate field-level confirmation and containment assessment are required.",
    ("late_blight", "Severe"): "Visual findings indicate severe late blight with widespread tissue necrosis and high risk of rapid epidemic spread. Urgent field-level confirmation and immediate intervention protocols are advised.",

    # early_blight
    ("early_blight", "Low"): "Visual findings show isolated target-like lesions consistent with early blight. Infection appears localized to lower foliage. Field verification is recommended.",
    ("early_blight", "Moderate"): "Visual findings indicate moderate early blight with characteristic concentric ring lesions spreading to mid-canopy. Field-level confirmation is advised to evaluate defoliation risk.",
    ("early_blight", "High"): "Visual findings are consistent with high-severity early blight. Significant lesion coalescence and yellowing observed. Prompt field verification is required to assess yield impact.",
    ("early_blight", "Severe"): "Visual findings indicate severe early blight with extensive defoliation and advanced lesion development. Urgent field-level confirmation is necessary to prevent further crop loss.",

    # bacterial_spot
    ("bacterial_spot", "Low"): "Visual findings show small, angular, water-soaked spots consistent with early bacterial spot. Field-level confirmation is recommended to distinguish from fungal lesions.",
    ("bacterial_spot", "Moderate"): "Visual findings indicate moderate bacterial spot infection with raised, scabby lesions on foliage or fruit. Field verification is advised to assess spread.",
    ("bacterial_spot", "High"): "Visual findings are consistent with high-severity bacterial spot. Numerous coalescing lesions and potential fruit scabbing observed. Immediate field confirmation is required.",
    ("bacterial_spot", "Severe"): "Visual findings indicate severe bacterial spot with widespread tissue damage and high inoculum pressure. Urgent field-level confirmation and sanitation assessment are advised.",

    # leaf_mold
    ("leaf_mold", "Low"): "Visual findings show pale, yellowish spots with early signs of olive-green sporulation on leaf undersides, consistent with mild leaf mold. Field verification is recommended.",
    ("leaf_mold", "Moderate"): "Visual findings indicate moderate leaf mold infection with distinct chlorotic patches and visible fungal growth on lower leaf surfaces. Field-level confirmation is advised.",
    ("leaf_mold", "High"): "Visual findings are consistent with high-severity leaf mold. Extensive sporulation and leaf yellowing observed. Prompt field verification is required to evaluate canopy health.",
    ("leaf_mold", "Severe"): "Visual findings indicate severe leaf mold with widespread necrosis and heavy sporulation. Urgent field-level confirmation is necessary to prevent complete canopy collapse.",

    # septoria_leaf_spot
    ("septoria_leaf_spot", "Low"): "Visual findings show small, circular lesions with dark margins and tan centers, consistent with early septoria leaf spot. Field verification is recommended.",
    ("septoria_leaf_spot", "Moderate"): "Visual findings indicate moderate septoria leaf spot with numerous lesions coalescing on lower foliage. Field-level confirmation is advised to assess defoliation risk.",
    ("septoria_leaf_spot", "High"): "Visual findings are consistent with high-severity septoria leaf spot. Extensive lesion coverage and visible pycnidia observed. Immediate field confirmation is required.",
    ("septoria_leaf_spot", "Severe"): "Visual findings indicate severe septoria leaf spot with advanced defoliation and high spore load. Urgent field-level confirmation is necessary to mitigate yield loss.",

    # target_spot
    ("target_spot", "Low"): "Visual findings show small, brown lesions with faint concentric rings, consistent with early target spot. Field-level confirmation is recommended.",
    ("target_spot", "Moderate"): "Visual findings indicate moderate target spot infection with distinct target-like lesions on foliage. Field verification is advised to monitor progression.",
    ("target_spot", "High"): "Visual findings are consistent with high-severity target spot. Large, coalescing lesions with prominent concentric rings observed. Prompt field confirmation is required.",
    ("target_spot", "Severe"): "Visual findings indicate severe target spot with extensive tissue necrosis and potential fruit involvement. Urgent field-level confirmation is necessary.",

    # mosaic_virus
    ("mosaic_virus", "Low"): "Visual findings show mild mottling and slight leaf distortion, consistent with early mosaic virus infection. Field-level confirmation is recommended to rule out nutrient stress.",
    ("mosaic_virus", "Moderate"): "Visual findings indicate moderate mosaic virus with distinct light and dark green patterns and noticeable leaf curling. Field verification is advised.",
    ("mosaic_virus", "High"): "Visual findings are consistent with high-severity mosaic virus. Severe leaf distortion, stunting, and pronounced mosaic patterning observed. Immediate field confirmation is required.",
    ("mosaic_virus", "Severe"): "Visual findings indicate severe mosaic virus with extreme stunting, necrosis, and widespread symptom expression. Urgent field-level confirmation and rogueing assessment are advised.",
})


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def get_note_template(
    diagnosis: str,
    severity: str,
) -> str:
    """
    Retrieve a standard expert-facing agronomic note template for a given
    diagnosis and severity level.

    Args:
        diagnosis: The disease class label (must be recognized by knowledge_base).
        severity: The severity level (must be one of VALID_SEVERITIES).

    Returns:
        A plain string containing the expert commentary template.

    Raises:
        UnknownDiseaseClassError: If the diagnosis is not recognized by the
            canonical knowledge base.
        ValueError: If the severity is not in VALID_SEVERITIES.
        NoteTemplateNotFoundError: If the diagnosis is known but no template
            exists for the specific (diagnosis, severity) combination.
    """
    # 1. Validate diagnosis via knowledge base (let UnknownDiseaseClassError propagate)
    get_disease_metadata(diagnosis)

    # 2. Validate severity
    if severity not in VALID_SEVERITIES:
        raise ValueError(
            f"Invalid severity: {severity!r}. "
            f"Must be one of {sorted(VALID_SEVERITIES)}"
        )

    # 3. Lookup template
    template = NOTE_TEMPLATES.get((diagnosis, severity))
    if template is None:
        raise NoteTemplateNotFoundError(
            f"No note template for ({diagnosis!r}, {severity!r})"
        )

    # 4. Return plain string
    return template