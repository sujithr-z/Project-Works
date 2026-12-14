# backend/api/routes/tts_media.py

"""
FastAPI route adapter for serving temporary TTS media artifacts.
"""

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import FileResponse

from communication.tts.tts_media import get_media_path

router = APIRouter(prefix="/api/v1/internal")


@router.get("/tts-media/{token}")
async def serve_tts_media(token: str):
    """
    Serve a registered TTS media file.
    
    Returns 404 for missing, expired, or deleted files without distinction 
    to prevent information leakage.
    """
    local_path = get_media_path(token)
    
    if local_path is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Media not found or expired"
        )
        
    return FileResponse(
        path=local_path,
        media_type="audio/mpeg",
        filename=f"tts_{token}.mp3"
    )