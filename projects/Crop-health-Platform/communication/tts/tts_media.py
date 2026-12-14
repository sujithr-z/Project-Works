# communication/tts/tts_media.py

"""
Temporary authenticated-by-token media-serving component for TTS artifacts.

This module owns:
1. Registering a generated local audio file.
2. Generating an unguessable access token.
3. Maintaining token -> file metadata in memory.
4. Exposing a lookup helper for the FastAPI route adapter.
5. Expiring and cleaning stale registrations/files.

It does NOT:
- Generate speech, create Twilio calls, or construct advisories.
- Access PostgreSQL, PostGIS, or write notifications.
- Expose FastAPI routers or HTTP logic directly.
"""

import mimetypes
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

from backend.config.settings import settings


# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------

class MediaError(Exception):
    """Base exception for temporary TTS media errors."""
    pass


class InvalidMediaPathError(MediaError, ValueError):
    """The supplied file path is invalid, missing, or outside the allowed directory."""
    pass


class MediaRegistrationError(MediaError):
    """The media artifact could not be registered."""
    pass


class InvalidMediaTTLError(MediaError, ValueError):
    """The requested TTL is invalid."""
    pass


# ---------------------------------------------------------------------------
# Internal State & Configuration
# ---------------------------------------------------------------------------

class MediaRegistration:
    def __init__(self, local_path: Path, expires_at: datetime):
        self.local_path = local_path
        self.expires_at = expires_at


_MEDIA_REGISTRY: dict[str, MediaRegistration] = {}

TTS_TEMP_DIR = Path(getattr(settings, "TTS_TEMP_DIR", "/tmp/crop-health-tts")).resolve()
BACKEND_PUBLIC_HOST = getattr(settings, "BACKEND_PUBLIC_HOST", "https://localhost").rstrip("/")
MAX_MEDIA_AGE_SECONDS = getattr(settings, "MAX_MEDIA_AGE_SECONDS", 3600)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def register_media(local_path: str, ttl_seconds: int = 3600) -> str:
    """
    Register a local audio file for temporary HTTPS access.

    Args:
        local_path: Absolute filesystem path to the generated MP3.
        ttl_seconds: Time-to-live in seconds (default 3600).

    Returns:
        Fully qualified HTTPS URL to the media endpoint.

    Raises:
        InvalidMediaTTLError: If ttl_seconds is not a positive integer.
        InvalidMediaPathError: If the file is missing, not a regular file, 
                               outside TTS_TEMP_DIR, or not audio/mpeg.
    """
    if not isinstance(ttl_seconds, int) or ttl_seconds <= 0:
        raise InvalidMediaTTLError("ttl_seconds must be a positive integer.")

    path = Path(local_path).resolve()

    if not path.exists():
        raise InvalidMediaPathError(f"File does not exist: {local_path}")
    if not path.is_file():
        raise InvalidMediaPathError(f"Path is not a regular file: {local_path}")

    # Prevent directory traversal: ensure file is strictly inside TTS_TEMP_DIR
    try:
        path.relative_to(TTS_TEMP_DIR)
    except ValueError:
        raise InvalidMediaPathError(f"File must be inside {TTS_TEMP_DIR}: {local_path}")

    # Validate MIME type
    mime_type, _ = mimetypes.guess_type(str(path))
    if mime_type != "audio/mpeg":
        raise InvalidMediaPathError(f"File must be audio/mpeg, got: {mime_type}")

    # Generate secure token and register
    token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(seconds=ttl_seconds)
    _MEDIA_REGISTRY[token] = MediaRegistration(local_path=path, expires_at=expires_at)

    return f"{BACKEND_PUBLIC_HOST}/api/v1/internal/tts-media/{token}"


def get_media_path(token: str) -> Optional[str]:
    """
    Lookup helper for the route adapter.
    
    Checks if the token exists, is not expired, and the file still exists.
    If expired or missing, removes the registry entry and returns None.

    Args:
        token: The cryptographically random media token.

    Returns:
        Absolute local path as a string if valid, otherwise None.
    """
    reg = _MEDIA_REGISTRY.get(token)
    if reg is None:
        return None

    now = datetime.now(timezone.utc)
    if now >= reg.expires_at:
        del _MEDIA_REGISTRY[token]
        return None

    if not reg.local_path.exists():
        del _MEDIA_REGISTRY[token]
        return None

    return str(reg.local_path)


def cleanup_stale_media() -> None:
    """
    Synchronous sweep of TTS_TEMP_DIR to delete orphaned files older than 
    MAX_MEDIA_AGE_SECONDS and remove their corresponding registry entries.
    Continues on individual failures; never crashes startup.
    """
    now = datetime.now(timezone.utc)

    # 1. Clean expired registry entries
    expired_tokens = [
        token for token, reg in _MEDIA_REGISTRY.items()
        if now >= reg.expires_at
    ]
    for token in expired_tokens:
        del _MEDIA_REGISTRY[token]

    # 2. Clean orphaned files on disk
    try:
        for file_path in TTS_TEMP_DIR.glob("*.mp3"):
            if file_path.is_file():
                mtime = datetime.fromtimestamp(file_path.stat().st_mtime, tz=timezone.utc)
                if (now - mtime).total_seconds() > MAX_MEDIA_AGE_SECONDS:
                    try:
                        file_path.unlink()
                    except OSError:
                        # Log and continue; do not crash startup
                        pass
    except OSError:
        # Log and continue if directory traversal fails
        pass