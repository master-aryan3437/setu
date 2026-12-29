"""Main orchestrator for Qwen2.5-VL 3B image understanding (single & batch)."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

from .qwen_config import (
    DEFAULT_MAX_IMAGE_EDGE,
    DEFAULT_OLLAMA_HOST,
    DEFAULT_QWEN_MODEL,
    DEFAULT_REQUEST_TIMEOUT_SEC,
    QWEN_REPORTS_DIR,
    SUPPORTED_IMAGE_EXTENSIONS,
)
from .qwen_manager import QwenImageError, QwenManager
from .response_parser import parse_qwen_response
from .text_description import OCRBackendHook

SYSTEM_PROMPT = (
    "You are an objective visual analysis assistant for SETU. "
    "Describe ONLY what is directly observable in the photograph. "
    "NEVER infer identity, ethnicity, religion, personality, or criminality. "
    "NEVER invent missing details. Separate directly visible facts from uncertain "
    "interpretations, and return strictly valid JSON matching the requested schema."
)

USER_PROMPT = """Analyze this photograph and return ONLY a valid JSON object (keep values concise):
{
  "scene": {
    "environment": "indoor",
    "description": "concise factual description of the overall scene",
    "buildings_and_surroundings": [],
    "roads_and_locations": [],
    "vehicles": [],
    "furniture_and_objects": [],
    "evidence_category": "directly_visible",
    "uncertainty_notes": null
  },
  "people": [
    {
      "person_label": "Person 1",
      "description": "factual appearance description",
      "apparent_age_range": null,
      "clothing": "",
      "clothing_colours": [],
      "clothing_patterns": [],
      "accessories": [],
      "hairstyle": "",
      "posture": "",
      "activity": "",
      "evidence_category": "directly_visible",
      "uncertainty_notes": null
    }
  ],
  "objects": [
    {
      "name": "",
      "description": "",
      "colour": null,
      "shape": null,
      "position": null,
      "relationships": null,
      "evidence_category": "directly_visible",
      "uncertainty_notes": null
    }
  ],
  "visible_text": [
    {
      "text": "",
      "source_type": "badge",
      "evidence_category": "partially_visible",
      "uncertainty_notes": "if blurry or partial, explain"
    }
  ],
  "spatial_relationships": [
    {
      "subject": "",
      "relation": "",
      "object": "",
      "description": "",
      "evidence_category": "directly_visible",
      "uncertainty_notes": null
    }
  ],
  "observable_activities": [
    {
      "description": "",
      "evidence_category": "directly_visible",
      "uncertainty_notes": null
    }
  ],
  "uncertainties": [],
  "limitations": []
}
Allowed evidence_category values: directly_visible, partially_visible, uncertain_interpretation, not_observable. Return [] for empty lists."""


def _unique_path(directory: Path, stem: str, suffix: str) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    candidate = directory / f"{stem}{suffix}"
    if not candidate.exists():
        return candidate
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    candidate = directory / f"{stem}_{stamp}{suffix}"
    counter = 1
    while candidate.exists():
        candidate = directory / f"{stem}_{stamp}_{counter}{suffix}"
        counter += 1
    return candidate


class QwenImageAnalyzer:
    """High-level Qwen2.5-VL 3B analyzer supporting single images and batches."""

    def __init__(
        self,
        model_name: str = DEFAULT_QWEN_MODEL,
        host: str = DEFAULT_OLLAMA_HOST,
        timeout_sec: float = DEFAULT_REQUEST_TIMEOUT_SEC,
        max_image_edge: int = DEFAULT_MAX_IMAGE_EDGE,
        report_dir: str | Path | None = None,
        ocr_hook: OCRBackendHook | None = None,
    ) -> None:
        self.manager = QwenManager(
            model_name=model_name,
            host=host,
            timeout_sec=timeout_sec,
            max_image_edge=max_image_edge,
        )
        self.report_dir = Path(report_dir).expanduser().resolve() if report_dir else QWEN_REPORTS_DIR
        self.ocr_hook = ocr_hook

    def is_available(self) -> tuple[bool, str]:
        return self.manager.is_available()

    def unload_model(self) -> None:
        self.manager.unload_model()

    def save_report(self, report: dict[str, Any], image_stem: str) -> Path:
        out_path = _unique_path(self.report_dir, f"{image_stem}_qwen25vl_report", ".json")
        out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        return out_path

    def analyze_image(
        self,
        image_path: str | Path,
        save_report: bool = True,
        unload_after: bool = False,
    ) -> dict[str, Any]:
        """Analyze a single photograph locally via Qwen2.5-VL 3B."""
        b64, metadata = self.manager.prepare_image_payload(image_path)
        raw_text, runtime_metrics = self.manager.chat_with_image(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=USER_PROMPT,
            image_base64=b64,
        )
        if unload_after:
            self.manager.unload_model()

        report = parse_qwen_response(
            raw_text=raw_text,
            model_name=self.manager.model_name,
            image_metadata=metadata,
            runtime_metrics=runtime_metrics,
        )

        # Future OCR integration hook (kept clean & optional)
        if self.ocr_hook is not None:
            try:
                report["ocr_hook_results"] = self.ocr_hook(metadata["source_path"])
            except Exception as exc:
                report["ocr_hook_error"] = str(exc)

        report["timestamp"] = datetime.now().astimezone().isoformat(timespec="seconds")

        if save_report:
            saved = self.save_report(report, Path(metadata["source_path"]).stem)
            report["report_path"] = str(saved)

        return report

    def analyze_batch(
        self,
        inputs: str | Path | Iterable[str | Path],
        save_reports: bool = True,
        unload_after: bool = True,
    ) -> list[dict[str, Any]]:
        """Analyze a directory or iterable of photographs sequentially."""
        paths: list[Path] = []
        if isinstance(inputs, (str, Path)):
            root = Path(inputs).expanduser().resolve()
            if root.is_dir():
                paths = [
                    p for p in sorted(root.iterdir())
                    if p.is_file() and p.suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS
                ]
            elif root.is_file():
                paths = [root]
            else:
                raise QwenImageError(f"Batch input path not found: {root}")
        else:
            paths = [Path(p).expanduser().resolve() for p in inputs]

        results: list[dict[str, Any]] = []
        for idx, img_path in enumerate(paths):
            is_last = idx == len(paths) - 1
            try:
                rep = self.analyze_image(
                    img_path,
                    save_report=save_reports,
                    unload_after=(unload_after and is_last),
                )
                results.append(rep)
            except Exception as exc:
                results.append(
                    {
                        "model": self.manager.model_name,
                        "image_metadata": {"source_path": str(img_path)},
                        "analysis_status": "failed",
                        "error": str(exc),
                    }
                )
        return results
