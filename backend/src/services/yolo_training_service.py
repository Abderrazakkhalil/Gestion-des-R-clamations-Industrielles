"""
YOLOv8 Training Service
Handles model training with data augmentation and versioning.
Uses background workers for non-blocking training.
"""

import json
import logging
import shutil
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, Callable

from ..core.visual_dataset_db import (
    get_dataset,
    get_trained_model,
    update_trained_model,
    get_training_job,
    update_training_job,
    get_pending_training_jobs,
    create_training_job,
    update_dataset_status,
    get_default_augmentation_config,
    DatasetStatus,
    TrainingStatus,
)
from .dataset_generator import get_dataset_path

logger = logging.getLogger(__name__)


# Models output directory
MODELS_BASE_PATH = Path(__file__).parent.parent.parent.parent / "models" / "yolo_trained"
MODELS_BASE_PATH.mkdir(parents=True, exist_ok=True)


class YOLOTrainer:
    """
    YOLOv8 Training Manager.
    
    Handles:
    - Training job queue management
    - Data augmentation configuration
    - Training with YOLOv8
    - Model saving and versioning
    - Metrics collection
    """
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        """Singleton pattern for trainer."""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self._initialized = True
        self._is_training = False
        self._current_job_id = None
        self._worker_thread = None
        self._stop_requested = False
        self._progress_callbacks: Dict[str, Callable] = {}
        
        logger.info("YOLOv8 Trainer initialized")
    
    @property
    def is_training(self) -> bool:
        """Check if training is in progress."""
        return self._is_training
    
    @property
    def current_job(self) -> Optional[dict]:
        """Get current training job."""
        if self._current_job_id:
            return get_training_job(self._current_job_id)
        return None
    
    def start_worker(self):
        """Start the background worker thread."""
        if self._worker_thread is not None and self._worker_thread.is_alive():
            logger.info("Worker already running")
            return
        
        self._stop_requested = False
        self._worker_thread = threading.Thread(target=self._worker_loop, daemon=True)
        self._worker_thread.start()
        logger.info("Training worker started")
    
    def stop_worker(self):
        """Stop the background worker thread."""
        self._stop_requested = True
        if self._worker_thread:
            self._worker_thread.join(timeout=5)
        logger.info("Training worker stopped")
    
    def _worker_loop(self):
        """Background worker loop that processes training jobs."""
        while not self._stop_requested:
            try:
                # Check for pending jobs
                pending_jobs = get_pending_training_jobs()
                
                if pending_jobs and not self._is_training:
                    job = pending_jobs[0]
                    self._process_training_job(job)
                
                # Sleep before checking again
                time.sleep(5)
                
            except Exception as e:
                logger.error(f"Worker error: {e}")
                time.sleep(10)
    
    def queue_training(
        self,
        model_id: str,
        dataset_id: str
    ) -> dict:
        """
        Queue a new training job.
        
        Args:
            model_id: ID of the model to train
            dataset_id: ID of the dataset to use
            
        Returns:
            Training job record
        """
        # Validate dataset
        dataset = get_dataset(dataset_id)
        if not dataset:
            raise ValueError(f"Dataset {dataset_id} not found")
        
        if dataset["status"] != DatasetStatus.READY.value:
            raise ValueError(f"Dataset {dataset_id} is not ready for training")
        
        # Check minimum samples
        min_samples = dataset.get("min_samples_threshold", 50)
        if dataset.get("image_count", 0) < min_samples:
            raise ValueError(
                f"Dataset has {dataset['image_count']} images, "
                f"minimum required is {min_samples}"
            )
        
        # Validate model
        model = get_trained_model(model_id)
        if not model:
            raise ValueError(f"Model {model_id} not found")
        
        # Create training job
        job = create_training_job(model_id, dataset_id)
        
        logger.info(f"Training job {job['id']} queued for model {model_id}")
        
        # Start worker if not running
        self.start_worker()
        
        return job
    
    def _process_training_job(self, job: dict):
        """Process a single training job."""
        job_id = job["id"]
        model_id = job["model_id"]
        dataset_id = job["dataset_id"]
        
        self._is_training = True
        self._current_job_id = job_id
        
        try:
            # Update job status
            update_training_job(
                job_id,
                status=TrainingStatus.RUNNING.value,
                started_at=datetime.utcnow().isoformat(),
                worker_id="main-worker"
            )
            
            # Update model status
            update_trained_model(
                model_id,
                status=TrainingStatus.RUNNING.value,
                started_at=datetime.utcnow().isoformat()
            )
            
            # Update dataset status
            update_dataset_status(dataset_id, DatasetStatus.TRAINING)
            
            # Get model and dataset info
            model = get_trained_model(model_id)
            dataset = get_dataset(dataset_id)
            
            # Get dataset path
            dataset_path = get_dataset_path(
                dataset["tenant_id"],
                dataset["project_id"],
                dataset_id
            )
            
            data_yaml_path = dataset_path / "data.yaml"
            
            if not data_yaml_path.exists():
                raise FileNotFoundError(f"data.yaml not found at {data_yaml_path}")
            
            # Prepare output directory
            output_dir = MODELS_BASE_PATH / model_id
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # Run training
            logger.info(f"Starting YOLOv8 training for job {job_id}")
            
            metrics = self._run_yolo_training(
                data_yaml=str(data_yaml_path),
                model_type=model.get("model_type", "yolov8n"),
                epochs=model.get("epochs", 100),
                batch_size=model.get("batch_size", 16),
                image_size=model.get("image_size", 640),
                output_dir=output_dir,
                job_id=job_id
            )
            
            # Find best weights
            best_weights = output_dir / "weights" / "best.pt"
            last_weights = output_dir / "weights" / "last.pt"
            
            weights_path = str(best_weights) if best_weights.exists() else str(last_weights)
            
            # Update model with results
            update_trained_model(
                model_id,
                status=TrainingStatus.COMPLETED.value,
                model_path=str(output_dir),
                weights_path=weights_path,
                metrics_json=json.dumps(metrics),
                completed_at=datetime.utcnow().isoformat()
            )
            
            # Update job
            update_training_job(
                job_id,
                status=TrainingStatus.COMPLETED.value,
                progress=100.0,
                completed_at=datetime.utcnow().isoformat()
            )
            
            # Update dataset status back to ready
            update_dataset_status(dataset_id, DatasetStatus.TRAINED)
            
            logger.info(f"Training completed for job {job_id}")
            
        except Exception as e:
            logger.exception(f"Training failed for job {job_id}: {e}")
            
            update_training_job(
                job_id,
                status=TrainingStatus.FAILED.value,
                error_message=str(e),
                completed_at=datetime.utcnow().isoformat()
            )
            
            update_trained_model(
                model_id,
                status=TrainingStatus.FAILED.value,
                training_log=str(e)
            )
            
            # Revert dataset status
            update_dataset_status(dataset_id, DatasetStatus.READY)
        
        finally:
            self._is_training = False
            self._current_job_id = None
    
    def _run_yolo_training(
        self,
        data_yaml: str,
        model_type: str,
        epochs: int,
        batch_size: int,
        image_size: int,
        output_dir: Path,
        job_id: str
    ) -> dict:
        """
        Run YOLOv8 training.
        
        Returns:
            Training metrics dictionary
        """
        try:
            from ultralytics import YOLO
        except ImportError:
            logger.warning("ultralytics not installed, using mock training")
            return self._mock_training(epochs, job_id)
        
        # Get augmentation config
        aug_config = get_default_augmentation_config()
        aug_params = aug_config.get("config", {}) if aug_config else {}
        
        # Initialize model
        model = YOLO(f"{model_type}.pt")
        
        # Build augmentation arguments
        train_args = {
            "data": data_yaml,
            "epochs": epochs,
            "batch": batch_size,
            "imgsz": image_size,
            "project": str(output_dir.parent),
            "name": output_dir.name,
            "exist_ok": True,
            "verbose": True,
            "save": True,
            "plots": True,
        }
        
        # Add augmentation settings
        if aug_params.get("horizontal_flip", {}).get("enabled"):
            train_args["fliplr"] = aug_params["horizontal_flip"].get("probability", 0.5)
        
        if aug_params.get("vertical_flip", {}).get("enabled"):
            train_args["flipud"] = aug_params["vertical_flip"].get("probability", 0.0)
        
        if aug_params.get("mosaic", {}).get("enabled"):
            train_args["mosaic"] = aug_params["mosaic"].get("probability", 1.0)
        
        if aug_params.get("mixup", {}).get("enabled"):
            train_args["mixup"] = aug_params["mixup"].get("probability", 0.0)
        
        if aug_params.get("scale", {}).get("enabled"):
            train_args["scale"] = aug_params["scale"].get("max", 0.5) - 1.0
        
        if aug_params.get("translate", {}).get("enabled"):
            train_args["translate"] = aug_params["translate"].get("factor", 0.1)
        
        # Run training with progress callback
        def on_epoch_end(trainer):
            current_epoch = trainer.epoch + 1
            progress = (current_epoch / epochs) * 100
            update_training_job(
                job_id,
                progress=progress,
                current_epoch=current_epoch
            )
        
        # Train model
        results = model.train(**train_args)
        
        # Extract metrics
        metrics = {
            "mAP50": float(results.results_dict.get("metrics/mAP50(B)", 0)),
            "mAP50-95": float(results.results_dict.get("metrics/mAP50-95(B)", 0)),
            "precision": float(results.results_dict.get("metrics/precision(B)", 0)),
            "recall": float(results.results_dict.get("metrics/recall(B)", 0)),
            "epochs_completed": epochs,
            "final_loss": float(results.results_dict.get("train/box_loss", 0)),
        }
        
        return metrics
    
    def _mock_training(self, epochs: int, job_id: str) -> dict:
        """Mock training for testing without ultralytics installed."""
        logger.info("Running mock training (ultralytics not installed)")
        
        for epoch in range(1, epochs + 1):
            progress = (epoch / epochs) * 100
            update_training_job(
                job_id,
                progress=progress,
                current_epoch=epoch
            )
            time.sleep(0.1)  # Simulate training time
        
        return {
            "mAP50": 0.65,
            "mAP50-95": 0.45,
            "precision": 0.70,
            "recall": 0.62,
            "epochs_completed": epochs,
            "final_loss": 0.05,
            "note": "Mock training - ultralytics not installed"
        }
    
    def cancel_job(self, job_id: str) -> bool:
        """Cancel a training job."""
        job = get_training_job(job_id)
        if not job:
            return False
        
        if job["status"] == TrainingStatus.RUNNING.value:
            # Can't cancel running job easily without more infrastructure
            logger.warning(f"Cannot cancel running job {job_id}")
            return False
        
        if job["status"] == TrainingStatus.QUEUED.value:
            update_training_job(
                job_id,
                status=TrainingStatus.CANCELLED.value,
                completed_at=datetime.utcnow().isoformat()
            )
            return True
        
        return False


# Singleton instance
_trainer = None


def get_trainer() -> YOLOTrainer:
    """Get the singleton trainer instance."""
    global _trainer
    if _trainer is None:
        _trainer = YOLOTrainer()
    return _trainer


def start_training(model_id: str, dataset_id: str) -> dict:
    """Start a training job."""
    trainer = get_trainer()
    return trainer.queue_training(model_id, dataset_id)


def get_training_status() -> dict:
    """Get current training status."""
    trainer = get_trainer()
    current_job = trainer.current_job
    
    return {
        "is_training": trainer.is_training,
        "current_job": current_job,
        "pending_jobs": get_pending_training_jobs()
    }
