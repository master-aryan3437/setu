"""Spatial relationship normalizer for Qwen2.5-VL 3B."""

from __future__ import annotations

from typing import Any

from .qwen_schema import make_observation


def normalize_spatial_relationships(raw_rels: Any) -> list[dict[str, Any]]:
    """Normalize relative spatial relationships (e.g., person beside vehicle)."""
    if not isinstance(raw_rels, list):
        return []

    out: list[dict[str, Any]] = []
    for item in raw_rels:
        if isinstance(item, str):
            txt = item.strip()
            if txt:
                out.append(make_observation(txt, "directly_visible"))
            continue
        if not isinstance(item, dict):
            continue

        desc = str(item.get("description") or "").strip()
        subj = str(item.get("subject") or "").strip()
        rel = str(item.get("relation") or item.get("relationship") or "").strip()
        obj = str(item.get("object") or item.get("target") or "").strip()
        if not desc and subj and rel and obj:
            desc = f"{subj} {rel} {obj}"
        if not desc:
            continue

        out.append(
            make_observation(
                description=desc,
                evidence_category=str(item.get("evidence_category") or "directly_visible"),
                confidence=None,
                uncertainty_notes=item.get("uncertainty_notes"),
                subject=subj or None,
                relation=rel or None,
                target=obj or None,
            )
        )
    return out
