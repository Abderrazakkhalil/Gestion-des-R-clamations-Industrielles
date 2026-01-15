"""
Submission Schemas - Pydantic V2 Models for /submit endpoint
"""

from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class SubmissionMetadata(BaseModel):
    """Metadata for a claim submission."""
    
    model_config = ConfigDict(strict=True)
    
    description: str = Field(
        ...,
        min_length=1,
        max_length=5000,
        description="Text description of the claim"
    )
    timestamp: str = Field(
        ...,
        description="ISO format timestamp of submission"
    )
    predicted_category: Optional[str] = Field(
        default=None,
        description="Category predicted by the model"
    )
    predicted_confidence: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Confidence of the prediction"
    )


class YoloAnnotation(BaseModel):
    """YOLO format bounding box annotation."""
    
    model_config = ConfigDict(
        strict=True,
        json_schema_extra={
            "example": {
                "class_id": 1,
                "x_center": 0.456789,
                "y_center": 0.334567,
                "width": 0.123456,
                "height": 0.198765
            }
        }
    )
    
    class_id: int = Field(
        ...,
        ge=0,
        description="YOLO class ID"
    )
    x_center: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Normalized X center coordinate"
    )
    y_center: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Normalized Y center coordinate"
    )
    width: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Normalized width"
    )
    height: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Normalized height"
    )
    
    def to_yolo_string(self) -> str:
        """Convert to YOLO format string: class_id x_center y_center width height"""
        return f"{self.class_id} {self.x_center:.6f} {self.y_center:.6f} {self.width:.6f} {self.height:.6f}"


class SubmissionResponse(BaseModel):
    """Response model for successful submission."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "status": "created",
                "message": "Claim submitted successfully",
                "submission_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
                "image_path": "raw_images/a1b2c3d4-e5f6-7890-abcd-ef1234567890.jpg",
                "label_path": "yolo_labels/a1b2c3d4-e5f6-7890-abcd-ef1234567890.txt"
            }
        }
    )
    
    status: str = Field(
        default="created",
        description="Status of the submission"
    )
    message: str = Field(
        ...,
        description="Human-readable message"
    )
    submission_id: str = Field(
        ...,
        description="Unique identifier for the submission"
    )
    image_path: str = Field(
        ...,
        description="Relative path to saved image"
    )
    label_path: str = Field(
        ...,
        description="Relative path to saved YOLO label"
    )
