"""
Application Configuration Module
Uses Pydantic Settings for environment variable management.
"""

from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import field_validator
import json


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    # Server Configuration
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    debug: bool = False
    
    # Model Configuration
    model_path: str = "../models/camembert_classifier"
    model_name: str = "camembert_reclam"
    
    # Data Paths (relative to backend folder)
    data_lake_path: str = "../data"
    raw_images_path: str = "../data/annotations/images"
    yolo_labels_path: str = "../data/annotations/labels"
    
    # CORS Configuration
    cors_origins: str = '["http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:3001", "http://127.0.0.1:3001"]'
    
    # Inference Configuration
    max_sequence_length: int = 256
    inference_batch_size: int = 1
    
    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v: str) -> str:
        """Ensure cors_origins is a valid JSON string."""
        if isinstance(v, list):
            return json.dumps(v)
        return v
    
    @property
    def cors_origins_list(self) -> List[str]:
        """Parse CORS origins as a list."""
        return json.loads(self.cors_origins)
    
    @property
    def model_full_path(self) -> Path:
        """Get absolute path to model directory."""
        base_path = Path(__file__).parent.parent.parent
        return (base_path / self.model_path).resolve()
    
    @property
    def raw_images_full_path(self) -> Path:
        """Get absolute path to raw images directory."""
        base_path = Path(__file__).parent.parent.parent
        return (base_path / self.raw_images_path).resolve()
    
    @property
    def yolo_labels_full_path(self) -> Path:
        """Get absolute path to YOLO labels directory."""
        base_path = Path(__file__).parent.parent.parent
        return (base_path / self.yolo_labels_path).resolve()


# Singleton settings instance
settings = Settings()
