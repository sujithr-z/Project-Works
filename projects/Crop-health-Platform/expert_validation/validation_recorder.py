# expert_validation/validation_recorder.py

"""
Expert validation recorder for the Crop Health Surveillance Platform.

This module is the write boundary for agronomist validation decisions.
It persists expert review actions (validated/rejected/retest) to the
expert_validation table without modifying the original observation data.

This module does NOT:
- Modify observation.diagnosis, observation.confidence, or observation.severity
- Generate advisories or dispatch notifications
- Calculate risk or perform disease classification
- Create database sessions or commit transactions
- Generate note templates (notes are passed in already-finalized)

Schema mapping note:
The public API uses semantic names (validator_id, status, notes) while the
underlying frozen seven-table schema uses (expert_id, decision, comments).
This module maps between them transparently.
"""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import text

from backend.models.expert_validation import ExpertValidation


# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------

class ObservationNotFoundError(Exception):
    """Raised when the specified observation_id does not exist."""
    pass


class ValidatorNotFoundError(Exception):
    """Raised when the specified validator_id does not exist in the farmer table."""
    pass


class InvalidValidationStatusError(ValueError):
    """Raised when the specified validation status is not in VALIDATION_STATUSES."""
    pass


class ValidationAlreadyRecordedError(Exception):
    """Raised when a 'validated' expert_validation record already exists for the observation."""
    pass


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

# Canonical DB-level decision values (locked by schema.sql):
_DB_DECISION_CONFIRMED = "confirmed"
_DB_DECISION_CORRECTED = "corrected"
_DB_DECISION_REJECTED = "rejected"

# Application-layer validation status vocabulary used by API / UI / services:
APP_VALIDATION_STATUSES = frozenset({"validated", "rejected", "retest", "confirmed", "corrected"})

# Mapping: app-layer status → (db_decision, blocks_duplicates)
#   "validated" is the app-layer synonym for schema-level "confirmed"
#   "confirmed" is also accepted directly (schema-native wording)
#   "corrected" maps to schema-level "corrected" and blocks
#   "rejected" maps to schema-level "rejected" and does NOT block
#   "retest"    maps to schema-level "rejected" and does NOT block (w/ note)
_STATUS_TO_DB_DECISION: dict[str, str] = {
    "validated": _DB_DECISION_CONFIRMED,
    "confirmed": _DB_DECISION_CONFIRMED,
    "corrected": _DB_DECISION_CORRECTED,
    "rejected": _DB_DECISION_REJECTED,
    "retest": _DB_DECISION_REJECTED,
}

# Statuses that BLOCK further validations (because they represent a final
# expert verdict on the diagnosis — confirmed or corrected).
_BLOCKING_DECISIONS = frozenset({_DB_DECISION_CONFIRMED, _DB_DECISION_CORRECTED})


def _map_status_to_decision(status: str) -> str:
    """Map an application-layer status to a canonical DB-level decision value.

    Raises InvalidValidationStatusError if the status is unrecognized.
    """
    if status not in _STATUS_TO_DB_DECISION:
        raise InvalidValidationStatusError(
            f"Invalid status: {status!r}. "
            f"Must be one of {sorted(APP_VALIDATION_STATUSES)}"
        )
    return _STATUS_TO_DB_DECISION[status]


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def record_validation(
    session,
    *,
    observation_id: str,
    validator_id: str,
    status: str,
    corrected_diagnosis: Optional[str] = None,
    confidence_override: Optional[float] = None,
    notes: Optional[str] = None,
) -> str:
    """
    Record an agronomist's validation decision for an observation.

    Maps application-layer status vocabulary to the canonical schema-level
    decision values required by the locked expert_validation table:
        validated → confirmed (blocks further validations)
        confirmed → confirmed (blocks further validations, schema-native)
        corrected → corrected (blocks further validations; uses corrected_diagnosis)
        rejected  → rejected  (does NOT block)
        retest    → rejected  (does NOT block, marked w/ note in comments)
    """
    # ── 1. Validate status and map to DB-level decision ─────────────────
    decision = _map_status_to_decision(status)

    # ── 2. Validate confidence_override ─────────────────────────────────
    if confidence_override is not None:
        if isinstance(confidence_override, bool) or not isinstance(confidence_override, (int, float)):
            raise ValueError(
                f"confidence_override must be numeric or None, "
                f"got {type(confidence_override).__name__}"
            )
        if confidence_override < 0.0 or confidence_override > 1.0:
            raise ValueError(
                f"confidence_override must be in [0.0, 1.0], got {confidence_override}"
            )

    # ── 2b. Validate corrected_diagnosis consistency ────────────────────
    # A 'corrected' decision requires a corrected_diagnosis.
    # Non-'corrected' decisions should not carry a corrected_diagnosis.
    if decision == _DB_DECISION_CORRECTED:
        if not corrected_diagnosis or not corrected_diagnosis.strip():
            raise InvalidValidationStatusError(
                "A 'corrected' validation requires a non-empty corrected_diagnosis."
            )
    elif corrected_diagnosis is not None:
        # Silently clear corrected_diagnosis for decisions that aren't 'corrected'
        corrected_diagnosis = None

    # ── 3. Verify observation exists ────────────────────────────────────
    obs_exists = session.execute(
        text("SELECT 1 FROM observation WHERE id = :obs_id LIMIT 1"),
        {"obs_id": observation_id},
    ).fetchone()
    if obs_exists is None:
        raise ObservationNotFoundError(
            f"Observation with id {observation_id!r} not found"
        )

    # ── 4. Verify validator exists ──────────────────────────────────────
    validator_exists = session.execute(
        text("SELECT 1 FROM farmer WHERE id = :val_id LIMIT 1"),
        {"val_id": validator_id},
    ).fetchone()
    if validator_exists is None:
        raise ValidatorNotFoundError(
            f"Validator (farmer) with id {validator_id!r} not found"
        )

    # ── 5. Check for existing BLOCKING decision record ──────────────────
    # 'confirmed' and 'corrected' are final verdicts and block further
    # validations. 'rejected' or 'retest' (both stored as 'rejected' in DB)
    # are non-blocking and allow new validations.
    existing_blocking = session.execute(
        text(
            "SELECT 1 FROM expert_validation "
            "WHERE observation_id = :obs_id "
            f"  AND decision IN ({','.join(':%d' % (i+1) for i in range(len(_BLOCKING_DECISIONS)))}) "
            "LIMIT 1"
        ),
        {
            "obs_id": observation_id,
            **{str(i+1): d for i, d in enumerate(_BLOCKING_DECISIONS)},
        },
    ).fetchone()
    if existing_blocking is not None:
        raise ValidationAlreadyRecordedError(
            f"A blocking expert_validation record (confirmed/corrected) already exists for "
            f"observation {observation_id!r}"
        )

    # ── 6. Build notes/comments: include retest marker + confidence_override note
    #    since the frozen seven-table schema has no confidence_override column.
    final_comments_parts = []
    if notes:
        final_comments_parts.append(notes)
    if status == "retest":
        final_comments_parts.append("[System: Expert requested retest]")
    if confidence_override is not None:
        final_comments_parts.append(
            f"[System: confidence_override={float(confidence_override):.4f}]"
        )
    final_comments = "\n\n".join(final_comments_parts) if final_comments_parts else None

    # ── 7. Construct and persist the validation record ──────────────────
    validation = ExpertValidation(
        observation_id=observation_id,
        expert_id=validator_id,
        decision=decision,
        corrected_diagnosis=corrected_diagnosis,
        comments=final_comments,
        validated_at=datetime.now(timezone.utc),
    )

    session.add(validation)

    # ── 8. Synchronize observation expert_status ───────────────────────
    session.execute(
        text("UPDATE observation SET expert_status = :status, updated_at = NOW() WHERE id = :obs_id"),
        {"status": decision, "obs_id": observation_id}
    )

    session.flush()  # Makes the generated id available

    return str(validation.id)