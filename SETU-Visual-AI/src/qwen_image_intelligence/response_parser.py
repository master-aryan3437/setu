"""Robust JSON response parser for Qwen2.5-VL 3B structured outputs."""

from __future__ import annotations

import json
import re
from typing import Any

from .object_description import normalize_objects
from .person_description import normalize_people
from .qwen_config import HUMAN_VERIFICATION_WARNING, PRIVACY_NOTICE
from .qwen_schema import make_observation, validate_qwen_report
from .scene_analyzer import normalize_scene
from .spatial_relationships import normalize_spatial_relationships
from .text_description import normalize_visible_text
from .uncertainty_analyzer import normalize_limitations, normalize_uncertainties


def _extract_json_block(raw_text: str) -> dict[str, Any] | None:
    """Extract the first valid JSON object from raw model text (handles ```json fences)."""
    text = (raw_text or "").strip()
    if not text:
        return None

    # Strip markdown code fences if present
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, flags=re.DOTALL | re.IGNORECASE)
    candidates = [fenced.group(1)] if fenced else []
    candidates.append(text)

    first_brace = text.find("{")
    last_brace = text.rfind("}")
    if first_brace != -1 and last_brace > first_brace:
        candidates.append(text[first_brace : last_brace + 1])

    for cand in candidates:
        try:
            parsed = json.loads(cand)
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            continue
    return None


def _normalize_activities(raw_activities: Any) -> list[dict[str, Any]]:
    if not isinstance(raw_activities, list):
        return []
    out: list[dict[str, Any]] = []
    for item in raw_activities:
        if isinstance(item, str) and item.strip():
            out.append(make_observation(item.strip(), "directly_visible"))
        elif isinstance(item, dict):
            desc = str(item.get("description") or item.get("activity") or "").strip()
            if desc:
                out.append(
                    make_observation(
                        description=desc,
                        evidence_category=str(item.get("evidence_category") or "directly_visible"),
                        confidence=None,
                        uncertainty_notes=item.get("uncertainty_notes"),
                    )
                )
    return out


def parse_qwen_response(
    raw_text: str,
    model_name: str,
    image_metadata: dict[str, Any],
    runtime_metrics: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Parse raw Qwen2.5-VL output into a validated SETU Qwen report."""
    cleaned_raw = (raw_text or "").strip()
    if not cleaned_raw:
        report = {
            "model": model_name,
            "image_metadata": image_metadata,
            "scene": {
                "environment": "unknown",
                "description": "",
                "buildings_and_surroundings": [],
                "roads_and_locations": [],
                "vehicles": [],
                "furniture_and_objects": [],
                "evidence_category": "not_observable",
                "uncertainty_notes": "Model returned an empty response.",
            },
            "people": [],
            "objects": [],
            "visible_text": [],
            "spatial_relationships": [],
            "observable_activities": [],
            "uncertainties": [
                make_observation(
                    "Model returned an empty response; no visual attributes could be extracted.",
                    "uncertain_interpretation",
                    None,
                    "Re-run or inspect the original photograph manually.",
                )
            ],
            "limitations": [],
            "runtime_metrics": runtime_metrics or {},
            "human_verification_required": True,
            "human_verification_warning": HUMAN_VERIFICATION_WARNING,
            "privacy_notice": PRIVACY_NOTICE,
            "analysis_status": "completed_empty_response",
        }
        return validate_qwen_report(report)

    parsed = _extract_json_block(cleaned_raw)
    if parsed is None:
        # Preserve non-JSON text honestly as an uncertain scene description rather than inventing fields
        report = {
            "model": model_name,
            "image_metadata": image_metadata,
            "scene": {
                "environment": "unknown",
                "description": cleaned_raw,
                "buildings_and_surroundings": [],
                "roads_and_locations": [],
                "vehicles": [],
                "furniture_and_objects": [],
                "evidence_category": "uncertain_interpretation",
                "uncertainty_notes": "Model did not return valid JSON; raw text preserved without fabricating structured fields.",
            },
            "people": [],
            "objects": [],
            "visible_text": [],
            "spatial_relationships": [],
            "observable_activities": [],
            "uncertainties": [
                make_observation(
                    "Structured JSON parsing failed; raw response placed in scene.description for human review.",
                    "uncertain_interpretation",
                    None,
                    "Non-JSON response from vision-language model.",
                )
            ],
            "limitations": [],
            "runtime_metrics": runtime_metrics or {},
            "human_verification_required": True,
            "human_verification_warning": HUMAN_VERIFICATION_WARNING,
            "privacy_notice": PRIVACY_NOTICE,
            "analysis_status": "completed_unstructured_fallback",
        }
        return validate_qwen_report(report)

    report = {
        "model": model_name,
        "image_metadata": image_metadata,
        "scene": normalize_scene(parsed.get("scene")),
        "people": normalize_people(parsed.get("people")),
        "objects": normalize_objects(parsed.get("objects")),
        "visible_text": normalize_visible_text(parsed.get("visible_text")),
        "spatial_relationships": normalize_spatial_relationships(parsed.get("spatial_relationships")),
        "observable_activities": _normalize_activities(parsed.get("observable_activities")),
        "uncertainties": normalize_uncertainties(parsed.get("uncertainties")),
        "limitations": normalize_limitations(parsed.get("limitations")),
        "runtime_metrics": runtime_metrics or {},
        "human_verification_required": True,
        "human_verification_warning": HUMAN_VERIFICATION_WARNING,
        "privacy_notice": PRIVACY_NOTICE,
        "analysis_status": "completed",
    }
    return validate_qwen_report(report)
