"""
Prediction Schemas - Pydantic V2 Models for /predict endpoint
"""

from typing import Dict, Optional
from pydantic import BaseModel, Field, ConfigDict


class PredictionRequest(BaseModel):
    """Request model for text classification prediction."""
    
    model_config = ConfigDict(
        strict=True,
        json_schema_extra={
            "example": {
                "text": "La machine de production ligne 3 est en panne depuis ce matin"
            }
        }
    )
    
    text: str = Field(
        ...,
        min_length=1,
        max_length=5000,
        description="Text description to classify"
    )
    title: Optional[str] = Field(
        default=None,
        max_length=500,
        description="Optional title for the claim"
    )


class ClassProbabilities(BaseModel):
    """Probability distribution across all classes."""
    
    model_config = ConfigDict(extra="allow")
    
    # Dynamic fields will be added based on model classes


class PredictionResponse(BaseModel):
    """Response model for text classification prediction."""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "category": "Maintenance",
                "class_id": 0,
                "confidence": 0.98,
                "probabilities": {
                    "Maintenance": 0.98,
                    "Qualité": 0.01,
                    "IT": 0.005,
                    "Logistique": 0.002,
                    "SAV": 0.001,
                    "HSE": 0.001,
                    "Classification": 0.001
                }
            }
        }
    )
    
    category: str = Field(
        ...,
        description="Predicted category name"
    )
    class_id: int = Field(
        ...,
        ge=0,
        description="Predicted class ID"
    )
    confidence: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Confidence score for the prediction"
    )
    probabilities: Dict[str, float] = Field(
        ...,
        description="Probability distribution across all classes"
    )
