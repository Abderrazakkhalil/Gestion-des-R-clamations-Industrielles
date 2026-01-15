"""
Storage Service - Asynchronous File I/O Operations
Handles saving images and YOLO annotations to the data lake.
"""

import json
import logging
import uuid
from pathlib import Path
from typing import Dict, Any, Optional, Tuple

import aiofiles

from ..core.config import settings
from ..schemas.submission import YoloAnnotation

logger = logging.getLogger(__name__)


class StorageService:
    """
    Service for async file storage operations.
    Uses aiofiles for non-blocking I/O.
    """
    
    def __init__(self) -> None:
        self.raw_images_path = settings.raw_images_full_path
        self.yolo_labels_path = settings.yolo_labels_full_path
        
        # Ensure directories exist
        self._ensure_directories()
    
    def _ensure_directories(self) -> None:
        """Create storage directories if they don't exist."""
        self.raw_images_path.mkdir(parents=True, exist_ok=True)
        self.yolo_labels_path.mkdir(parents=True, exist_ok=True)
        logger.info(f"Storage directories verified: {self.raw_images_path}, {self.yolo_labels_path}")
    
    def _generate_submission_id(self) -> str:
        """Generate a unique submission ID."""
        return str(uuid.uuid4())
    
    def _get_file_extension(self, filename: str) -> str:
        """Extract file extension from filename."""
        return Path(filename).suffix.lower() or ".jpg"
    
    async def save_image(
        self,
        image_data: bytes,
        original_filename: str,
        submission_id: str
    ) -> Path:
        """
        Asynchronously save an image to the data lake.
        
        Args:
            image_data: Raw image bytes
            original_filename: Original filename for extension detection
            submission_id: Unique ID for this submission
            
        Returns:
            Path to the saved image file
        """
        extension = self._get_file_extension(original_filename)
        image_filename = f"{submission_id}{extension}"
        image_path = self.raw_images_path / image_filename
        
        async with aiofiles.open(image_path, "wb") as f:
            await f.write(image_data)
        
        logger.info(f"Image saved: {image_path}")
        return image_path
    
    async def save_yolo_label(
        self,
        annotation: YoloAnnotation,
        submission_id: str
    ) -> Path:
        """
        Asynchronously save a YOLO annotation to the data lake.
        
        Args:
            annotation: YOLO format annotation
            submission_id: Unique ID for this submission
            
        Returns:
            Path to the saved label file
        """
        label_filename = f"{submission_id}.txt"
        label_path = self.yolo_labels_path / label_filename
        
        yolo_string = annotation.to_yolo_string()
        
        async with aiofiles.open(label_path, "w", encoding="utf-8") as f:
            await f.write(yolo_string + "\n")
        
        logger.info(f"YOLO label saved: {label_path}")
        return label_path
    
    async def save_submission(
        self,
        image_data: bytes,
        original_filename: str,
        annotation: YoloAnnotation,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Tuple[str, Path, Path]:
        """
        Save both image and annotation for a submission.
        
        Args:
            image_data: Raw image bytes
            original_filename: Original filename
            annotation: YOLO format annotation
            metadata: Optional metadata to save alongside
            
        Returns:
            Tuple of (submission_id, image_path, label_path)
        """
        submission_id = self._generate_submission_id()
        
        # Save both files asynchronously
        image_path = await self.save_image(image_data, original_filename, submission_id)
        label_path = await self.save_yolo_label(annotation, submission_id)
        
        # Save metadata if provided
        if metadata:
            await self.save_metadata(metadata, submission_id)
        
        return submission_id, image_path, label_path
    
    async def save_metadata(
        self,
        metadata: Dict[str, Any],
        submission_id: str
    ) -> Path:
        """
        Asynchronously save metadata as JSON alongside the label.
        
        Args:
            metadata: Dictionary of metadata
            submission_id: Unique ID for this submission
            
        Returns:
            Path to the saved metadata file
        """
        metadata_filename = f"{submission_id}.json"
        metadata_path = self.yolo_labels_path / metadata_filename
        
        async with aiofiles.open(metadata_path, "w", encoding="utf-8") as f:
            await f.write(json.dumps(metadata, ensure_ascii=False, indent=2))
        
        logger.info(f"Metadata saved: {metadata_path}")
        return metadata_path
        
        return submission_id, image_path, label_path


# Singleton instance
_storage_service: StorageService | None = None


def get_storage_service() -> StorageService:
    """Get or create the storage service singleton."""
    global _storage_service
    if _storage_service is None:
        _storage_service = StorageService()
    return _storage_service
