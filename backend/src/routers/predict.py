"""
Predict Router - Text Classification Endpoint
Handles POST /predict for real-time classification.
"""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.concurrency import run_in_threadpool

from ..core.model_loader import ModelManager, get_model_manager
from ..schemas.prediction import PredictionRequest, PredictionResponse
from ..services.inference_service import run_inference_blocking

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/predict", tags=["Prediction"])


@router.post(
    "",
    response_model=PredictionResponse,
    status_code=status.HTTP_200_OK,
    summary="Classify text into industrial claim categories",
    description="""
    Classify a text description into one of the industrial claim categories:
    - Maintenance
    - Qualité (Quality)
    - IT
    - Logistique (Logistics)
    - SAV (After-sales service)
    - HSE (Health, Safety, Environment)
    - Classification
    
    The endpoint returns the predicted category, confidence score, 
    and probability distribution across all classes.
    """
)
async def predict(
    request: PredictionRequest,
    model_manager: Annotated[ModelManager, Depends(get_model_manager)]
) -> PredictionResponse:
    """
    Classify text into industrial claim categories.
    
    Since PyTorch inference is CPU-bound blocking, we run it 
    in a thread pool to avoid blocking the async event loop.
    """
    try:
        # Run blocking inference in thread pool
        result = await run_in_threadpool(
            run_inference_blocking,
            model_manager,
            request.text,
            request.title
        )
        return result
    
    except RuntimeError as e:
        logger.error(f"Model error: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Model not available. Please try again later."
        )
    
    except Exception as e:
        logger.exception(f"Prediction error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred during prediction."
        )


@router.get(
    "/classes",
    response_model=dict,
    summary="Get available classification classes"
)
async def get_classes(
    model_manager: Annotated[ModelManager, Depends(get_model_manager)]
) -> dict:
    """Return the list of available classification classes."""
    return {
        "classes": model_manager.get_classes(),
        "num_classes": len(model_manager.id2label)
    }
