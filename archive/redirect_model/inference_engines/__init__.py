"""
ONNX Classifier Package

Ultra-fast ONNX-based inference engine for production deployment.

Usage:
    from inference_engines import ONNXClassifier
    
    classifier = ONNXClassifier()
    result = classifier.predict_single("Title", "Description", temperature=0.5)
"""

from .onnx_classifier import ONNXClassifier

__version__ = "1.0.0"
__all__ = ["ONNXClassifier"]
