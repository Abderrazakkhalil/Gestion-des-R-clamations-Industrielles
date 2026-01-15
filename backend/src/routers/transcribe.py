"""
Transcribe Router - Audio Transcription Endpoint
Handles POST /transcribe for ASR functionality.
"""

import logging
from typing import Annotated

from fastapi import APIRouter, File, HTTPException, UploadFile, status
from pydantic import BaseModel

from ..services.asr_service import transcribe_audio_async

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Transcription"])


class TranscriptionResponse(BaseModel):
    """Response model for audio transcription."""
    text: str
    duration: float | None = None
    language: str | None = None


@router.post(
    "/transcribe",
    response_model=TranscriptionResponse,
    summary="Transcribe audio to text",
    description="""
    Transcribe an audio file to text using Faster-Whisper ASR.
    
    Supported formats:
    - audio/webm
    - audio/wav
    - audio/mpeg (mp3)
    - audio/ogg
    
    Returns the transcribed text, duration, and detected language.
    """
)
async def transcribe_audio(
    audio: Annotated[UploadFile, File(description="Audio file to transcribe")]
) -> TranscriptionResponse:
    """
    Transcribe audio file to text.
    Uses Faster-Whisper model running in thread pool.
    """
    # Validate content type
    valid_types = ["audio/webm", "audio/wav", "audio/mpeg", "audio/ogg", "audio/mp4", "audio/x-wav"]
    
    if audio.content_type and not any(t in audio.content_type for t in ["audio", "webm", "wav", "mpeg", "ogg"]):
        logger.warning(f"Unexpected content type: {audio.content_type}")
    
    # Read audio data
    try:
        audio_data = await audio.read()
    except Exception as e:
        logger.error(f"Failed to read audio file: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to read audio file."
        )
    
    if len(audio_data) < 1000:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Audio file too small. Please record a longer message."
        )
    
    # Transcribe
    try:
        result = await transcribe_audio_async(audio_data, language="fr")
        
        return TranscriptionResponse(
            text=result["text"],
            duration=result.get("duration"),
            language=result.get("language")
        )
        
    except RuntimeError as e:
        logger.error(f"ASR service error: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="ASR service not available. Please install faster-whisper."
        )
    except Exception as e:
        logger.exception(f"Transcription error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Transcription failed. Please try again."
        )
