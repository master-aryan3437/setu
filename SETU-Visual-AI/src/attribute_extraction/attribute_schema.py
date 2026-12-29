"""Stage 3.1 schema definition and strict validator for visual attribute reports.

Every observable attribute is represented separately as:
    {
        "value": <str | None>,
        "confidence": <float | None>,   # Only populated if genuinely available
        "visibility": "clearly_visible" | "partially_visible" | "unclear" | "not_visible"
    }
"""

from __future__ import annotations

from typing import Any

VALID_VISIBILITY_STATES: frozenset[str] = frozenset(
    {"clearly_visible", "partially_visible", "unclear", "not_visible"}
)

REQUIRED_TOP_LEVEL_KEYS: tuple[str, ...] = (
    "image_id",
    "person_id",
    "source_crop",
    "model",
    "general_description",
    "clothing",
    "hair",
    "accessories",
    "posture",
    "other_observable_features",
    "image_quality",
    "uncertain_or_unobservable_attributes",
    "analysis_status",
)

CLOTHING_KEYS: tuple[str, ...] = (
    "upper_body_type",
    "style",
    "primary_colour",
    "secondary_colour",
    "patterns_and_designs",
    "sleeve_characteristics",
    "lower_body_type",
    "footwear",
    "distinctive_details",
)

HAIR_KEYS: tuple[str, ...] = (
    "colour",
    "hairstyle",
    "approximate_length",
)

ACCESSORY_KEYS: tuple[str, ...] = (
    "glasses",
    "watch",
    "backpack",
    "bag",
    "hat",
    "jewellery",
    "other",
)

POSTURE_KEYS: tuple[str, ...] = (
    "pose",
    "body_orientation",
    "objects_being_carried",
)

OTHER_FEATURE_KEYS: tuple[str, ...] = (
    "facial_hair",
    "distinguishing_details",
    "other_appearance_details",
)


class AttributeSchemaError(ValueError):
    """Raised when a Stage 3.1 attribute report violates the schema."""


def make_attr(
    value: str | None = None,
    visibility: str = "not_visible",
    confidence: float | None = None,
) -> dict[str, Any]:
    """Construct a validated attribute entry without fabricating confidence."""
    if visibility not in VALID_VISIBILITY_STATES:
        raise AttributeSchemaError(f"Invalid visibility state: {visibility!r}")
    clean_val = value.strip() if isinstance(value, str) and value.strip() else None
    if clean_val is None and visibility == "clearly_visible":
        visibility = "not_visible"
    return {
        "value": clean_val,
        "confidence": float(confidence) if confidence is not None else None,
        "visibility": visibility,
    }


def _validate_attr_entry(entry: Any, path: str) -> None:
    if not isinstance(entry, dict):
        raise AttributeSchemaError(f"Attribute '{path}' must be a dict.")
    for key in ("value", "confidence", "visibility"):
        if key not in entry:
            raise AttributeSchemaError(f"Attribute '{path}' missing key '{key}'.")
    if entry["value"] is not None and not isinstance(entry["value"], str):
        raise AttributeSchemaError(f"Attribute '{path}.value' must be str or null.")
    conf = entry["confidence"]
    if conf is not None:
        if not isinstance(conf, (int, float)) or not (0.0 <= float(conf) <= 1.0):
            raise AttributeSchemaError(
                f"Attribute '{path}.confidence' must be null or float in [0, 1]."
            )
    if entry["visibility"] not in VALID_VISIBILITY_STATES:
        raise AttributeSchemaError(
            f"Attribute '{path}.visibility' invalid: {entry['visibility']!r}"
        )


def validate_attribute_report(report: dict[str, Any]) -> dict[str, Any]:
    """Validate every section and attribute field of a Stage 3.1 report."""
    if not isinstance(report, dict):
        raise AttributeSchemaError(f"Report must be a dict, got {type(report).__name__}.")

    missing = [k for k in REQUIRED_TOP_LEVEL_KEYS if k not in report]
    if missing:
        raise AttributeSchemaError(f"Missing top-level key(s): {missing}")

    for key in ("image_id", "person_id", "source_crop", "analysis_status"):
        if not isinstance(report[key], str) or not report[key].strip():
            raise AttributeSchemaError(f"Field '{key}' must be a non-empty string.")

    model = report["model"]
    if not isinstance(model, dict) or not model.get("name") or not model.get("checkpoint"):
        raise AttributeSchemaError("Field 'model' must include 'name' and 'checkpoint'.")

    if report["general_description"] is not None and not isinstance(report["general_description"], str):
        raise AttributeSchemaError("Field 'general_description' must be str or null.")

    section_specs = (
        ("clothing", CLOTHING_KEYS),
        ("hair", HAIR_KEYS),
        ("accessories", ACCESSORY_KEYS),
        ("posture", POSTURE_KEYS),
        ("other_observable_features", OTHER_FEATURE_KEYS),
    )
    for section_name, expected_keys in section_specs:
        sec = report[section_name]
        if not isinstance(sec, dict):
            raise AttributeSchemaError(f"Section '{section_name}' must be a dict.")
        for k in expected_keys:
            if k not in sec:
                raise AttributeSchemaError(f"Section '{section_name}' missing key '{k}'.")
            _validate_attr_entry(sec[k], f"{section_name}.{k}")

    quality = report["image_quality"]
    if not isinstance(quality, dict):
        raise AttributeSchemaError("Field 'image_quality' must be a dict.")
    for k in ("visibility", "blur", "lighting"):
        if k not in quality or (quality[k] is not None and not isinstance(quality[k], str)):
            raise AttributeSchemaError(f"Field 'image_quality.{k}' must be str or null.")
    if not isinstance(quality.get("limitations"), list) or not all(
        isinstance(x, str) for x in quality["limitations"]
    ):
        raise AttributeSchemaError("Field 'image_quality.limitations' must be a list of strings.")

    unc = report["uncertain_or_unobservable_attributes"]
    if not isinstance(unc, list) or not all(isinstance(x, str) for x in unc):
        raise AttributeSchemaError(
            "Field 'uncertain_or_unobservable_attributes' must be a list of strings."
        )

    return report
