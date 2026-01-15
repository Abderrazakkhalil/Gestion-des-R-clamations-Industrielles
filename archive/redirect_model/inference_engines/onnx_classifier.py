#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ONNX Classifier - Ultra-fast inference for production deployment.
Optimized for speed and low latency.

Usage:
    from onnx_classifier import ONNXClassifier
    classifier = ONNXClassifier(model_path="saved_model/camembert_reclam")
    result = classifier.predict_single("Titre", "Description", temperature=0.5)
"""

import os
import json
import numpy as np
from typing import List, Dict, Optional
import onnxruntime as ort
from transformers import CamembertTokenizer
import logging

logger = logging.getLogger(__name__)


class ONNXClassifier:
    """Ultra-fast ONNX-based classifier for production."""
    
    def __init__(self, model_path: str = "saved_model/camembert_reclam", 
                 onnx_path: Optional[str] = None,
                 providers: Optional[List[str]] = None):
        """
        Args:
            model_path: Path to model directory (for tokenizer)
            onnx_path: Path to ONNX model (if None, uses model_path/model.onnx)
            providers: ONNX Runtime execution providers (auto-selected if None)
        """
        self.model_path = model_path
        self.onnx_path = onnx_path or os.path.join(model_path, "model.onnx")
        
        # Load tokenizer
        logger.info(f"Loading tokenizer from {model_path}")
        self.tokenizer = CamembertTokenizer.from_pretrained(model_path)
        
        # Load metadata
        metadata_path = os.path.join(model_path, 'metadata.json')
        with open(metadata_path, 'r', encoding='utf-8') as f:
            self.metadata = json.load(f)
        
        self.id2label = {int(k): v for k, v in self.metadata['id2label'].items()}
        self.max_length = self.metadata.get('max_length', 256)
        
        # Initialize ONNX Runtime session
        logger.info(f"Loading ONNX model from {self.onnx_path}")
        
        if not os.path.exists(self.onnx_path):
            raise FileNotFoundError(f"ONNX model not found: {self.onnx_path}")
        
        # Auto-select providers or use specified ones
        if providers is None:
            providers = ['CPUExecutionProvider']  # CPU is most compatible
        
        self.session = ort.InferenceSession(self.onnx_path, providers=providers)
        logger.info(f"ONNX Runtime initialized with providers: {self.session.get_providers()}")
    
    def _preprocess_text(self, title: str, description: str) -> str:
        """Preprocess text to match training."""
        text = f"{title or ''} {description or ''}"
        text = str(text).lower()
        text = ' '.join(text.split())
        return text
    
    def predict(self, items: List[Dict], temperature: float = 1.0, 
                return_probas: bool = True) -> List[Dict]:
        """
        Fast batch prediction.
        
        Args:
            items: List of {"title": "...", "description": "..."}
            temperature: Softmax temperature (0.5 = more confident)
            return_probas: Include probability distribution
        
        Returns:
            List of predictions with confidence scores
        """
        # Preprocess
        texts = [self._preprocess_text(it.get("title", ""), it.get("description", "")) 
                 for it in items]
        
        # Tokenize
        inputs = self.tokenizer(
            texts,
            padding='max_length',
            truncation=True,
            max_length=self.max_length,
            return_tensors='np'
        )
        
        # Run ONNX inference
        ort_inputs = {
            'input_ids': inputs['input_ids'].astype(np.int64),
            'attention_mask': inputs['attention_mask'].astype(np.int64)
        }
        
        logits = self.session.run(None, ort_inputs)[0]
        
        # Apply temperature scaling
        scaled_logits = logits / temperature
        exp_logits = np.exp(scaled_logits - np.max(scaled_logits, axis=-1, keepdims=True))
        probas = exp_logits / np.sum(exp_logits, axis=-1, keepdims=True)
        
        predictions = np.argmax(logits, axis=-1)
        
        # Format results
        results = []
        for i, item in enumerate(items):
            class_id = int(predictions[i])
            label = self.id2label[class_id]
            
            r = {
                "title": item.get("title", ""),
                "description": item.get("description", ""),
                "predicted_class": label,
                "class_id": class_id,
                "confidence": float(probas[i, class_id])
            }
            
            if return_probas:
                r["probabilities"] = {
                    self.id2label[j]: float(probas[i, j])
                    for j in range(len(self.id2label))
                }
            
            results.append(r)
        
        return results
    
    def predict_single(self, title: str, description: str, temperature: float = 1.0,
                      return_probas: bool = True) -> Dict:
        """Single prediction."""
        return self.predict(
            [{"title": title, "description": description}],
            temperature=temperature,
            return_probas=return_probas
        )[0]


if __name__ == "__main__":
    # Quick test
    import time
    
    classifier = ONNXClassifier()
    
    # Test single
    result = classifier.predict_single(
        "Panne serveur",
        "Le serveur NAS ne répond plus depuis ce matin",
        temperature=0.5
    )
    print("Single Prediction:")
    print(f"  Class: {result['predicted_class']}")
    print(f"  Confidence: {result['confidence']:.4f}")
    
    # Test batch (timing)
    batch = [
        {"title": "Machine en panne", "description": "Compresseur bloqué"},
        {"title": "Panne serveur", "description": "NAS ne répond plus"},
        {"title": "Blocage logistique", "description": "Film étirable rompu"},
    ]
    
    t0 = time.time()
    results = classifier.predict(batch, temperature=0.5)
    elapsed = (time.time() - t0) * 1000
    
    print(f"\nBatch Prediction ({len(batch)} items in {elapsed:.2f}ms):")
    for r in results:
        print(f"  {r['predicted_class']}: {r['confidence']:.4f}")
