"""SETU Visual AI detection package."""

from .yolo_detector import (
    DEFAULT_HUMAN_CLASS_ALIASES,
    InferenceError,
    InvalidClassMappingError,
    InvalidImageError,
    ModelWeightsNotFoundError,
    SETUDetectionError,
    SETUYoloDetector,
    SUPPORTED_IMAGE_EXTENSIONS,
)

__all__ = [
    "DEFAULT_HUMAN_CLASS_ALIASES",
    "InferenceError",
    "InvalidClassMappingError",
    "InvalidImageError",
    "ModelWeightsNotFoundError",
    "SETUDetectionError",
    "SETUYoloDetector",
    "SUPPORTED_IMAGE_EXTENSIONS",
]
