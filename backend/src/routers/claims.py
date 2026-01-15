"""
Claims Router - Recent Claims List Endpoint
Handles GET /claims to retrieve recent submissions.
"""

import json
import logging
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Query
from pydantic import BaseModel

from ..core.config import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/claims", tags=["Claims"])


class RecentClaim(BaseModel):
    """Model for a recent claim entry."""
    submission_id: str
    description: str
    predicted_category: Optional[str] = None
    image_path: str
    label_path: str
    timestamp: str


def parse_metadata_from_files(submission_id: str, label_path: Path) -> Optional[RecentClaim]:
    """
    Parse metadata for a claim from its label file.
    In a production system, this would come from a database.
    For now, we reconstruct from file system.
    """
    try:
        # Read YOLO label to confirm it exists
        if not label_path.exists():
            return None
        
        yolo_content = label_path.read_text(encoding='utf-8').strip()
        
        # Find corresponding image
        images_path = settings.raw_images_full_path
        image_file = None
        for ext in ['.jpg', '.jpeg', '.png', '.webp']:
            potential_path = images_path / f"{submission_id}{ext}"
            if potential_path.exists():
                image_file = potential_path
                break
        
        if not image_file:
            return None
        
        # Get file modification time as timestamp
        timestamp = label_path.stat().st_mtime
        from datetime import datetime
        timestamp_str = datetime.fromtimestamp(timestamp).isoformat()
        
        # Try to read metadata if stored alongside
        metadata_path = label_path.with_suffix('.json')
        description = "Description non disponible"
        predicted_category = None
        
        if metadata_path.exists():
            try:
                with open(metadata_path, 'r', encoding='utf-8') as f:
                    metadata = json.load(f)
                    description = metadata.get('description', description)
                    predicted_category = metadata.get('predicted_category')
                    timestamp_str = metadata.get('timestamp', timestamp_str)
            except Exception:
                pass
        
        return RecentClaim(
            submission_id=submission_id,
            description=description,
            predicted_category=predicted_category,
            image_path=f"raw_images/{image_file.name}",
            label_path=f"yolo_labels/{label_path.name}",
            timestamp=timestamp_str
        )
    except Exception as e:
        logger.error(f"Error parsing claim {submission_id}: {e}")
        return None


@router.get(
    "",
    response_model=List[RecentClaim],
    summary="Get recent claims",
    description="Retrieve the most recent claims submitted to the system."
)
async def get_recent_claims(
    limit: int = Query(default=5, ge=1, le=500, description="Number of claims to return (max 500)")
) -> List[RecentClaim]:
    """
    Get the most recent claims from the data lake.
    Returns claims sorted by timestamp (most recent first).
    """
    claims: List[RecentClaim] = []
    labels_path = settings.yolo_labels_full_path
    
    if not labels_path.exists():
        logger.warning(f"Labels path does not exist: {labels_path}")
        return []
    
    # Get all .txt files sorted by modification time (most recent first)
    label_files = sorted(
        labels_path.glob("*.txt"),
        key=lambda p: p.stat().st_mtime,
        reverse=True
    )
    
    for label_path in label_files[:limit * 2]:  # Get extra in case some fail
        submission_id = label_path.stem
        claim = parse_metadata_from_files(submission_id, label_path)
        if claim:
            claims.append(claim)
        
        if len(claims) >= limit:
            break
    
    logger.info(f"Returning {len(claims)} recent claims")
    return claims
