"""
Inference Service - Business Logic for Model Predictions
Handles tokenization, forward pass, and softmax computation.
"""

import logging
from typing import Dict, Any

import torch
from torch.nn.functional import softmax

from ..core.model_loader import ModelManager
from ..schemas.prediction import PredictionResponse

logger = logging.getLogger(__name__)


class InferenceService:
    """Service for running inference on the CamemBERT model."""
    
    def __init__(self, model_manager: ModelManager) -> None:
        self.model_manager = model_manager
    
    def _preprocess_text(self, text: str, title: str | None = None) -> str:
        """
        Preprocess input text consistently with training.
        Combines title and description, lowercases, and normalizes whitespace.
        """
        combined = f"{title or ''} {text or ''}"
        combined = str(combined).lower()
        combined = " ".join(combined.split())
        return combined
    
    def predict(self, text: str, title: str | None = None) -> PredictionResponse:
        """
        Run inference on the input text.
        
        Args:
            text: The main text/description to classify
            title: Optional title to prepend
            
        Returns:
            PredictionResponse with category, confidence, and probabilities
        """
        if not self.model_manager.is_loaded:
            raise RuntimeError("Model not loaded")
        
        # Preprocess
        processed_text = self._preprocess_text(text, title)
        logger.debug(f"Processed text (truncated): {processed_text[:100]}...")
        
        # Tokenize
        inputs = self.model_manager.tokenizer(
            processed_text,
            padding="max_length",
            truncation=True,
            max_length=self.model_manager.max_length,
            return_tensors="pt"
        )
        
        # Move to device
        inputs = {k: v.to(self.model_manager.device) for k, v in inputs.items()}
        
        # Forward pass (no gradients needed)
        with torch.no_grad():
            outputs = self.model_manager.model(**inputs)
            logits = outputs.logits
            
            # Apply softmax for probabilities
            probabilities = softmax(logits, dim=-1)
            
            # Get predicted class
            predicted_idx = torch.argmax(logits, dim=-1).item()
            confidence = probabilities[0][predicted_idx].item()
        
        # Build probability dictionary
        prob_dict: Dict[str, float] = {}
        for idx, label in self.model_manager.id2label.items():
            prob_dict[label] = round(probabilities[0][idx].item(), 6)
        
        # Get predicted label
        predicted_label = self.model_manager.id2label[predicted_idx]
        
        logger.info(f"Prediction: {predicted_label} (confidence: {confidence:.4f})")
        
        return PredictionResponse(
            category=predicted_label,
            class_id=predicted_idx,
            confidence=round(confidence, 6),
            probabilities=prob_dict
        )


def run_inference_blocking(
    model_manager: ModelManager,
    text: str,
    title: str | None = None
) -> PredictionResponse:
    """
    Blocking inference function to be run in thread pool.
    This wraps the inference logic for use with run_in_threadpool.
    """
    service = InferenceService(model_manager)
    return service.predict(text, title)
