"""Validated JSON schema for SETU Qwen2.5-VL 3B Image Intelligence."""

from __future__ import annotations

from typing import Any

ALLOWED_EVIDENCE_CATEGORIES: frozenset[str] = frozenset(
    {
        "directly_visible",
        "partially_visible",
        "uncertain_interpretation",
        "not_observable",
    }
)


class QwenSchemaError(ValueError):
    """Raised when a Qwen2.5-VL report fails schema or evidence integrity checks."""


def make_observation(
    description: str,
    evidence_category: str = "directly_visible",
    confidence: float | None = None,
    uncertainty_notes: str | None = None,
    **extra: Any,
) -> dict[str, Any]:
    """Build a standardized observation entry without fabricating confidence."""
    cat = evidence_category if evidence_category in ALLOWED_EVIDENCE_CATEGORIES else "uncertain_interpretation"
    entry: dict[str, Any] = {
        "description": str(description).strip(),
        "evidence_category": cat,
        # Never treat uncalibrated model text confidence as a real probability.
        "confidence": confidence if isinstance(confidence, (int, float)) and 0.0 <= float(confidence) <= 1.0 else None,
        "uncertainty_notes": str(uncertainty_notes).strip() if uncertainty_notes else None,
    }
    entry.update(extra)
    return entry


def validate_observation(entry: Any, path: str) -> None:
    if not isinstance(entry, dict):
        raise QwenSchemaError(f"'{path}' must be an object.")
    if not isinstance(entry.get("description"), str) or not entry["description"].strip():
        raise QwenSchemaError(f"'{path}.description' must be a non-empty string.")
    cat = entry.get("evidence_category")
    if cat not in ALLOWED_EVIDENCE_CATEGORIES:
        raise QwenSchemaError(
            f"'{path}.evidence_category' must be one of {sorted(ALLOWED_EVIDENCE_CATEGORIES)}, got {cat!r}."
        )
    conf = entry.get("confidence")
    if conf is not None:
        if not isinstance(conf, (int, float)) or not (0.0 <= float(conf) <= 1.0):
            raise QwenSchemaError(f"'{path}.confidence' must be null or in [0, 1], got {conf!r}.")
    if "uncertainty_notes" not in entry:
        raise QwenSchemaError(f"'{path}' missing 'uncertainty_notes'.")


def validate_qwen_report(report: dict[str, Any]) -> dict[str, Any]:
    """Validate the complete Qwen2.5-VL structured output report."""
    if not isinstance(report, dict):
        raise QwenSchemaError("Qwen report must be a dictionary.")

    required_top = (
        "model",
        "image_metadata",
        "scene",
        "people",
        "objects",
        "visible_text",
        "spatial_relationships",
        "observable_activities",
        "uncertainties",
        "limitations",
        "analysis_status",
    )
    for key in required_top:
        if key not in report:
            raise QwenSchemaError(f"Missing required top-level key: '{key}'.")

    if not isinstance(report["model"], str) or not report["model"].strip():
        raise QwenSchemaError("'model' must be a non-empty string.")
    if not isinstance(report["image_metadata"], dict):
        raise QwenSchemaError("'image_metadata' must be an object.")

    scene = report["scene"]
    if not isinstance(scene, dict):
        raise QwenSchemaError("'scene' must be an object.")
    for skey in ("environment", "description"):
        if not isinstance(scene.get(skey), str):
            raise QwenSchemaError(f"'scene.{skey}' must be a string.")

    for list_key in (
        "people",
        "objects",
        "visible_text",
        "spatial_relationships",
        "observable_activities",
        "uncertainties",
        "limitations",
    ):
        val = report[list_key]
        if not isinstance(val, list):
            raise QwenSchemaError(f"'{list_key}' must be a list.")
        for idx, item in enumerate(val):
            validate_observation(item, f"{list_key}[{idx}]")

    if not isinstance(report["analysis_status"], str) or not report["analysis_status"].strip():
        raise QwenSchemaError("'analysis_status' must be a non-empty string.")

    return report
