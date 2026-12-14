# backend/services/alert_dispatch_service.py

"""
Communication orchestration service for the Crop Health Surveillance Platform.

This module is the application-level dispatcher that decides:
- WHO should receive an alert (affected farmers)
- THROUGH WHICH CHANNEL (SMS, IVR)
- WHEN (immediate dispatch with idempotency checks)

It does NOT:
- Generate advisory content (delegated to advisory_builder)
- Translate text (delegated to advisory_localizer via advisory_builder)
- Perform risk calculations, AI inference, or spatial clustering
- Directly call Twilio SMS/Voice APIs (delegated to sms_client / ivr_call_client)
- Synthesize audio (delegated to tts_generator)

The communication subsystem (sms_client, ivr_call_client, tts_generator,
sms_templates) owns transport concerns. This service owns fan-out,
recipient selection, idempotency, and notification persistence.
"""

import logging
from typing import Any, Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from backend.models.expert_validation import ExpertValidation
from backend.models.farmer import Farmer
from backend.models.field import Field
from backend.models.notification import Notification
from backend.models.observation import Observation
from backend.models.priority_event import PriorityEvent

from backend.config.settings import settings

# Advisory composition (owns message content)
from advisory.advisory_builder import build_advisory

# SMS channel
from communication.sms.sms_client import (
    SMSClientError,
    send_sms,
)
from communication.sms.sms_templates import format_advisory_sms

# IVR channel
from communication.tts.ivr_call_client import IVRClientError, place_ivr_call
from communication.tts.tts_generator import TTSError, generate_tts


logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------

class AlertDispatchError(Exception):
    """Base exception for alert dispatch failures."""
    pass


class RecipientNotFoundError(AlertDispatchError):
    """No valid recipient could be identified for the alert."""
    pass


class AdvisoryNotEligibleError(AlertDispatchError):
    """The observation/priority event is not eligible for advisory dispatch."""
    pass


# ---------------------------------------------------------------------------
# Channel selection policy
# ---------------------------------------------------------------------------
# SMS is the baseline alert channel. High and critical alerts additionally
# escalate through an outbound voice call. The advisory_builder returns all
# supported locales; this service selects the farmer's preferred locale.

DEFAULT_CHANNELS = ("sms",)
VOICE_ESCALATION_SEVERITIES = frozenset({"high", "critical"})


def _select_channels(severity: Optional[str]) -> tuple[str, ...]:
    """Return SMS for every alert and IVR only for high/critical alerts."""
    normalized = (severity or "").strip().lower()
    if normalized in VOICE_ESCALATION_SEVERITIES:
        return ("sms", "ivr")
    return DEFAULT_CHANNELS


# ---------------------------------------------------------------------------
# Demo Mode Helper
# ---------------------------------------------------------------------------

def _get_demo_phone_number(farmer: Farmer) -> str:
    """
    Override farmer's phone number with demo number if demo mode is enabled.
    
    For demonstration purposes, all SMS alerts are sent to a single demo number
    instead of the actual farmer's phone number.
    """
    if getattr(settings, "DEMO_MODE", False):
        demo_number = getattr(settings, "DEMO_SMS_NUMBER", None)
        if demo_number:
            logger.info(
                "DEMO MODE: Redirecting SMS from farmer %s (%s) to demo number %s",
                farmer.id, farmer.phone_number, demo_number
            )
            return demo_number
    return farmer.phone_number


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _resolve_locale(farmer: Farmer) -> str:
    """
    Determine the locale for a farmer's advisory.
    
    Falls back to 'en' if the farmer's preferred_language is missing or
    unsupported. Does not guess based on geography.
    """
    supported = {"en", "hi", "mr"}
    preferred = getattr(farmer, "preferred_language", None)
    if preferred in supported:
        return preferred
    return "en"


def _build_advisory_payload(observation: Observation, validation: ExpertValidation) -> dict:
    """
    Construct the observation/validation dicts expected by advisory_builder.
    
    The advisory_builder is decoupled from SQLAlchemy — it operates on plain
    dicts. This helper bridges from ORM objects to the builder's contract.
    """
    obs_dict = {
        "observation_id": str(observation.id),
        "crop_type": observation.crop,
        "diagnosis": observation.diagnosis,
        "confidence": observation.confidence,
        "severity": observation.severity,
    }
    
    # Compat mapping: DB stores confirmed/corrected/rejected as decisions.
    # advisory_builder contract requires validation.status == "validated"
    # for confirmed (AI verified) and corrected (expert re-diagnosed) records.
    _BLOCKING_TO_STATUS = {"confirmed": "validated", "corrected": "validated"}
    compat_status = _BLOCKING_TO_STATUS.get(validation.decision, validation.decision or "rejected")
    
    # confidence_override does not exist as a DB column. It was embedded into
    # the comments field by validation_recorder.record_validation if provided.
    # For V1.1 advisory purposes, pass None (no override) — the override was
    # already reflected in any post-validation observation.confidence update
    # at validation time. If the caller ever needs it, parse the structured
    # prefix from validation.comments (format: "[co=<float>]" / "[retest=true]").
    val_dict = {
        "status": compat_status,
        "confidence_override": None,
    }
    
    return build_advisory(obs_dict, val_dict)


def _find_validated_expert_record(
    session: Session,
    observation_id: UUID,
) -> Optional[ExpertValidation]:
    """
    Find the most recent blocking expert_validation record for an observation.

    The locked schema stores decisions in {'confirmed','corrected','rejected'}.
    A "validated" (eligible for advisory) record is one whose decision is
    'confirmed' or 'corrected'.
    """
    query = (
        select(ExpertValidation)
        .where(
            ExpertValidation.observation_id == observation_id,
            ExpertValidation.decision.in_(["confirmed", "corrected"]),
        )
        .order_by(ExpertValidation.validated_at.desc())
        .limit(1)
    )
    return session.execute(query).scalar_one_or_none()


def _is_notification_already_sent(
    session: Session,
    *,
    farmer_id: UUID,
    priority_event_id: Optional[UUID],
    channel: str,
) -> bool:
    """
    Idempotency check: has a notification for this (farmer, event, channel)
    already been successfully dispatched?
    
    Uses the locked notification schema's status values: 'sent', 'delivered'
    indicate successful dispatch. 'pending' and 'failed' do not.
    """
    query = select(Notification).where(
        Notification.farmer_id == farmer_id,
        Notification.channel == channel,
        Notification.status.in_(["sent", "delivered"]),
    )
    
    if priority_event_id is not None:
        query = query.where(Notification.priority_event_id == priority_event_id)
    else:
        # For non-priority-event notifications, we can't reliably dedup without
        # an observation_id column on the notification table. Flag as schema gap.
        # For V1.1, skip idempotency check for these to avoid false positives.
        return False
    
    result = session.execute(query).scalar_one_or_none()
    return result is not None


def _create_notification_record(
    session: Session,
    *,
    farmer_id: UUID,
    priority_event_id: Optional[UUID],
    channel: str,
    title: str,
    message: str,
    audio_url: Optional[str],
    status: str,
) -> Notification:
    """
    Persist a notification record representing a dispatch attempt.
    """
    notification = Notification(
        farmer_id=farmer_id,
        priority_event_id=priority_event_id,
        channel=channel,
        title=title,
        message=message,
        audio_url=audio_url,
        status=status,
    )
    session.add(notification)
    session.flush()
    return notification


async def _dispatch_sms(
    farmer: Farmer,
    advisory_messages: dict,
    locale: str,
) -> dict:
    """
    Dispatch an SMS alert to a farmer.
    
    Returns a result dict with success/failure info.
    """
    message_text = advisory_messages.get(locale) or advisory_messages.get("en")
    
    try:
        sms_text = format_advisory_sms(message_text)
    except Exception as e:
        return {
            "success": False,
            "error": f"SMS formatting failed: {e}",
            "channel": "sms",
        }
    
    try:
        # Use demo phone number if demo mode is enabled
        phone_number = _get_demo_phone_number(farmer)
        result = await send_sms(phone_number, sms_text)
        return {
            "success": True,
            "channel": "sms",
            "provider": result.get("provider"),
            "message_id": result.get("message_id"),
            "status": result.get("status"),
            "demo_mode": getattr(settings, "DEMO_MODE", False),
            "original_farmer_phone": farmer.phone_number if getattr(settings, "DEMO_MODE", False) else None,
        }
    except SMSClientError as e:
        return {
            "success": False,
            "error": f"SMS dispatch failed: {e}",
            "channel": "sms",
        }


async def _dispatch_ivr(
    farmer: Farmer,
    advisory_messages: dict,
    locale: str,
) -> dict:
    """
    Dispatch an IVR call to a farmer.
    
    Flow: generate TTS audio → register media → place IVR call.
    The audio file lifecycle is owned by tts_media.py (TTL-based cleanup).
    """
    message_text = advisory_messages.get(locale) or advisory_messages.get("en")
    
    # 1. Generate TTS audio
    try:
        audio_path = await generate_tts(message_text, locale)
    except TTSError as e:
        return {
            "success": False,
            "error": f"TTS generation failed: {e}",
            "channel": "ivr",
        }
    
    # 2. Place IVR call (register_media is called internally by ivr_call_client)
    try:
        # Use demo phone number if demo mode is enabled
        phone_number = _get_demo_phone_number(farmer)
        result = await place_ivr_call(phone_number, audio_path)
        return {
            "success": True,
            "channel": "ivr",
            "call_sid": result.get("call_sid"),
            "status": result.get("status"),
            "demo_mode": getattr(settings, "DEMO_MODE", False),
            "original_farmer_phone": farmer.phone_number if getattr(settings, "DEMO_MODE", False) else None,
        }
    except IVRClientError as e:
        return {
            "success": False,
            "error": f"IVR dispatch failed: {e}",
            "channel": "ivr",
        }


async def _dispatch_to_farmer(
    farmer: Farmer,
    advisory_messages: dict,
    channel: str,
    locale: str,
) -> dict:
    """
    Dispatch an alert to a single farmer via the specified channel.
    """
    if channel == "sms":
        return await _dispatch_sms(farmer, advisory_messages, locale)
    elif channel == "ivr":
        return await _dispatch_ivr(farmer, advisory_messages, locale)
    else:
        return {
            "success": False,
            "error": f"Unsupported channel: {channel}",
            "channel": channel,
        }


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

async def dispatch_priority_event(
    session: Session,
    *,
    priority_event_id: UUID,
) -> dict:
    """
    Dispatch alerts for a priority surveillance event to affected farmers.
    
    V1.1 scope:
    - Notifies the anchor farmer (farmer of the priority event's observation).
    - SCHEMA GAP: Broader spatial fan-out (all farmers within hotspot radius)
      requires a new PostGIS query not yet exposed by postgis_queries.py.
      This should be added deliberately as a new function in postgis_queries.py
      rather than embedding raw SQL here.
    
    Args:
        session: Injected SQLAlchemy session.
        priority_event_id: UUID of the priority event to dispatch.
    
    Returns:
        dict: Summary of dispatch attempts with per-recipient results.
    
    Raises:
        AlertDispatchError: If the priority event cannot be loaded.
    """
    # 1. Load priority event
    priority_event = session.get(PriorityEvent, priority_event_id)
    if priority_event is None:
        raise AlertDispatchError(
            f"Priority event {priority_event_id} not found"
        )
    
    # 2. Get anchor observation → field → farmer
    observation = session.get(Observation, priority_event.observation_id)
    if observation is None:
        raise AlertDispatchError(
            f"Observation {priority_event.observation_id} not found for priority event"
        )
    
    field = session.get(Field, observation.field_id)
    if field is None:
        raise AlertDispatchError(
            f"Field {observation.field_id} not found for observation"
        )
    
    farmer = session.get(Farmer, field.farmer_id)
    if farmer is None:
        raise RecipientNotFoundError(
            f"Farmer {field.farmer_id} not found for field"
        )
    
    # 3. Build recipient list
    # V1.1: anchor farmer only. Broader spatial fan-out is a schema/query gap.
    recipients = [farmer]
    
    # 4. Build advisory content
    # For priority events, we need a validated expert_validation record.
    # If none exists, we cannot build a farmer-facing advisory.
    validation = _find_validated_expert_record(session, observation.id)
    if validation is None:
        raise AdvisoryNotEligibleError(
            f"Observation {observation.id} has no validated expert record; "
            f"cannot build advisory for priority event dispatch."
        )
    
    advisory_payload = _build_advisory_payload(observation, validation)
    advisory_messages = advisory_payload["messages"]
    
    # 5. Fan-out dispatch
    channels = _select_channels(
        getattr(priority_event, "severity_level", None) or observation.severity
    )
    results = []
    attempted = 0
    succeeded = 0
    failed = 0
    
    for recipient in recipients:
        locale = _resolve_locale(recipient)
        
        for channel in channels:
            # Idempotency check
            if _is_notification_already_sent(
                session,
                farmer_id=recipient.id,
                priority_event_id=priority_event_id,
                channel=channel,
            ):
                logger.info(
                    "Skipping duplicate dispatch: farmer=%s event=%s channel=%s",
                    recipient.id, priority_event_id, channel,
                )
                continue
            
            attempted += 1
            
            # Dispatch
            dispatch_result = await _dispatch_to_farmer(
                recipient, advisory_messages, channel, locale,
            )
            
            # Persist notification record
            # Use two-phase approach: create pending record, then update after dispatch
            # to avoid holding a transaction open during external network calls.
            title = f"Alert: {observation.diagnosis or 'Disease'} detected nearby"
            message_text = advisory_messages.get(locale) or advisory_messages.get("en", "")
            
            try:
                status = "sent" if dispatch_result["success"] else "failed"
                notification = _create_notification_record(
                    session,
                    farmer_id=recipient.id,
                    priority_event_id=priority_event_id,
                    channel=channel,
                    title=title,
                    message=message_text[:2000],  # Truncate to reasonable length
                    audio_url=None,  # IVR audio is ephemeral, not persisted
                    status=status,
                )
                session.commit()
            except SQLAlchemyError:
                session.rollback()
                logger.exception(
                    "Failed to persist notification record for farmer=%s",
                    recipient.id,
                )
            
            if dispatch_result["success"]:
                succeeded += 1
            else:
                failed += 1
            
            results.append({
                "farmer_id": str(recipient.id),
                "channel": channel,
                **dispatch_result,
            })
    
    return {
        "priority_event_id": str(priority_event_id),
        "attempted": attempted,
        "succeeded": succeeded,
        "failed": failed,
        "results": results,
    }


async def dispatch_advisory(
    session: Session,
    *,
    observation_id: UUID,
) -> dict:
    """
    Dispatch a farmer-facing advisory for a validated observation.
    
    This is the individual-advisory path (as opposed to priority_event
    outbreak alerts). The observation must have expert_status in
    {'confirmed','corrected'} and at least one expert_validation record
    with decision in {'confirmed','corrected'}.
    
    Args:
        session: Injected SQLAlchemy session.
        observation_id: UUID of the validated observation.
    
    Returns:
        dict: Summary of dispatch attempts with per-recipient results.
    
    Raises:
        AdvisoryNotEligibleError: If the observation is not validated.
        RecipientNotFoundError: If no valid recipient can be identified.
    """
    # 1. Load observation
    observation = session.get(Observation, observation_id)
    if observation is None:
        raise AlertDispatchError(f"Observation {observation_id} not found")
    
    # 2. Verify validation status
    if observation.expert_status not in ("confirmed", "corrected"):
        raise AdvisoryNotEligibleError(
            f"Observation {observation_id} has expert_status="
            f"'{observation.expert_status}', not 'confirmed'/'corrected'. "
            f"Raw AI detections must not become treatment messages."
        )
    
    # 3. Get validated expert_validation record
    validation = _find_validated_expert_record(session, observation_id)
    if validation is None:
        raise AdvisoryNotEligibleError(
            f"Observation {observation_id} has no validated expert_validation record."
        )
    
    # 4. Get farmer via field
    field = session.get(Field, observation.field_id)
    if field is None:
        raise RecipientNotFoundError(
            f"Field {observation.field_id} not found for observation"
        )
    
    farmer = session.get(Farmer, field.farmer_id)
    if farmer is None:
        raise RecipientNotFoundError(
            f"Farmer {field.farmer_id} not found for field"
        )
    
    # 5. Build advisory content
    advisory_payload = _build_advisory_payload(observation, validation)
    advisory_messages = advisory_payload["messages"]
    
    # 6. Find related priority_event for idempotency (if any)
    # The notification table uses priority_event_id for idempotency.
    # If this observation has a linked priority_event, use it.
    # SCHEMA GAP: notification table lacks observation_id, so for advisories
    # without a priority_event, we cannot reliably dedup. Flagged for future.
    pe_query = (
        select(PriorityEvent)
        .where(PriorityEvent.observation_id == observation_id)
        .order_by(PriorityEvent.detected_at.desc())
        .limit(1)
    )
    priority_event = session.execute(pe_query).scalar_one_or_none()
    priority_event_id = priority_event.id if priority_event else None
    
    # 7. Fan-out dispatch
    channels = _select_channels(
        getattr(priority_event, "severity_level", None) or observation.severity
    )
    results = []
    attempted = 0
    succeeded = 0
    failed = 0
    
    locale = _resolve_locale(farmer)
    
    for channel in channels:
        # Idempotency check (only if we have a priority_event_id)
        if priority_event_id is not None and _is_notification_already_sent(
            session,
            farmer_id=farmer.id,
            priority_event_id=priority_event_id,
            channel=channel,
        ):
            logger.info(
                "Skipping duplicate dispatch: farmer=%s event=%s channel=%s",
                farmer.id, priority_event_id, channel,
            )
            continue
        
        attempted += 1
        
        # Dispatch
        dispatch_result = await _dispatch_to_farmer(
            farmer, advisory_messages, channel, locale,
        )
        
        # Persist notification record
        title = f"Advisory: {observation.diagnosis or 'Disease'} on your field"
        message_text = advisory_messages.get(locale) or advisory_messages.get("en", "")
        
        try:
            status = "sent" if dispatch_result["success"] else "failed"
            notification = _create_notification_record(
                session,
                farmer_id=farmer.id,
                priority_event_id=priority_event_id,
                channel=channel,
                title=title,
                message=message_text[:2000],
                audio_url=None,
                status=status,
            )
            session.commit()
        except SQLAlchemyError:
            session.rollback()
            logger.exception(
                "Failed to persist notification record for farmer=%s",
                farmer.id,
            )
        
        if dispatch_result["success"]:
            succeeded += 1
        else:
            failed += 1
        
        results.append({
            "farmer_id": str(farmer.id),
            "channel": channel,
            **dispatch_result,
        })
    
    return {
        "observation_id": str(observation_id),
        "priority_event_id": str(priority_event_id) if priority_event_id else None,
        "attempted": attempted,
        "succeeded": succeeded,
        "failed": failed,
        "results": results,
    }