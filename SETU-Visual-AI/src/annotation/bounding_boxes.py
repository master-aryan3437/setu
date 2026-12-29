"""Interactive person selection and bounding-box highlight utilities.

Operates on a copy of the original photograph so the source image is never
modified. Sequential human-readable labels ("Person 1", "Person 2", ...) map
directly to YOLOv11 detection IDs ("PERSON_001", "PERSON_002", ...).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import cv2
import numpy as np


class SelectionError(RuntimeError):
    """Base exception for Stage 2 selection and overlay failures."""


class InvalidSelectionError(SelectionError, ValueError):
    """Raised when a requested person ID does not match available detections."""


def format_person_label(person: dict[str, Any], index: int | None = None) -> str:
    """Return human-readable label like 'Person 1' for a detection dict."""
    person_id = str(person.get("person_id", ""))
    if person_id.startswith("PERSON_") and person_id[7:].isdigit():
        return f"Person {int(person_id[7:])}"
    if index is not None:
        return f"Person {index}"
    return person_id or "Person"


def load_image_bgr(image_path: str | Path) -> np.ndarray:
    """Load an image in BGR order using Unicode-safe file reading."""
    path = Path(image_path).expanduser().resolve()
    if not path.is_file():
        raise SelectionError(f"Original image not found: {path}")
    raw = np.fromfile(str(path), dtype=np.uint8)
    image = cv2.imdecode(raw, cv2.IMREAD_COLOR)
    if image is None or image.size == 0:
        raise SelectionError(f"Unable to decode image: {path}")
    return image


def _draw_labeled_box(
    canvas: np.ndarray,
    bbox: dict[str, int],
    label: str,
    color: tuple[int, int, int],
    thickness: int,
    font_scale: float,
    text_thickness: int,
    fill_alpha: float = 0.0,
) -> None:
    """Draw a high-contrast bounding box and label pill onto `canvas`."""
    h, w = canvas.shape[:2]
    x1 = max(0, min(w - 1, int(bbox["x1"])))
    y1 = max(0, min(h - 1, int(bbox["y1"])))
    x2 = max(x1 + 1, min(w, int(bbox["x2"])))
    y2 = max(y1 + 1, min(h, int(bbox["y2"])))

    if fill_alpha > 0.0:
        overlay = canvas.copy()
        cv2.rectangle(overlay, (x1, y1), (x2, y2), color, -1)
        cv2.addWeighted(overlay, fill_alpha, canvas, 1.0 - fill_alpha, 0, canvas)

    cv2.rectangle(canvas, (x1, y1), (x2, y2), color, thickness)

    font = cv2.FONT_HERSHEY_SIMPLEX
    (tw, th), baseline = cv2.getTextSize(label, font, font_scale, text_thickness)
    pad_x = max(6, int(round(font_scale * 8)))
    pad_y = max(4, int(round(font_scale * 6)))

    top_y = y1 - th - baseline - pad_y * 2
    if top_y < 0:
        top_y = min(h - th - baseline - pad_y * 2, y1 + 2)
    top_y = max(0, top_y)
    right_x = min(w, x1 + tw + pad_x * 2)

    cv2.rectangle(canvas, (x1, top_y), (right_x, top_y + th + baseline + pad_y * 2), color, -1)
    cv2.putText(
        canvas,
        label,
        (x1 + pad_x, top_y + th + pad_y),
        font,
        font_scale,
        (255, 255, 255),
        text_thickness,
        cv2.LINE_AA,
    )


def draw_selection_overlay(
    image_path: str | Path,
    people: list[dict[str, Any]],
    selected_person_id: str | None = None,
) -> np.ndarray:
    """Render numbered boxes on a copy of the image, highlighting one selection.

    Returns an RGB numpy array suitable for Streamlit display or encoding.
    """
    canvas = load_image_bgr(image_path)
    h, w = canvas.shape[:2]
    scale_unit = max(h, w) / 1000.0

    # Unselected boxes first so the selected highlight sits clearly on top.
    ordered: list[tuple[int, dict[str, Any], bool]] = []
    for idx, person in enumerate(people, start=1):
        is_sel = selected_person_id is not None and person.get("person_id") == selected_person_id
        ordered.append((idx, person, is_sel))
    ordered.sort(key=lambda item: item[2])

    for idx, person, is_sel in ordered:
        display_name = format_person_label(person, idx)
        conf = float(person.get("confidence", 0.0))
        if is_sel:
            label = f"{display_name} [SELECTED] {conf:.2f}"
            _draw_labeled_box(
                canvas,
                person["bounding_box"],
                label,
                color=(20, 124, 242),  # High-contrast saffron-orange (BGR)
                thickness=max(4, int(round(3.8 * scale_unit))),
                font_scale=max(0.62, round(0.58 * scale_unit, 2)),
                text_thickness=max(2, int(round(1.6 * scale_unit))),
                fill_alpha=0.14,
            )
        else:
            label = f"{display_name} ({conf:.2f})"
            _draw_labeled_box(
                canvas,
                person["bounding_box"],
                label,
                color=(107, 45, 11),  # Deep civic navy (BGR)
                thickness=max(2, int(round(2.2 * scale_unit))),
                font_scale=max(0.52, round(0.48 * scale_unit, 2)),
                text_thickness=max(1, int(round(1.3 * scale_unit))),
                fill_alpha=0.0,
            )

    return cv2.cvtColor(canvas, cv2.COLOR_BGR2RGB)


class BoundingBoxSelector:
    """Manages validated reviewer selection across detected person boxes."""

    def __init__(self, people: list[dict[str, Any]]) -> None:
        self.people: list[dict[str, Any]] = list(people)
        self._by_id: dict[str, dict[str, Any]] = {}
        self.labels: dict[str, str] = {}

        for idx, person in enumerate(self.people, start=1):
            pid = str(person.get("person_id", "")).strip()
            if not pid:
                raise SelectionError("Detection entry is missing 'person_id'.")
            if pid in self._by_id:
                raise SelectionError(f"Duplicate person_id encountered: {pid}")
            self._by_id[pid] = person
            self.labels[pid] = format_person_label(person, idx)

    def available_ids(self) -> list[str]:
        """Return ordered person IDs available for selection."""
        return [str(p["person_id"]) for p in self.people]

    def get_person(self, person_id: str) -> dict[str, Any]:
        """Return the validated detection entry for `person_id`."""
        pid = str(person_id or "").strip()
        if pid not in self._by_id:
            raise InvalidSelectionError(
                f"Invalid selection '{person_id}'. "
                f"Available person IDs: {self.available_ids()}"
            )
        return self._by_id[pid]

    def get_label(self, person_id: str) -> str:
        """Return human-readable label ('Person 1', ...) for a valid ID."""
        self.get_person(person_id)
        return self.labels[person_id]

    def select_boxes(
        self,
        image_path: str | Path,
        selected_person_ids: list[str],
    ) -> list[dict[str, Any]]:
        """Validate and return one or more selected person entries."""
        _ = Path(image_path)  # Retained for clean interface compatibility.
        return [self.get_person(pid) for pid in selected_person_ids]

    def render_overlay(
        self,
        image_path: str | Path,
        selected_person_id: str | None = None,
    ) -> np.ndarray:
        """Render numbered bounding boxes highlighting `selected_person_id`."""
        if selected_person_id is not None:
            self.get_person(selected_person_id)
        return draw_selection_overlay(
            image_path=image_path,
            people=self.people,
            selected_person_id=selected_person_id,
        )
