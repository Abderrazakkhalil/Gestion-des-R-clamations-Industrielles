"""
ASR Service - Automatic Speech Recognition
Uses Faster-Whisper for audio transcription with Singleton pattern.
"""

import io
import logging
import tempfile
from pathlib import Path
from typing import Optional, Tuple

logger = logging.getLogger(__name__)

# Singleton instance
_asr_manager: Optional["ASRManager"] = None


class ASRManager:
    """
    Singleton ASR Manager for Faster-Whisper model.
    
    Implements the Singleton pattern to ensure the model is loaded
    only once into memory during application lifecycle.
    """
    
    _instance: Optional["ASRManager"] = None
    _initialized: bool = False
    
    def __new__(cls) -> "ASRManager":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self) -> None:
        # Prevent re-initialization
        if ASRManager._initialized:
            return
        
        self.model = None
        self.model_size: str = "base"  # Options: tiny, base, small, medium, large
        self.device: str = "cpu"
        self.compute_type: str = "int8"
        self._is_loaded: bool = False
        
        ASRManager._initialized = True
    
    def load_model(self) -> None:
        """
        Load the Faster-Whisper model.
        Should be called once during application startup.
        """
        try:
            from faster_whisper import WhisperModel
            import torch
            
            # Determine device
            if torch.cuda.is_available():
                self.device = "cuda"
                self.compute_type = "float16"
                logger.info("CUDA available - using GPU for ASR")
            else:
                self.device = "cpu"
                self.compute_type = "int8"
                logger.info("CUDA not available - using CPU for ASR")
            
            logger.info(f"Loading Faster-Whisper model: {self.model_size}")
            
            self.model = WhisperModel(
                self.model_size,
                device=self.device,
                compute_type=self.compute_type
            )
            
            self._is_loaded = True
            logger.info("ASR model loaded successfully")
            
        except ImportError as e:
            logger.warning(f"Faster-Whisper not available: {e}")
            logger.warning("ASR functionality will be disabled")
            self._is_loaded = False
        except Exception as e:
            logger.error(f"Failed to load ASR model: {e}")
            self._is_loaded = False
    
    def unload_model(self) -> None:
        """Unload the model from memory."""
        if self.model is not None:
            del self.model
            self.model = None
        self._is_loaded = False
        logger.info("ASR model unloaded")
    
    @property
    def is_loaded(self) -> bool:
        """Check if model is currently loaded."""
        return self._is_loaded and self.model is not None
    
    def transcribe(
        self,
        audio_data: bytes,
        language: str = "fr"
    ) -> Tuple[str, Optional[float], Optional[str]]:
        """
        Transcribe audio data to text.
        
        Args:
            audio_data: Raw audio bytes (WAV or WebM)
            language: Language code (default: French)
            
        Returns:
            Tuple of (transcribed_text, duration, detected_language)
        """
        if not self.is_loaded:
            raise RuntimeError("ASR model not loaded")
        
        # Write audio to temporary file
        # Faster-Whisper requires a file path
        with tempfile.NamedTemporaryFile(suffix=".webm", delete=False) as tmp_file:
            tmp_file.write(audio_data)
            tmp_path = tmp_file.name
        
        try:
            segments, info = self.model.transcribe(
                tmp_path,
                language=language,
                beam_size=5,
                vad_filter=False  # Disable VAD filter to avoid filtering out valid audio
            )
            
            # Collect all segments
            text_parts = []
            for segment in segments:
                text_parts.append(segment.text.strip())
            
            full_text = " ".join(text_parts)
            duration = info.duration if hasattr(info, 'duration') else None
            detected_lang = info.language if hasattr(info, 'language') else language
            
            logger.info(f"Transcription complete: {len(full_text)} chars, {duration:.1f}s" if duration else f"Transcription complete: {len(full_text)} chars")
            
            return full_text, duration, detected_lang
            
        finally:
            # Clean up temp file
            try:
                Path(tmp_path).unlink()
            except Exception:
                pass


def get_asr_manager() -> ASRManager:
    """
    Get or create the ASR manager singleton.
    """
    global _asr_manager
    if _asr_manager is None:
        _asr_manager = ASRManager()
    return _asr_manager


async def transcribe_audio_async(audio_data: bytes, language: str = "fr") -> dict:
    """
    Async wrapper for transcription.
    Runs in thread pool since Whisper is CPU-bound.
    """
    from fastapi.concurrency import run_in_threadpool
    
    manager = get_asr_manager()
    
    if not manager.is_loaded:
        # Try to load on first use
        manager.load_model()
    
    if not manager.is_loaded:
        raise RuntimeError("ASR service not available. Please install faster-whisper.")
    
    text, duration, detected_lang = await run_in_threadpool(
        manager.transcribe,
        audio_data,
        language
    )
    
    return {
        "text": text,
        "duration": duration,
        "language": detected_lang
    }
