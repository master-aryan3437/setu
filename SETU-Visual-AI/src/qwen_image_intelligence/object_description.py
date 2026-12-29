"""Object observation normalizer for Qwen2.5-VL 3B."""

from __future__ import annotations

from typing import Any

from .qwen_schema import make_observation


def normalize_objects(raw_objects: Any) -> list[dict[str, Any]]:
    """Normalize visible objects with colour, shape, position, and relationships."""
    if not isinstance(raw_objects, list):
        return []

    out: list[dict[str, Any]] = []
    for item in raw_objects:
        if isinstance(item, str):
            txt = item.strip()
            if txt:
                out.append(make_observation(txt, "directly_visible"))
            continue
        if not isinstance(item, dict):
            continue

        name = str(item.get("name") or item.get("object") or "").strip()
        desc = str(item.get("description") or name).strip()
        if not desc:
            continue

        raw_rels = item.get("relationships")
        if isinstance(raw_rels, list):
            rels_str = ", ".join(str(r).strip() for r in raw_rels if str(r).strip()) or None
        else:
            rels_str = str(raw_rels or "").strip() or None

        out.append(
            make_observation(
                description=desc,
                evidence_category=str(item.get("evidence_category") or "directly_visible"),
                confidence=None,
                uncertainty_notes=item.get("uncertainty_notes"),
                name=name or desc,
                colour=str(item.get("colour") or item.get("color") or "").strip() or None,
                shape=str(item.get("shape") or "").strip() or None,
                position=str(item.get("position") or "").strip() or None,
                relationships=rels_str,
            )
        )
    return out
