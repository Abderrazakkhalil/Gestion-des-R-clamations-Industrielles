# Routers module - API Endpoints
from .predict import router as predict_router
from .submit import router as submit_router
from .claims import router as claims_router
from .transcribe import router as transcribe_router
from .dataset import router as dataset_router
from .auth import router as auth_router
from .dashboard import router as dashboard_router
from .claims_management import router as claims_management_router
from .sla import router as sla_router
from .visual_annotation import router as visual_annotation_router
from .annotation_submit import router as annotation_submit_router
from .dataset_training import router as dataset_training_router
from .admin_data import router as admin_data_router
from .feedback import router as feedback_router

__all__ = [
    "predict_router",
    "submit_router",
    "claims_router",
    "transcribe_router",
    "dataset_router",
    "auth_router",
    "dashboard_router",
    "claims_management_router",
    "sla_router",
    "visual_annotation_router",
    "annotation_submit_router",
    "dataset_training_router",
    "admin_data_router",
    "feedback_router",
]
