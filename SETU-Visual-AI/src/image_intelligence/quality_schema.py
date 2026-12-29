"""Schema validators for Stage 3.2 Image Intelligence reports."""

from __future__ import annotations

from typing import Any


class QualitySchemaError(ValueError):
    """Raised when a Stage 3.2 report violates required evidence-integrity keys."""


def validate_quality_report(report: dict[str, Any]) -> dict[str, Any]:
    required = (
        "original_image_path",
        "original_image_sha256",
        "image_dimensions",
        "processing_timestamp",
        "sharpness",
        "blur",
        "lighting",
        "noise",
        "iqa_metrics",
        "overall_interpretation",
        "recommended_enhancements",
        "modified",
    )
    missing = [k for k in required if k not in report]
    if missing:
        raise QualitySchemaError(f"Quality report missing required key(s): {missing}")
    if not isinstance(report["image_dimensions"], dict):
        raise QualitySchemaError("'image_dimensions' must be a dict.")
    if not isinstance(report["recommended_enhancements"], list):
        raise QualitySchemaError("'recommended_enhancements' must be a list.")
    if not isinstance(report["modified"], bool):
        raise QualitySchemaError("'modified' must be a boolean.")
    return report


def validate_enhancement_report(report: dict[str, Any]) -> dict[str, Any]:
    required = (
        "original_image_path",
        "original_image_sha256",
        "enhanced_image_path",
        "processing_operations",
        "processing_models",
        "processing_timestamp",
        "modified",
        "evidence_label",
        "before_quality",
        "after_quality",
    )
    missing = [k for k in required if k not in report]
    if missing:
        raise QualitySchemaError(f"Enhancement report missing required key(s): {missing}")
    if report["evidence_label"] != "AI_OR_ALGORITHM_ENHANCED_NOT_ORIGINAL_EVIDENCE":
        raise QualitySchemaError("Enhanced report must carry non-original evidence label.")
    return report


def validate_comparison_report(report: dict[str, Any]) -> dict[str, Any]:
    required = (
        "original_image_path",
        "original_image_sha256",
        "enhanced_image_path",
        "processing_timestamp",
        "quality_deltas",
        "florence_comparison",
        "evidence_warning",
    )
    missing = [k for k in required if k not in report]
    if missing:
        raise QualitySchemaError(f"Comparison report missing required key(s): {missing}")
    return report
