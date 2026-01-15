#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
API FastAPI ultra-rapide pour classification (production-ready).
Utilise PyTorch avec batch processing et cache pour vitesse maximale.

Installation:
    pip install fastapi uvicorn

Démarrage:
    python api_classifier.py

Tester:
    curl -X POST "http://127.0.0.1:8000/classify" \
      -H "Content-Type: application/json" \
      -d '{"title":"Panne serveur","description":"NAS ne répond plus"}'
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Optional
import torch
import json
import os
from transformers import CamembertTokenizer, CamembertForSequenceClassification
import logging
import time

# Configuration
MODEL_PATH = "saved_model/camembert_reclam"
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
BATCH_SIZE = 32
TEMPERATURE = 0.5

# Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# FastAPI app
app = FastAPI(
    title="Classificateur Réclamations ONNX-Ready",
    description="API haute performance pour classification de tickets industriels",
    version="1.0.0"
)

# Global classifier instance
classifier = None


class ReclamationInput(BaseModel):
    """Modèle d'entrée pour classification"""
    title: str
    description: str
    temperature: Optional[float] = TEMPERATURE


class BatchInput(BaseModel):
    """Modèle pour batch processing"""
    items: List[ReclamationInput]


class ReclamationOutput(BaseModel):
    """Modèle de sortie"""
    title: str
    description: str
    predicted_class: str
    class_id: int
    confidence: float
    probabilities: Optional[Dict[str, float]] = None


class FastReclamationClassifier:
    """Classificateur PyTorch optimisé pour production."""

    def __init__(self, model_path: str = MODEL_PATH):
        logger.info(f"Chargement du modèle depuis {model_path}")
        
        self.device = DEVICE
        self.tokenizer = CamembertTokenizer.from_pretrained(model_path)
        self.model = CamembertForSequenceClassification.from_pretrained(model_path)
        self.model.to(self.device)
        self.model.eval()

        # Chargement des métadonnées
        metadata_path = os.path.join(model_path, 'metadata.json')
        with open(metadata_path, 'r', encoding='utf-8') as f:
            self.metadata = json.load(f)
        self.id2label = {int(k): v for k, v in self.metadata['id2label'].items()}
        self.max_length = self.metadata.get('max_length', 256)

        logger.info(f"✓ Modèle chargé. Device: {self.device}")
        logger.info(f"✓ Classes: {list(self.id2label.values())}")

    def _combine_text(self, title: str, description: str) -> str:
        """Prétraitement identique à l'entraînement."""
        text = f"{title or ''} {description or ''}"
        text = str(text).lower()
        text = ' '.join(text.split())
        return text

    def predict_batch(self, items: List[Dict], temperature: float = 1.0) -> List[Dict]:
        """Prédiction batch (plus rapide)."""
        texts = [self._combine_text(it["title"], it["description"]) for it in items]

        inputs = self.tokenizer(
            texts,
            padding='max_length',
            truncation=True,
            max_length=self.max_length,
            return_tensors='pt'
        )

        inputs = {k: v.to(self.device) for k, v in inputs.items()}

        with torch.no_grad():
            outputs = self.model(**inputs)
            logits = outputs.logits
            probas = torch.softmax(logits / temperature, dim=-1)
            predicted = torch.argmax(logits, dim=-1)

        results = []
        for i, item in enumerate(items):
            class_id = predicted[i].item()
            label = self.id2label[class_id]
            confidence = probas[i][class_id].item()

            results.append({
                "title": item["title"],
                "description": item["description"],
                "predicted_class": label,
                "class_id": class_id,
                "confidence": confidence,
                "probabilities": {
                    self.id2label[j]: probas[i][j].item()
                    for j in range(len(self.id2label))
                }
            })

        return results


@app.on_event("startup")
async def startup_event():
    """Initialise le modèle au démarrage."""
    global classifier
    classifier = FastReclamationClassifier(MODEL_PATH)
    logger.info("✓ Serveur prêt pour inférence")


@app.get("/health")
async def health_check():
    """Vérification de santé de l'API."""
    return {
        "status": "healthy",
        "model": "CamemBERT Classification",
        "device": DEVICE
    }


@app.get("/classes")
async def get_classes():
    """Liste les classes disponibles."""
    if not classifier:
        raise HTTPException(status_code=503, detail="Model not loaded")
    
    return {
        "classes": list(classifier.id2label.values()),
        "num_classes": len(classifier.id2label)
    }


@app.post("/classify", response_model=ReclamationOutput)
async def classify_single(item: ReclamationInput):
    """Classification d'une seule réclamation."""
    if not classifier:
        raise HTTPException(status_code=503, detail="Model not loaded")
    
    try:
        results = classifier.predict_batch(
            [{"title": item.title, "description": item.description}],
            temperature=item.temperature
        )
        return results[0]
    except Exception as e:
        logger.error(f"Error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/classify_batch")
async def classify_batch(batch: BatchInput):
    """Classification de plusieurs réclamations (plus rapide)."""
    if not classifier:
        raise HTTPException(status_code=503, detail="Model not loaded")
    
    if not batch.items:
        raise HTTPException(status_code=400, detail="Items list cannot be empty")
    
    try:
        start = time.time()
        
        # Traiter par chunks de BATCH_SIZE
        all_results = []
        items_data = [{"title": item.title, "description": item.description} for item in batch.items]
        temperature = batch.items[0].temperature if batch.items else TEMPERATURE
        
        for i in range(0, len(items_data), BATCH_SIZE):
            chunk = items_data[i:i + BATCH_SIZE]
            results = classifier.predict_batch(chunk, temperature=temperature)
            all_results.extend(results)
        
        elapsed = time.time() - start
        
        return {
            "total": len(all_results),
            "processing_time_ms": round(elapsed * 1000, 2),
            "throughput": round(len(all_results) / elapsed, 1),
            "results": all_results
        }
    except Exception as e:
        logger.error(f"Error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/")
async def root():
    """Documentation API."""
    return {
        "name": "Classificateur Réclamations Industrielles",
        "endpoints": {
            "health": "GET /health",
            "classes": "GET /classes",
            "classify_single": "POST /classify",
            "classify_batch": "POST /classify_batch"
        },
        "examples": {
            "single": {
                "url": "/classify",
                "method": "POST",
                "body": {
                    "title": "Panne serveur",
                    "description": "Serveur NAS ne répond plus",
                    "temperature": 0.5
                }
            },
            "batch": {
                "url": "/classify_batch",
                "method": "POST",
                "body": {
                    "items": [
                        {"title": "Panne", "description": "Serveur..."},
                        {"title": "Maintenance", "description": "Machine..."}
                    ]
                }
            }
        }
    }


if __name__ == "__main__":
    import uvicorn
    
    logger.info("="*60)
    logger.info("Démarrage du serveur API de classification")
    logger.info("="*60)
    logger.info(f"Device: {DEVICE}")
    logger.info(f"Batch size: {BATCH_SIZE}")
    logger.info(f"Temperature: {TEMPERATURE}")
    logger.info("")
    logger.info("Accès à l'API: http://127.0.0.1:8000")
    logger.info("Docs interactifs: http://127.0.0.1:8000/docs")
    logger.info("="*60)
    
    uvicorn.run(app, host="0.0.0.0", port=8000)
