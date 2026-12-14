# backend/api/routes/media.py

"""
FastAPI route adapter for serving persistent media artifacts (observation images and thumbnails).

This module securely serves files from the configured MEDIA_ROOT directory using
the observation_id-based storage layout:
    MEDIA_ROOT/observations/<observation_id>/original.jpg
    MEDIA_ROOT/thumbnails/<observation_id>/thumbnail.jpg

It strictly validates observation_id as a UUID and verifies the resolved path
stays within MEDIA_ROOT to prevent directory traversal attacks. Possession of
the unguessable UUID-based URL is the sole authorization mechanism.
"""

import os
from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import FileResponse

from backend.config.settings import settings

router = APIRouter(prefix="/media")

# Resolve MEDIA_ROOT once at module load time for consistent path checks
_MEDIA_ROOT = Path(getattr(settings, "MEDIA_ROOT", "/data/crop-health/media")).resolve()


def _get_secure_file_path(observation_id: UUID, subdir: str, filename: str) -> Path:
    """
    Resolve the absolute path for a media artifact and verify it stays within MEDIA_ROOT.

    Args:
        observation_id: Validated UUID identifying the observation.
        subdir: Either "observations" or "thumbnails".
        filename: Literal filename (e.g., "original.jpg" or "thumbnail.jpg").

    Raises:
        HTTPException(404): If the path escapes MEDIA_ROOT or the file does not exist.
    """
    # Construct path: MEDIA_ROOT / subdir / observation_id / filename
    target_path = (_MEDIA_ROOT / subdir / str(observation_id) / filename).resolve()

    # Defense-in-depth: verify the resolved path stays within MEDIA_ROOT
    try:
        is_safe = target_path.is_relative_to(_MEDIA_ROOT)
    except AttributeError:
        # Fallback for Python < 3.9
        is_safe = (
            str(target_path).startswith(str(_MEDIA_ROOT) + os.sep)
            or str(target_path) == str(_MEDIA_ROOT)
        )

    if not is_safe:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Media not found",
        )

    # Verify the file actually exists and is a regular file
    if not target_path.exists() or not target_path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Media not found",
        )

    return target_path


@router.get("/observations/{observation_id}/original.jpg")
async def serve_observation_image(observation_id: UUID):
    """
    Serve the original, high-resolution observation image.

    The observation_id is automatically validated as a UUID by FastAPI's path parameter typing.
    """
    file_path = _get_secure_file_path(observation_id, "observations", "original.jpg")

    return FileResponse(
        path=file_path,
        media_type="image/jpeg",
        filename=f"observation_{observation_id}.jpg",
    )


@router.get("/thumbnails/{observation_id}/thumbnail.jpg")
async def serve_thumbnail_image(observation_id: UUID):
    """
    Serve the resized, 640x640 max thumbnail of the observation image.

    The observation_id is automatically validated as a UUID by FastAPI's path parameter typing.
    """
    file_path = _get_secure_file_path(observation_id, "thumbnails", "thumbnail.jpg")

    return FileResponse(
        path=file_path,
        media_type="image/jpeg",
        filename=f"thumbnail_{observation_id}.jpg",
    )