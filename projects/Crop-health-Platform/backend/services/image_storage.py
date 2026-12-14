# backend/services/image_storage.py

"""
Image persistence abstraction for the Crop Health Surveillance Platform.

This module handles the validation, storage, and deletion of observation images
and their corresponding thumbnails on the local filesystem. It ensures atomic
writes and protects against path traversal attacks.

Storage structure:
    MEDIA_ROOT/
    ├── observations/
    │   └── <observation_id>/
    │       └── original.jpg
    └── thumbnails/
        └── <observation_id>/
            └── thumbnail.jpg

It does NOT:
- Store image binaries in the database.
- Implement TTL or automatic cleanup (these are persistent artifacts).
- Serve HTTP requests (handled by backend/api/routes/media.py).
"""

import io
import os
from pathlib import Path
from urllib.parse import urlparse

from PIL import Image

from backend.config.settings import settings


# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------

class ImageStorageError(Exception):
    """Base class for image-storage failures."""
    pass


class InvalidImageError(ImageStorageError, ValueError):
    """Input bytes are empty, not a supported format, or corrupt."""
    pass


class ImageTooLargeError(ImageStorageError, ValueError):
    """Image exceeds the configured MAX_IMAGE_BYTES limit."""
    pass


class ImageStorageWriteError(ImageStorageError, RuntimeError):
    """Filesystem operation (write or delete) failed."""
    pass


class ImageNotFoundError(ImageStorageError, FileNotFoundError):
    """Requested stored artifact does not exist."""
    pass


class InvalidImagePathError(ImageStorageError, ValueError):
    """Resolved path is outside the configured MEDIA_ROOT (path traversal)."""
    pass


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

# Fallback to sensible defaults if not yet explicitly defined in settings.py
MEDIA_ROOT = Path(getattr(settings, "MEDIA_ROOT", "/data/crop-health/media")).resolve()
MEDIA_BASE_URL = getattr(settings, "MEDIA_BASE_URL", "https://api.example.com").rstrip("/")
MAX_IMAGE_BYTES = getattr(settings, "MAX_IMAGE_BYTES", 10_485_760)  # 10 MiB

SUPPORTED_FORMATS = {"JPEG", "PNG", "WEBP"}


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def store_image(
    image_bytes: bytes,
    *,
    observation_id: str,
) -> dict:
    """
    Validate, persist original image, generate/persist thumbnail,
    and return public media URLs.

    Storage layout:
        observations/<observation_id>/original.jpg
        thumbnails/<observation_id>/thumbnail.jpg

    Args:
        image_bytes: Raw image bytes uploaded by the client.
        observation_id: UUID string identifying the observation. Used to structure
                        the storage path so image artifacts are grouped per observation.

    Returns:
        dict: {"image_url": str, "thumbnail_url": str}

    Raises:
        InvalidImageError: If bytes are empty, unsupported, or corrupt.
        ImageTooLargeError: If bytes exceed MAX_IMAGE_BYTES.
        ImageStorageWriteError: If filesystem operations fail.
        ValueError: If observation_id is missing or invalid.
    """
    if not observation_id or not observation_id.strip():
        raise ValueError("observation_id is required for image storage.")

    if not image_bytes:
        raise InvalidImageError("Image bytes cannot be empty.")

    if len(image_bytes) > MAX_IMAGE_BYTES:
        raise ImageTooLargeError(
            f"Image size {len(image_bytes)} bytes exceeds limit of {MAX_IMAGE_BYTES} bytes."
        )

    # 1. Validate and decode image using Pillow
    try:
        with Image.open(io.BytesIO(image_bytes)) as img:
            img.load()  # Force decode to catch corruption early
            if img.format not in SUPPORTED_FORMATS:
                raise InvalidImageError(
                    f"Unsupported image format: {img.format}. Allowed: {SUPPORTED_FORMATS}"
                )

            # Convert to RGB to ensure consistent, error-free JPEG saving
            # (handles RGBA/P modes from PNG/WEBP)
            if img.mode in ("RGBA", "P", "LA"):
                img = img.convert("RGB")

            # Keep a copy for thumbnail generation
            img_for_thumb = img.copy()
    except InvalidImageError:
        raise
    except Exception as e:
        raise InvalidImageError(f"Invalid or corrupt image data: {e}") from e

    # 2. Construct paths using observation_id as directory name
    orig_dir = MEDIA_ROOT / "observations" / observation_id
    thumb_dir = MEDIA_ROOT / "thumbnails" / observation_id
    orig_path = orig_dir / "original.jpg"
    thumb_path = thumb_dir / "thumbnail.jpg"

    # 3. Ensure directories exist
    try:
        orig_dir.mkdir(parents=True, exist_ok=True)
        thumb_dir.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        raise ImageStorageWriteError(f"Failed to create media directories: {e}") from e

    # 4. Atomic write: original + thumbnail
    orig_written = False
    thumb_written = False

    try:
        # Write original
        img.save(orig_path, format="JPEG", quality=90)
        orig_written = True

        # Generate and write thumbnail (max 640x640, aspect ratio preserved)
        img_for_thumb.thumbnail((640, 640), Image.Resampling.LANCZOS)
        img_for_thumb.save(thumb_path, format="JPEG", quality=85)
        thumb_written = True

    except Exception as e:
        # Rollback: delete whatever was successfully written
        if orig_written and orig_path.exists():
            orig_path.unlink(missing_ok=True)
            # Try to remove the empty directory
            try:
                orig_dir.rmdir()
            except OSError:
                pass
        if thumb_written and thumb_path.exists():
            thumb_path.unlink(missing_ok=True)
            try:
                thumb_dir.rmdir()
            except OSError:
                pass

        raise ImageStorageWriteError(f"Failed to store image artifacts: {e}") from e

    # 5. Construct and return public URLs
    #    URLs point to the media route which serves files from MEDIA_ROOT
    return {
        "image_url": f"{MEDIA_BASE_URL}/media/observations/{observation_id}/original.jpg",
        "thumbnail_url": f"{MEDIA_BASE_URL}/media/thumbnails/{observation_id}/thumbnail.jpg",
    }


def delete_image(image_url: str, thumbnail_url: str | None = None) -> None:
    """
    Resolve URLs back to filesystem paths and delete the artifacts.
    Includes strict path traversal protection.

    Args:
        image_url: Public URL of the original image.
        thumbnail_url: Public URL of the thumbnail (optional).

    Raises:
        InvalidImagePathError: If URL resolution escapes MEDIA_ROOT.
        ImageStorageWriteError: If filesystem deletion fails.
    """
    media_root = MEDIA_ROOT.resolve()

    def _delete_from_url(url: str, subdir: str) -> None:
        if not url:
            return

        # Extract the observation_id directory and filename from URL path
        # Expected format: /media/<subdir>/<observation_id>/<filename>
        parsed = urlparse(url)
        path_parts = Path(parsed.path).parts

        # Find the subdir in the path and extract observation_id + filename
        try:
            subdir_idx = path_parts.index(subdir)
            observation_id = path_parts[subdir_idx + 1]
            filename = path_parts[subdir_idx + 2]
        except (ValueError, IndexError):
            raise InvalidImagePathError(
                f"Could not parse observation_id and filename from URL: {url}"
            )

        # Validate observation_id format (UUID-like, no path traversal)
        if not observation_id or ".." in observation_id or "/" in observation_id:
            raise InvalidImagePathError(
                f"Invalid observation_id in URL path: {observation_id}"
            )

        # Validate filename (no path traversal)
        if not filename or ".." in filename or "/" in filename:
            raise InvalidImagePathError(
                f"Invalid filename in URL path: {filename}"
            )

        # Resolve and verify path stays within MEDIA_ROOT
        target_path = (media_root / subdir / observation_id / filename).resolve()

        try:
            is_safe = target_path.is_relative_to(media_root)
        except AttributeError:
            # Fallback for Python < 3.9
            is_safe = (
                str(target_path).startswith(str(media_root) + os.sep)
                or str(target_path) == str(media_root)
            )

        if not is_safe:
            raise InvalidImagePathError(
                f"Path traversal detected or invalid path resolution: {target_path}"
            )

        if target_path.exists():
            try:
                target_path.unlink()
                # Try to remove the empty observation_id directory
                try:
                    target_path.parent.rmdir()
                except OSError:
                    pass  # Directory not empty or other issue, ignore
            except OSError as e:
                raise ImageStorageWriteError(f"Failed to delete {target_path}: {e}") from e

    _delete_from_url(image_url, "observations")
    _delete_from_url(thumbnail_url, "thumbnails")