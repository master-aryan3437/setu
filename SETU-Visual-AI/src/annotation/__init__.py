"""SETU Visual AI annotation, selection, and cropping package."""

from .bounding_boxes import (
    BoundingBoxSelector,
    InvalidSelectionError,
    SelectionError,
    draw_selection_overlay,
    format_person_label,
)
from .cropper import CropError, crop_person

__all__ = [
    "BoundingBoxSelector",
    "CropError",
    "InvalidSelectionError",
    "SelectionError",
    "crop_person",
    "draw_selection_overlay",
    "format_person_label",
]
