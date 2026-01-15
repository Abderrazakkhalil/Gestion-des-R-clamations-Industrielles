"""
Model Loader Module - Singleton Pattern Implementation
Ensures the CamemBERT model is loaded ONLY ONCE at application startup.
"""

import json
import logging
from pathlib import Path
from typing import Dict, Any, Optional

import torch
from transformers import CamembertTokenizer, CamembertForSequenceClassification

from .config import settings

logger = logging.getLogger(__name__)


class ModelManager:
    """
    Singleton Model Manager for CamemBERT classifier.
    
    Implements the Singleton pattern to ensure the model is loaded
    only once into memory during application lifecycle.
    """
    
    _instance: Optional["ModelManager"] = None
    _initialized: bool = False
    
    def __new__(cls) -> "ModelManager":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self) -> None:
        # Prevent re-initialization
        if ModelManager._initialized:
            return
        
        self.model: Optional[CamembertForSequenceClassification] = None
        self.tokenizer: Optional[CamembertTokenizer] = None
        self.device: str = "cpu"
        self.id2label: Dict[int, str] = {}
        self.label2id: Dict[str, int] = {}
        self.max_length: int = settings.max_sequence_length
        self.metadata: Dict[str, Any] = {}
        
        ModelManager._initialized = True
    
    def load_model(self) -> None:
        """
        Load the CamemBERT model and tokenizer from disk.
        Should be called once during application startup via lifespan.
        """
        model_path = settings.model_full_path
        
        logger.info(f"Loading CamemBERT model from: {model_path}")
        
        # Verify path exists
        if not model_path.exists():
            raise FileNotFoundError(f"Model path does not exist: {model_path}")
        
        # Check for required files
        required_files = ["config.json", "pytorch_model.bin", "sentencepiece.bpe.model"]
        missing_files = [f for f in required_files if not (model_path / f).exists()]
        if missing_files:
            logger.warning(f"Missing model files: {missing_files}")
        
        try:
            # Determine device with CUDA fallback
            if torch.cuda.is_available():
                self.device = "cuda"
                logger.info("CUDA available - using GPU for inference")
            else:
                self.device = "cpu"
                logger.info("CUDA not available - using CPU for inference")
            
            # Load tokenizer
            logger.info("Loading tokenizer...")
            self.tokenizer = CamembertTokenizer.from_pretrained(str(model_path))
            logger.info("Tokenizer loaded successfully")
            
            # Load model
            logger.info("Loading model...")
            self.model = CamembertForSequenceClassification.from_pretrained(str(model_path))
            self.model.to(self.device)
            self.model.eval()
            logger.info(f"Model loaded and moved to {self.device}")
            
            # Load metadata
            metadata_path = model_path / "metadata.json"
            if metadata_path.exists():
                with open(metadata_path, "r", encoding="utf-8") as f:
                    self.metadata = json.load(f)
                
                self.id2label = {int(k): v for k, v in self.metadata.get("id2label", {}).items()}
                self.label2id = self.metadata.get("label2id", {})
                self.max_length = self.metadata.get("max_length", settings.max_sequence_length)
            else:
                # Fallback to model config
                self.id2label = self.model.config.id2label
                self.label2id = self.model.config.label2id
            
            logger.info(f"Model ready. Classes: {list(self.id2label.values())}")
        except Exception as e:
            logger.error(f"Failed to load model: {e}", exc_info=True)
            raise
    
    def unload_model(self) -> None:
        """
        Unload the model from memory.
        Should be called during application shutdown.
        """
        if self.model is not None:
            del self.model
            self.model = None
        
        if self.tokenizer is not None:
            del self.tokenizer
            self.tokenizer = None
        
        # Clear CUDA cache if available
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        
        logger.info("Model unloaded from memory")
    
    @property
    def is_loaded(self) -> bool:
        """Check if model is currently loaded."""
        return self.model is not None and self.tokenizer is not None
    
    def get_classes(self) -> Dict[int, str]:
        """Return the class mapping."""
        return self.id2label.copy()


def get_model_manager() -> ModelManager:
    """
    Dependency injection function for FastAPI.
    Returns the singleton ModelManager instance.
    """
    manager = ModelManager()
    if not manager.is_loaded:
        raise RuntimeError("Model not loaded. Application may not have started correctly.")
    return manager
