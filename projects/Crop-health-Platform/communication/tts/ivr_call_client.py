# communication/tts/ivr_call_client.py

"""
IVR call placement client for the Crop Health Surveillance Platform.

This module orchestrates outbound telephony calls using Twilio Voice.
It does NOT:
- Write to the notification table (handled by alert_dispatch_service.py).
- Delete audio files after call initiation (lifecycle owned by tts_media.py).
- Wrap or rename register_media exceptions (they propagate unchanged).
"""

import asyncio
from typing import Any

from backend.config.settings import settings
from communication.tts.tts_media import register_media

try:
    from twilio.rest import Client
    from twilio.base.exceptions import TwilioRestException
    _TWILIO_IMPORT_OK = True
except ImportError as exc:
    _TWILIO_IMPORT_OK = False
    _IMPORT_EXC = exc
    Client = None
    TwilioRestException = None  # type: ignore[assignment,misc]


def _ensure_twilio_available() -> None:
    """Raise RuntimeError at call-time if Twilio SDK is missing."""
    if not _TWILIO_IMPORT_OK:
        raise RuntimeError(
            "Twilio SDK is required for IVR functionality. "
            "Please install it via: pip install twilio"
        ) from _IMPORT_EXC


# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------

class IVRClientError(Exception):
    """Base exception for IVR communication-layer failures."""
    pass


class IVRConfigurationError(IVRClientError, RuntimeError):
    """Required Twilio configuration is missing or invalid."""
    pass


class InvalidPhoneNumberError(IVRClientError, ValueError):
    """Phone number is not in E.164 format."""
    pass


class InvalidMediaURLError(IVRClientError, ValueError):
    """Generated media URL is invalid or unreachable."""
    pass


class TwilioCallError(IVRClientError, RuntimeError):
    """Twilio rejected the call request or a network/provider failure occurred."""
    pass


# ---------------------------------------------------------------------------
# Module Initialization & Client
# ---------------------------------------------------------------------------

_twilio_client = None
if _TWILIO_IMPORT_OK and getattr(settings, "TWILIO_ACCOUNT_SID", None) and getattr(settings, "TWILIO_AUTH_TOKEN", None):
    _twilio_client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)


async def dispatch_ivr_call(phone_number: str, audio_path: str) -> dict[str, str]:
    """
    Dispatch an outbound IVR call to a farmer with a registered audio advisory.
    """
    # Fail at call-time if Twilio SDK was not importable at module load.
    _ensure_twilio_available()

    if not _twilio_client:
        if not getattr(settings, "TWILIO_ACCOUNT_SID", None) or not getattr(settings, "TWILIO_AUTH_TOKEN", None):
            raise IVRConfigurationError(
                "Required IVR configuration missing: TWILIO_ACCOUNT_SID or TWILIO_AUTH_TOKEN. "
                "Please ensure they are set in backend/config/settings.py or environment."
            )

    # 1. Validate phone number format (E.164)
    if not phone_number or not phone_number.startswith("+") or len(phone_number) < 10:
        raise InvalidPhoneNumberError(
            f"Phone number '{phone_number}' is not a valid E.164 string."
        )

    # 2. Register media (propagates tts_media exceptions unchanged)
    media_url = register_media(audio_path, ttl_seconds=3600)
    
    if not media_url or not media_url.startswith("http"):
        raise InvalidMediaURLError(f"Invalid media URL generated: {media_url}")

    # 3. Build TwiML
    twiml = f"<Response><Play>{media_url}</Play></Response>"

    # 4. Execute Twilio SDK call in a background thread
    try:
        result = await asyncio.to_thread(
            _twilio_client.calls.create,
            to=phone_number,
            from_=settings.TWILIO_FROM_NUMBER,
            twiml=twiml,
        )
    except TwilioRestException as e:
        error_details = f"Twilio HTTP {getattr(e, 'status', 'unknown')}, Code {getattr(e, 'code', 'unknown')}"
        raise TwilioCallError(f"Twilio provider rejected the call: {error_details}") from e
    except Exception as e:
        raise TwilioCallError(f"Network or provider failure during IVR dispatch: {type(e).__name__}") from e

    # 5. Return normalized success response
    return {
        "call_sid": str(result.sid),
        "status": str(result.status),
    }


# Alias for service-layer callers
place_ivr_call = dispatch_ivr_call