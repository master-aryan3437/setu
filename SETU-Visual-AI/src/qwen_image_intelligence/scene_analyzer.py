"""Scene normalization helpers for Qwen2.5-VL 3B image understanding."""

from __future__ import annotations

from typing import Any

from .qwen_schema import ALLOWED_EVIDENCE_CATEGORIES


def normalize_scene(raw_scene: Any) -> dict[str, Any]:
    """Normalize overall scene fields from parsed Qwen JSON."""
    if not isinstance(raw_scene, dict):
        raw_scene = {}

    env = str(raw_scene.get("environment") or "unknown").strip()
    desc = str(raw_scene.get("description") or "").strip()
    cat = str(raw_scene.get("evidence_category") or ("directly_visible" if desc else "not_observable")).strip()
    if cat not in ALLOWED_EVIDENCE_CATEGORIES:
        cat = "uncertain_interpretation"

    def _str_list(val: Any) -> list[str]:
        if isinstance(val, list):
            return [str(x).strip() for x in val if str(x).strip()]
        if isinstance(val, str) and val.strip():
            return [val.strip()]
        return []

    return {
        "environment": env,
        "description": desc,
        "buildings_and_surroundings": _str_list(raw_scene.get("buildings_and_surroundings")),
        "roads_and_locations": _str_list(raw_scene.get("roads_and_locations")),
        "vehicles": _str_list(raw_scene.get("vehicles")),
        "furniture_and_objects": _str_list(raw_scene.get("furniture_and_objects")),
        "evidence_category": cat,
        "uncertainty_notes": str(raw_scene.get("uncertainty_notes")).strip()
        if raw_scene.get("uncertainty_notes")
        else None,
    }
