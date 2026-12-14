# communication/tts/tts_generator.py

"""
Server-side Text-to-Speech (TTS) generator for the Crop Health Surveillance Platform.

This module converts already-localized advisory text into temporary MP3 audio artifacts
for downstream IVR consumption. It does NOT:
- Generate advisory content, translate text, or reword input
- Place phone calls or interact with Twilio Voice/TwiML
- Access databases, PostgreSQL, or PostGIS
- Send SMS or manage notification fan-out
- Serve browser-based SpeechSynthesis (Farmer App)

V1.1 Provider: Google Cloud Text-to-Speech.
"""

import asyncio
import os
import time
import uuid
from pathlib import Path
from typing import Any

from backend.config.settings import settings

try:
    from google.cloud import texttospeech
    from google.api_core.exceptions import GoogleAPIError
    _GOOGLE_TTS_IMPORT_OK = True
except ImportError as exc:
    _GOOGLE_TTS_IMPORT_OK = False
    _IMPORT_EXC = exc
    texttospeech = None  # type: ignore[assignment]
    GoogleAPIError = None  # type: ignore[assignment,misc]


def _ensure_google_tts_available() -> None:
    """Raise RuntimeError at call-time if Google TTS SDK is missing."""
    if not _GOOGLE_TTS_IMPORT_OK:
        raise RuntimeError(
            "Google Cloud Text-to-Speech SDK is required. "
            "Please install it via: pip install google-cloud-texttospeech"
        ) from _IMPORT_EXC


# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------

class TTSError(Exception):
    """Base exception for TTS subsystem errors."""
    pass


class TTSConfigurationError(TTSError, RuntimeError):
    """Required TTS configuration is missing or invalid."""
    pass


class InvalidTTSInputError(TTSError, ValueError):
    """TTS input text is empty, None, or not a string."""
    pass


class UnsupportedLocaleError(TTSError, ValueError):
    """Requested locale is not supported."""
    pass


class TTSInputTooLongError(TTSError, ValueError):
    """TTS input exceeds the maximum allowed UTF-8 byte length."""
    pass


class TTSProviderError(TTSError, RuntimeError):
    """Google Cloud TTS rejected the request or a network/provider failure occurred."""
    pass


class TTSAudioWriteError(TTSError, RuntimeError):
    """Failed to write the generated audio bytes to the temporary filesystem."""
    pass


# ---------------------------------------------------------------------------
# Module Initialization & Configuration
# ---------------------------------------------------------------------------

# Locale to Google Cloud language code mapping
LOCALE_TO_LANGUAGE = {
    "en": "en-IN",
    "hi": "hi-IN",
    "mr": "mr-IN",
}

# Default configuration values (can be overridden via settings)
TTS_MAX_INPUT_BYTES = getattr(settings, "TTS_MAX_INPUT_BYTES", 5000)
TTS_TEMP_DIR = Path(getattr(settings, "TTS_TEMP_DIR", "/tmp/crop-health-tts"))
TTS_TEMP_MAX_AGE_SECONDS = getattr(settings, "TTS_TEMP_MAX_AGE_SECONDS", 3600)

# Voice configuration (must be set in settings for production)
TTS_VOICE_EN = getattr(settings, "TTS_VOICE_EN", "en-IN-Chirp3-HD-Achernar")
TTS_VOICE_HI = getattr(settings, "TTS_VOICE_HI", "hi-IN-Chirp3-HD-Achernar")
TTS_VOICE_MR = getattr(settings, "TTS_VOICE_MR", "mr-IN-Chirp3-HD-Achernar")

LOCALE_TO_VOICE = {
    "en": TTS_VOICE_EN,
    "hi": TTS_VOICE_HI,
    "mr": TTS_VOICE_MR,
}


def _validate_and_init_config() -> None:
    """Validate TTS configuration and initialize the temporary directory."""
    required_voices = ["TTS_VOICE_EN", "TTS_VOICE_HI", "TTS_VOICE_MR"]
    for voice_setting in required_voices:
        if not getattr(settings, voice_setting, None):
            raise TTSConfigurationError(
                f"Required TTS configuration missing: {voice_setting}. "
                f"Please ensure it is set in backend/config/settings.py or environment."
            )

    # Ensure temp directory exists and is writable
    try:
        TTS_TEMP_DIR.mkdir(parents=True, exist_ok=True)
        test_file = TTS_TEMP_DIR / ".write_test"
        test_file.touch()
        test_file.unlink()
    except OSError as e:
        raise TTSConfigurationError(
            f"Cannot access or write to TTS_TEMP_DIR ({TTS_TEMP_DIR}): {e}"
        ) from e


def _cleanup_orphan_files() -> None:
    """Delete temporary TTS files older than TTS_TEMP_MAX_AGE_SECONDS."""
    now = time.time()
    try:
        for file_path in TTS_TEMP_DIR.glob("tts_*.mp3"):
            if now - file_path.stat().st_mtime > TTS_TEMP_MAX_AGE_SECONDS:
                try:
                    file_path.unlink()
                except OSError:
                    # Ignore errors deleting individual orphaned files
                    pass
    except OSError:
        # Ignore errors during directory traversal
        pass


# Startup initialization runs lazily on first generate_tts() call so import
# of this module does not crash when GOOGLE_APPLICATION_CREDENTIALS or the
# filesystem paths / required voice settings are missing in development.
_TTS_INITIALIZED = False


def _init_tts_once() -> None:
    """Run TTS configuration validation and orphan cleanup exactly once."""
    global _TTS_INITIALIZED
    if _TTS_INITIALIZED:
        return
    _validate_and_init_config()
    _cleanup_orphan_files()
    _TTS_INITIALIZED = True


_tts_client = None


def _get_tts_client():
    """Lazily initialize Google Cloud TextToSpeech client."""
    global _tts_client
    if _tts_client is None:
        _ensure_google_tts_available()
        try:
            _tts_client = texttospeech.TextToSpeechClient()
        except Exception as exc:
            raise TTSConfigurationError(
                f"Failed to initialize Google Cloud TTS client (check GOOGLE_APPLICATION_CREDENTIALS): {exc}"
            ) from exc
    return _tts_client


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

async def generate_tts(
    text: str,
    locale: str,
) -> str:
    """
    Generate an MP3 audio file from localized advisory text using Google Cloud TTS.

    Args:
        text: The fully localized advisory text to synthesize.
        locale: The target locale ("en", "hi", or "mr").

    Returns:
        str: The absolute path to the generated temporary `.mp3` file.

    Raises:
        InvalidTTSInputError: If text is not a non-empty string.
        UnsupportedLocaleError: If locale is not "en", "hi", or "mr".
        TTSInputTooLongError: If the UTF-8 encoded text exceeds TTS_MAX_INPUT_BYTES.
        TTSProviderError: If the Google Cloud TTS API fails.
        TTSAudioWriteError: If writing the audio bytes to disk fails.
    """
    # 0. One-time TTS init (config validation + orphan cleanup).
    #    Run lazily so import of this module never crashes the application.
    _init_tts_once()

    # 1. Validate text
    if not isinstance(text, str) or not text.strip():
        raise InvalidTTSInputError("TTS input text must be a non-empty string.")

    # 2. Validate locale
    if locale not in LOCALE_TO_LANGUAGE:
        raise UnsupportedLocaleError(
            f"Unsupported locale: {locale!r}. Must be one of {list(LOCALE_TO_LANGUAGE.keys())}."
        )

    # 3. Validate byte length (UTF-8)
    text_bytes = text.encode("utf-8")
    if len(text_bytes) > TTS_MAX_INPUT_BYTES:
        raise TTSInputTooLongError(
            f"TTS input exceeds the {TTS_MAX_INPUT_BYTES}-byte UTF-8 limit "
            f"(actual length: {len(text_bytes)} bytes). Content will not be truncated."
        )

    # 4. Resolve language code and voice name
    language_code = LOCALE_TO_LANGUAGE[locale]
    voice_name = LOCALE_TO_VOICE[locale]

    # 5. Execute Google TTS SDK call in a background thread
    try:
        response = await asyncio.to_thread(
            _synthesize_speech,
            text=text,
            language_code=language_code,
            voice_name=voice_name,
        )
    except GoogleAPIError as e:
        raise TTSProviderError(
            f"Google Cloud TTS API rejected the request: {e}"
        ) from e
    except Exception as e:
        raise TTSProviderError(
            f"Network or provider failure during TTS synthesis: {type(e).__name__}"
        ) from e

    # 6. Generate unique temporary filename
    filename = f"tts_{uuid.uuid4().hex}.mp3"
    file_path = TTS_TEMP_DIR / filename

    # 7. Write audio bytes to file
    try:
        with open(file_path, "wb") as f:
            f.write(response.audio_content)
        
        # Verify file exists and is non-zero size
        if not file_path.exists() or file_path.stat().st_size == 0:
            raise TTSAudioWriteError("Generated audio file is empty or missing.")
            
    except OSError as e:
        # Clean up any partially written file
        try:
            if file_path.exists():
                file_path.unlink()
        except OSError:
            pass
        raise TTSAudioWriteError(
            f"Failed to write TTS audio to {file_path}: {e}"
        ) from e

    # 8. Return absolute path
    return str(file_path.absolute())


def _synthesize_speech(text: str, language_code: str, voice_name: str) -> Any:
    """
    Synchronous wrapper for Google Cloud TTS synthesis.
    Executed via asyncio.to_thread to avoid blocking the event loop.
    """
    synthesis_input = texttospeech.SynthesisInput(text=text)
    
    voice = texttospeech.VoiceSelectionParams(
        language_code=language_code,
        name=voice_name,
    )
    
    audio_config = texttospeech.AudioConfig(
        audio_encoding=texttospeech.AudioEncoding.MP3
    )
    
    client = _get_tts_client()
    return client.synthesize_speech(
        input=synthesis_input,
        voice=voice,
        audio_config=audio_config,
    )