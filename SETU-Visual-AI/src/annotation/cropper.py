"""Person cropping module using original image coordinates.

Always reads from the untouched original photograph and saves cropped images
inside `outputs/person_crops/` without altering the source file.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import cv2
import numpy as np


class CropError(RuntimeError):
    """Raised when cropping a selected person bounding box fails."""


def _validate_and_clip_bbox(
    bbox: dict[str, Any], width: int, height: int
) -> tuple[int, int, int, int]:
    required = ("x1", "y1", "x2", "y2")
    if not isinstance(bbox, dict) or any(k not in bbox for k in required):
        raise CropError(
            f"Bounding box must contain {required}, got: {bbox!r}"
        )
    try:
        x1 = int(round(float(bbox["x1"])))
        y1 = int(round(float(bbox["y1"])))
        x2 = int(round(float(bbox["x2"])))
        y2 = int(round(float(bbox["y2"])))
    except (TypeError, ValueError) as exc:
        raise CropError(f"Non-numeric bounding box coordinates: {bbox!r}") from exc

    x1 = max(0, min(width - 1, x1))
    y1 = max(0, min(height - 1, y1))
    x2 = max(0, min(width, x2))
    y2 = max(0, min(height, y2))

    if x2 <= x1 or y2 <= y1:
        raise CropError(
            f"Invalid/empty crop region after clipping to ({width}x{height}): "
            f"({x1}, {y1}, {x2}, {y2})"
        )
    return x1, y1, x2, y2


def crop_person(
    image_path: str | Path,
    person: dict[str, Any],
    output_dir: str | Path | None = None,
    output_name: str | None = None,
) -> dict[str, Any]:
    """Crop the selected person from the original photograph and save to disk.

    Returns a dictionary containing `crop_path`, `crop_width`, `crop_height`,
    and the clipped `bounding_box` coordinates used.
    """
    source_path = Path(image_path).expanduser().resolve()
    if not source_path.is_file():
        raise CropError(f"Original image does not exist: {source_path}")

    person_id = str(person.get("person_id", "")).strip()
    if not person_id:
        raise CropError("Selected person record is missing 'person_id'.")

    try:
        raw = np.fromfile(str(source_path), dtype=np.uint8)
        image = cv2.imdecode(raw, cv2.IMREAD_COLOR)
    except Exception as exc:
        raise CropError(f"Failed to read original image '{source_path}': {exc}") from exc

    if image is None or image.size == 0:
        raise CropError(f"Original image could not be decoded: {source_path}")

    height, width = image.shape[:2]
    x1, y1, x2, y2 = _validate_and_clip_bbox(person.get("bounding_box", {}), width, height)
    crop = image[y1:y2, x1:x2]
    if crop.size == 0:
        raise CropError(f"Resulting crop is empty for {person_id}.")

    target_dir = (
        Path(output_dir).expanduser().resolve()
        if output_dir is not None
        else Path(__file__).resolve().parents[2] / "outputs" / "person_crops"
    )
    target_dir.mkdir(parents=True, exist_ok=True)

    ext = source_path.suffix.lower() if source_path.suffix.lower() in {".jpg", ".jpeg", ".png", ".bmp", ".webp"} else ".jpg"
    filename = output_name if output_name else f"{source_path.stem}_{person_id}{ext}"
    crop_path = target_dir / filename

    encode_params: list[int] = []
    if ext in {".jpg", ".jpeg"}:
        encode_params = [cv2.IMWRITE_JPEG_QUALITY, 95]

    ok, encoded = cv2.imencode(ext, crop, encode_params)
    if not ok:
        raise CropError(f"Failed to encode crop image for {crop_path}.")
    encoded.tofile(str(crop_path))

    crop_h, crop_w = crop.shape[:2]
    return {
        "crop_path": str(crop_path),
        "crop_width": int(crop_w),
        "crop_height": int(crop_h),
        "bounding_box": {"x1": x1, "y1": y1, "x2": x2, "y2": y2},
    }
