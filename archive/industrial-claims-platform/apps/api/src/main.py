"""
Industrial Claims Intelligence Platform - FastAPI Application
Main entrypoint with lifespan context manager for model loading.
"""

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .core.config import settings
from .core.model_loader import ModelManager
from .routers import (
    predict_router,
    submit_router,
    claims_router,
    transcribe_router,
    dataset_router
)

# Configure logging
logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Application lifespan context manager.
    
    Handles:
    - Model loading at startup (SINGLETON PATTERN)
    - Model unloading at shutdown
    
    The model is loaded ONLY ONCE when the application starts
    and remains in memory until shutdown.
    """
    # === STARTUP ===
    logger.info("=" * 60)
    logger.info("Industrial Claims Platform - Starting up...")
    logger.info("=" * 60)
    
    # Initialize singleton model manager and load model
    model_manager = ModelManager()
    
    try:
        model_manager.load_model()
        logger.info("Model loaded successfully - ready to serve requests")
    except Exception as e:
        logger.error(f"CRITICAL: Failed to load model: {e}", exc_info=True)
        logger.error("Application will start but predictions will fail!")
        logger.error(f"Model path: {settings.model_full_path}")
        logger.error(f"Model path exists: {settings.model_full_path.exists()}")
    
    logger.info("=" * 60)
    logger.info("Startup complete!")
    logger.info("=" * 60)
    
    yield  # Application runs here
    
    # === SHUTDOWN ===
    logger.info("=" * 60)
    logger.info("Shutting down...")
    logger.info("=" * 60)
    
    model_manager.unload_model()
    
    logger.info("Shutdown complete!")


# Create FastAPI application with lifespan
app = FastAPI(
    title="Industrial Claims Intelligence Platform",
    description="""
    🏭 **Industrial Claims Intelligence Platform API**
    
    A high-performance API for classifying industrial claims and 
    collecting annotated data for the Data Flywheel.
    
    ## Features
    
    - **Text Classification**: Classify claim descriptions using fine-tuned CamemBERT
    - **Data Collection**: Submit annotated images with YOLO bounding boxes
    - **Real-time Inference**: Low-latency predictions for live classification
    
    ## Endpoints
    
    - `POST /predict` - Classify text into industrial categories
    - `POST /submit` - Submit image + YOLO annotation for data flywheel
    - `GET /predict/classes` - List available classification classes
    """,
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(predict_router)
app.include_router(submit_router)
app.include_router(claims_router)
app.include_router(transcribe_router)
app.include_router(dataset_router)


@app.get("/", tags=["Health"])
async def root() -> dict:
    """Root endpoint - API health check."""
    return {
        "status": "healthy",
        "service": "Industrial Claims Intelligence Platform",
        "version": "1.0.0"
    }


@app.get("/health", tags=["Health"])
async def health_check() -> dict:
    """Health check endpoint for container orchestration."""
    model_manager = ModelManager()
    return {
        "status": "healthy",
        "model_loaded": model_manager.is_loaded,
        "device": model_manager.device if model_manager.is_loaded else "N/A"
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.debug
    )
