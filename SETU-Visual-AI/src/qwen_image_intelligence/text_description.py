"""Visible text observation normalizer (with future OCR integration interface)."""

from __future__ import annotations

from typing import Any, Callable

from .qwen_schema import make_observation

OCRBackendHook = Callable[[str], list[dict[str, Any]]]


def normalize_visible_text(raw_text_items: Any) -> list[dict[str, Any]]:
    """Normalize visible signboards, labels, posters, and documents."""
    if not isinstance(raw_text_items, list):
        return []

    out: list[dict[str, Any]] = []
    for item in raw_text_items:
        if isinstance(item, str):
            txt = item.strip()
            if txt:
                out.append(
                    make_observation(
                        description=txt,
                        evidence_category="partially_visible",
                        confidence=None,
                        uncertainty_notes="Vision-language reading; dedicated OCR not yet cross-checked.",
                        text=txt,
                        source_type="unspecified",
                    )
                )
            continue
        if not isinstance(item, dict):
            continue

        text_val = str(item.get("text") or item.get("description") or "").strip()
        if not text_val:
            continue
        source_type = str(item.get("source_type") or item.get("location") or "unspecified").strip()
        note = item.get("uncertainty_notes") or "Vision-language reading; verify against original pixels."
        out.append(
            make_observation(
                description=f"{text_val} ({source_type})" if source_type != "unspecified" else text_val,
                evidence_category=str(item.get("evidence_category") or "partially_visible"),
                confidence=None,
                uncertainty_notes=note,
                text=text_val,
                source_type=source_type,
            )
        )
    return out
