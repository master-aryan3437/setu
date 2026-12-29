"""Structured JSON report generation for SETU Visual AI.

Handles Stage 1 detection reports and Stage 2 interactive person-selection
reports. Full visual attribute reports (Florence-2) remain deferred.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any


class VisualReportGenerator:
    """Writer for detection and person-selection JSON reports."""

    @staticmethod
    def _write_json(payload: dict[str, Any], output_path: str | Path) -> Path:
        destination = Path(output_path).expanduser().resolve()
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        return destination

    @staticmethod
    def save_detection_report(
        report: dict[str, Any],
        output_path: str | Path,
    ) -> Path:
        """Persist a Stage 1 YOLOv11 detection dictionary as UTF-8 JSON."""
        return VisualReportGenerator._write_json(report, output_path)

    @staticmethod
    def build_selection_report(
        original_image_path: str | Path,
        image_width: int,
        image_height: int,
        selected_person: dict[str, Any],
        selected_person_label: str,
        crop_path: str | Path,
        selection_status: str = "selected",
        total_people_detected: int | None = None,
        device: str | None = None,
        imgsz: int | None = None,
    ) -> dict[str, Any]:
        """Build a standardized Stage 2 person-selection report dictionary."""
        bbox = selected_person["bounding_box"]
        report: dict[str, Any] = {
            "original_image_path": str(Path(original_image_path).expanduser().resolve()),
            "image_dimensions": {
                "width": int(image_width),
                "height": int(image_height),
            },
            "selected_person_id": str(selected_person["person_id"]),
            "selected_person_label": str(selected_person_label),
            "class_name": str(selected_person["class"]),
            "confidence": round(float(selected_person["confidence"]), 4),
            "bounding_box": {
                "x1": int(bbox["x1"]),
                "y1": int(bbox["y1"]),
                "x2": int(bbox["x2"]),
                "y2": int(bbox["y2"]),
            },
            "selected_crop_path": str(Path(crop_path).expanduser().resolve()),
            "selection_timestamp": datetime.now().astimezone().isoformat(timespec="seconds"),
            "selection_status": str(selection_status),
        }
        if total_people_detected is not None:
            report["total_people_detected"] = int(total_people_detected)
        if device is not None:
            report["device"] = str(device)
        if imgsz is not None:
            report["imgsz"] = int(imgsz)
        return report

    @staticmethod
    def save_selection_report(
        report: dict[str, Any],
        output_path: str | Path,
    ) -> Path:
        """Persist a Stage 2 person-selection report inside `outputs/selection_reports/`."""
        return VisualReportGenerator._write_json(report, output_path)

    def build_attribute_report(self, *args: Any, **kwargs: Any) -> dict[str, Any]:
        """Generate full visual attribute report (not yet implemented)."""
        raise NotImplementedError(
            "Full visual attribute report generation will be implemented after "
            "Stage 2 validation and Florence-2 integration."
        )
