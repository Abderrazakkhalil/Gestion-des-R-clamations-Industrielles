#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Production FastAPI app using ONNX inference engine.
Ultra-fast, lightweight, ready for deployment.

Setup:
    pip install fastapi uvicorn onnxruntime

Run:
    python app.py

Test:
    curl -X POST "http://127.0.0.1:8000/classify" \
      -H "Content-Type: application/json" \
      -d '{"title":"Panne serveur","description":"NAS ne répond plus","temperature":0.5}'
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict
import os
import sys
import logging
import time
from contextlib import asynccontextmanager

# Add inference_engines to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from onnx_classifier import ONNXClassifier

# Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Config
MODEL_PATH = "saved_model/camembert_reclam"
DEFAULT_TEMPERATURE = 0.5
BATCH_SIZE = 32

# Global classifier
classifier: Optional[ONNXClassifier] = None


# Request/Response models
class ReclamationInput(BaseModel):
    title: str
    description: str


class ClassificationRequest(BaseModel):
    items: List[ReclamationInput]
    temperature: float = DEFAULT_TEMPERATURE
    return_probas: bool = True


class ProbabilityDistribution(BaseModel):
    Maintenance: float
    Qualité: float
    IT: float
    Logistique: float
    SAV: float
    HSE: float
    Classification: float


class ClassificationResult(BaseModel):
    title: str
    description: str
    predicted_class: str
    class_id: int
    confidence: float
    probabilities: Optional[ProbabilityDistribution] = None


class ClassificationResponse(BaseModel):
    success: bool
    count: int
    results: List[ClassificationResult]
    processing_time_ms: float


# Lifespan events
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    global classifier
    logger.info(f"Loading ONNX classifier from {MODEL_PATH}")
    classifier = ONNXClassifier(model_path=MODEL_PATH)
    logger.info("✅ Classifier loaded successfully")
    yield
    # Shutdown
    logger.info("Shutting down")


# FastAPI app
app = FastAPI(
    title="Classificateur Réclamations - ONNX",
    description="API ultra-rapide pour classification de tickets industriels",
    version="1.0.0",
    lifespan=lifespan
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "classifier": "loaded" if classifier else "not loaded"
    }


@app.get("/info")
async def model_info():
    """Get model info."""
    if not classifier:
        raise HTTPException(status_code=503, detail="Classifier not loaded")
    
    return {
        "model_path": MODEL_PATH,
        "classes": list(classifier.id2label.values()),
        "max_length": classifier.max_length,
        "engine": "ONNX Runtime"
    }


@app.post("/classify", response_model=ClassificationResponse)
async def classify(request: ClassificationRequest):
    """
    Classify multiple items (batch).
    
    Args:
        items: List of {title, description}
        temperature: Softmax temperature (0.5 recommended)
        return_probas: Include probability distribution
    """
    if not classifier:
        raise HTTPException(status_code=503, detail="Classifier not loaded")
    
    if not request.items:
        raise HTTPException(status_code=400, detail="Items list is empty")
    
    if len(request.items) > 1000:
        raise HTTPException(status_code=400, detail="Maximum 1000 items per request")
    
    if not (0.1 <= request.temperature <= 10.0):
        raise HTTPException(status_code=400, detail="Temperature must be between 0.1 and 10.0")
    
    # Convert to dict format
    items = [{"title": item.title, "description": item.description} for item in request.items]
    
    # Measure time
    start_time = time.time()
    
    # Run inference
    predictions = classifier.predict(
        items,
        temperature=request.temperature,
        return_probas=request.return_probas
    )
    
    elapsed_ms = (time.time() - start_time) * 1000
    
    # Format response
    results = []
    for pred in predictions:
        result = ClassificationResult(
            title=pred["title"],
            description=pred["description"],
            predicted_class=pred["predicted_class"],
            class_id=pred["class_id"],
            confidence=pred["confidence"],
            probabilities=pred.get("probabilities") if request.return_probas else None
        )
        results.append(result)
    
    return ClassificationResponse(
        success=True,
        count=len(results),
        results=results,
        processing_time_ms=elapsed_ms
    )


@app.post("/classify/single", response_model=ClassificationResult)
async def classify_single(item: ReclamationInput, temperature: float = DEFAULT_TEMPERATURE):
    """Classify a single item."""
    if not classifier:
        raise HTTPException(status_code=503, detail="Classifier not loaded")
    
    result = classifier.predict_single(
        item.title,
        item.description,
        temperature=temperature,
        return_probas=True
    )
    
    return ClassificationResult(
        title=result["title"],
        description=result["description"],
        predicted_class=result["predicted_class"],
        class_id=result["class_id"],
        confidence=result["confidence"],
        probabilities=result.get("probabilities")
    )


@app.get("/")
async def root():
    """API root."""
    return {
        "name": "Classificateur Réclamations ONNX",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "info": "/info",
            "classify_batch": "/classify (POST)",
            "classify_single": "/classify/single (POST)",
            "docs": "/docs"
        }
    }


if __name__ == "__main__":
    import uvicorn
    
    logger.info("🚀 Starting ONNX Classifier API")
    logger.info(f"Model path: {MODEL_PATH}")
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )
