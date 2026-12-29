"""Uncertainty and image limitation normalizer for Qwen2.5-VL 3B."""

from __future__ import annotations

from typing import Any

from .qwen_schema import make_observation


def normalize_uncertainties(raw_items: Any) -> list[dict[str, Any]]:
    """Normalize uncertain interpretations separately from directly visible facts."""
    if not isinstance(raw_items, list):
        return []
    out: list[dict[str, Any]] = []
    for item in raw_items:
        if isinstance(item, str) and item.strip():
            out.append(
                make_observation(
                    description=item.strip(),
                    evidence_category="uncertain_interpretation",
                    confidence=None,
                    uncertainty_notes="Flagged as uncertain by model/parser.",
                )
            )
        elif isinstance(item, dict):
            desc = str(item.get("description") or item.get("item") or "").strip()
            if desc:
                out.append(
                    make_observation(
                        description=desc,
                        evidence_category="uncertain_interpretation",
                        confidence=None,
                        uncertainty_notes=item.get("uncertainty_notes") or item.get("reason"),
                    )
                )
    return out


def normalize_limitations(raw_items: Any) -> list[dict[str, Any]]:
    """Normalize image limitations (blur, occlusion, poor lighting, distance)."""
    if not isinstance(raw_items, list):
        return []
    out: list[dict[str, Any]] = []
    for item in raw_items:
        if isinstance(item, str) and item.strip():
            out.append(
                make_observation(
                    description=item.strip(),
                    evidence_category="directly_visible",
                    confidence=None,
                    uncertainty_notes=None,
                )
            )
        elif isinstance(item, dict):
            desc = str(item.get("description") or item.get("limitation") or "").strip()
            if desc:
                out.append(
                    make_observation(
                        description=desc,
                        evidence_category=str(item.get("evidence_category") or "directly_visible"),
                        confidence=None,
                        uncertainty_notes=item.get("uncertainty_notes"),
                        limitation_type=str(item.get("type") or "general").strip(),
                    )
                )
    return out
