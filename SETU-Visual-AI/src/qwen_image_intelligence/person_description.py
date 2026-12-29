"""Non-biometric person observation normalizer for Qwen2.5-VL 3B."""

from __future__ import annotations

from typing import Any

from .qwen_schema import make_observation


def normalize_people(raw_people: Any) -> list[dict[str, Any]]:
    """Normalize visible person observations without sensitive/identity inference."""
    if not isinstance(raw_people, list):
        return []

    people: list[dict[str, Any]] = []
    for idx, item in enumerate(raw_people, start=1):
        if isinstance(item, str):
            txt = item.strip()
            if txt:
                people.append(make_observation(txt, "directly_visible", None, None, person_label=f"Person {idx}"))
            continue
        if not isinstance(item, dict):
            continue

        desc = str(item.get("description") or "").strip()
        clothing = str(item.get("clothing") or "").strip()
        colours = item.get("clothing_colours") if isinstance(item.get("clothing_colours"), list) else []
        patterns = item.get("clothing_patterns") if isinstance(item.get("clothing_patterns"), list) else []
        accessories = item.get("accessories") if isinstance(item.get("accessories"), list) else []
        hairstyle = str(item.get("hairstyle") or "").strip()
        posture = str(item.get("posture") or "").strip()
        activity = str(item.get("activity") or "").strip()
        apparent_age = str(item.get("apparent_age_range") or "").strip() or None

        if not desc:
            parts = [p for p in (clothing, hairstyle, posture, activity) if p]
            desc = "; ".join(parts) if parts else f"Visible person {idx}"

        cat = str(item.get("evidence_category") or "directly_visible").strip()
        notes = item.get("uncertainty_notes")

        people.append(
            make_observation(
                description=desc,
                evidence_category=cat,
                confidence=None,
                uncertainty_notes=notes,
                person_label=str(item.get("person_label") or f"Person {idx}"),
                apparent_age_range=apparent_age,
                clothing=clothing or None,
                clothing_colours=[str(c).strip() for c in colours if str(c).strip()],
                clothing_patterns=[str(p).strip() for p in patterns if str(p).strip()],
                accessories=[str(a).strip() for a in accessories if str(a).strip()],
                hairstyle=hairstyle or None,
                posture=posture or None,
                activity=activity or None,
            )
        )
    return people
