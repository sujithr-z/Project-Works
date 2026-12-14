# communication/sms/sms_client.py

"""
Lowest-level SMS transport adapter for the Crop Health Surveillance Platform.

This module is strictly a transport boundary between the application and the
Twilio SMS provider. It does NOT:
- Access databases, PostGIS, or SQLAlchemy
- Know about farmers, observations, fields, or priority events
- Render templates or select locales
- Perform fan-out or batch broadcasting
- Implement automatic retries

V1.1 Provider: Twilio only.
"""

import asyncio
import re
from typing import Any

from backend.config.settings import settings
from communication.sms.sms_errors import (
    SMSClientError,
    InvalidPhoneNumberError,
    InvalidMessageError,
    MessageTooLongError,
    SMSConfigurationError,
    SMSProviderError,
)

# Attempt to import Twilio. Fail lazily so alert_dispatch_service and other
# callers can always import this module; the actual RuntimeError is raised
# from inside send_sms() when the feature is invoked.
try:
    from twilio.rest import Client
    from twilio.base.exceptions import TwilioRestException
    _TWILIO_IMPORT_OK = True
except ImportError as exc:
    _TWILIO_IMPORT_OK = False
    _IMPORT_EXC = exc
    Client = None
    TwilioRestException = None  # type: ignore[assignment,misc]


# ---------------------------------------------------------------------------
# Module Initialization & Configuration
# ---------------------------------------------------------------------------

# Standard ITU-T E.164 format: starts with '+', followed by 1 to 14 digits
_E164_REGEX = re.compile(r"^\+[1-9]\d{1,14}$")

_twilio_client = None
if _TWILIO_IMPORT_OK and getattr(settings, "TWILIO_ACCOUNT_SID", None) and getattr(settings, "TWILIO_AUTH_TOKEN", None):
    _twilio_client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)


def _ensure_twilio_available() -> None:
    """Raise RuntimeError at call-time if Twilio SDK is missing."""
    if not _TWILIO_IMPORT_OK:
        raise RuntimeError(
            "Twilio SDK is required for SMS functionality. "
            "Please install it via: pip install twilio"
        ) from _IMPORT_EXC


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

async def send_sms(
    phone_number: str,
    message: str,
) -> dict[str, Any]:
    """
    Send a single SMS message via Twilio.

    This function executes the synchronous Twilio SDK call in a background
    thread to avoid blocking the async event loop. It performs strict
    input validation but does NOT perform retries, fan-out, or delivery
    confirmation (a successful return only means Twilio accepted the request).

    Args:
        phone_number: Destination phone number in strict E.164 format
            (e.g., "+919876543210"). No normalization is performed.
        message: The fully rendered SMS text to send.

    Returns:
        dict: A normalized success response containing:
            - "provider": "twilio"
            - "message_id": The Twilio Message SID (e.g., "SM...")
            - "status": The initial provider submission status (e.g., "queued")

    Raises:
        InvalidPhoneNumberError: If phone_number is not a valid E.164 string.
        InvalidMessageError: If message is not a non-empty string.
        MessageTooLongError: If message exceeds 1600 characters.
        SMSConfigurationError: If Twilio credentials are missing (raised at init).
        SMSProviderError: If Twilio rejects the request or a network failure occurs.
    """
    # 0. Fail at call-time if Twilio SDK was not importable at module load.
    _ensure_twilio_available()

    # 1. Validate phone number (E.164 format)
    if not isinstance(phone_number, str) or not _E164_REGEX.match(phone_number):
        raise InvalidPhoneNumberError(
            f"Phone number must be in E.164 format (e.g., '+919876543210'), "
            f"got: {phone_number!r}"
        )

    # 2. Validate message type and emptiness
    if not isinstance(message, str) or not message.strip():
        raise InvalidMessageError(
            "Message must be a non-empty string."
        )

    # 3. Validate message length (hard application limit)
    if len(message) > 1600:
        raise MessageTooLongError(
            f"Message exceeds the 1600-character V1.1 application limit "
            f"(actual length: {len(message)} characters)."
        )

    # 4. Execute Twilio SDK call in a background thread
    try:
        message_obj = await asyncio.to_thread(
            _twilio_client.messages.create,
            body=message,
            from_=settings.TWILIO_FROM_NUMBER,
            to=phone_number,
        )
    except TwilioRestException as e:
        # Catch provider-specific rejections (e.g., invalid from number, blocked, etc.)
        error_details = f"Twilio HTTP {getattr(e, 'status', 'unknown')}, Code {getattr(e, 'code', 'unknown')}"
        raise SMSProviderError(
            f"Twilio provider rejected the request: {error_details}"
        ) from e
    except Exception as e:
        # Catch network failures, timeouts, or other unexpected errors
        raise SMSProviderError(
            f"Network or provider failure during SMS dispatch: {type(e).__name__}"
        ) from e

    # 5. Return normalized success response
    # Note: 'status' here is the initial submission status (e.g., "queued", "accepted"),
    # NOT a guarantee of final delivery to the farmer's device.
    return {
        "provider": "twilio",
        "message_id": str(message_obj.sid),
        "status": str(message_obj.status),
    }