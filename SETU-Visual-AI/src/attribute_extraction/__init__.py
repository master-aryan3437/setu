"""SETU Visual AI Stage 3.1 visual attribute extraction package."""

from .attribute_processor import assess_crop_quality, process_florence_output
from .attribute_schema import (
    AttributeSchemaError,
    VALID_VISIBILITY_STATES,
    make_attr,
    validate_attribute_report,
)
from .florence_analyzer import (
    DEFAULT_CHECKPOINT,
    FlorenceAnalysisError,
    FlorenceAttributeAnalyzer,
)

__all__ = [
    "AttributeSchemaError",
    "DEFAULT_CHECKPOINT",
    "FlorenceAnalysisError",
    "FlorenceAttributeAnalyzer",
    "VALID_VISIBILITY_STATES",
    "assess_crop_quality",
    "make_attr",
    "process_florence_output",
    "validate_attribute_report",
]
