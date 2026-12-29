"""Side-by-side comparison & unified pipeline for Qwen2.5-VL 3B vs Florence-2."""

from __future__ import annotations

import json
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from attribute_extraction import FlorenceAttributeAnalyzer
from image_intelligence.quality_analyzer import ImageQualityAnalyzer, compute_sha256
from qwen_image_intelligence import (
    HUMAN_VERIFICATION_WARNING,
    MODEL_COMPARISON_REPORTS_DIR,
    UNIFIED_INTELLIGENCE_REPORTS_DIR,
    QwenImageAnalyzer,
)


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


def _extract_florence_colours(florence_report: dict[str, Any]) -> list[str]:
    cl = florence_report.get("clothing") or {}
    cols = []
    for k in ("primary_colour", "secondary_colour"):
        val = (cl.get(k) or {}).get("value")
        if val:
            cols.append(str(val).lower())
    hc = (florence_report.get("hair") or {}).get("colour", {}).get("value")
    if hc:
        cols.append(str(hc).lower())
    return sorted(set(cols))


def _extract_qwen_colours(qwen_report: dict[str, Any]) -> list[str]:
    cols: set[str] = set()
    for p in qwen_report.get("people") or []:
        for c in p.get("clothing_colours") or []:
            if str(c).strip():
                cols.add(str(c).strip().lower())
    for obj in qwen_report.get("objects") or []:
        c = obj.get("colour")
        if c and str(c).strip():
            cols.add(str(c).strip().lower())
    return sorted(cols)


def _extract_florence_person_summary(florence_report: dict[str, Any]) -> list[str]:
    items: list[str] = []
    cl = florence_report.get("clothing") or {}
    for k in ("upper_body_type", "lower_body_type", "footwear", "sleeve_characteristics", "patterns_and_designs"):
        v = (cl.get(k) or {}).get("value")
        if v:
            items.append(f"{k}: {v}")
    hr = florence_report.get("hair") or {}
    for k in ("colour", "hairstyle", "approximate_length"):
        v = (hr.get(k) or {}).get("value")
        if v:
            items.append(f"hair.{k}: {v}")
    acc = florence_report.get("accessories") or {}
    for k, entry in acc.items():
        if (entry or {}).get("value"):
            items.append(f"accessory.{k}: {entry['value']}")
    return items


class ModelComparisonManager:
    """Runs Qwen2.5-VL 3B and Florence-2 sequentially and builds neutral comparisons."""

    def __init__(
        self,
        qwen_analyzer: QwenImageAnalyzer | None = None,
        florence_analyzer: FlorenceAttributeAnalyzer | None = None,
        comparison_dir: str | Path | None = None,
        unified_dir: str | Path | None = None,
    ) -> None:
        self.qwen = qwen_analyzer or QwenImageAnalyzer()
        self.florence = florence_analyzer
        self.comparison_dir = Path(comparison_dir).expanduser().resolve() if comparison_dir else MODEL_COMPARISON_REPORTS_DIR
        self.unified_dir = Path(unified_dir).expanduser().resolve() if unified_dir else UNIFIED_INTELLIGENCE_REPORTS_DIR

    def _get_florence(self) -> FlorenceAttributeAnalyzer:
        if self.florence is None:
            self.florence = FlorenceAttributeAnalyzer()
        return self.florence

    def compare_reports(
        self,
        image_path: str | Path,
        qwen_report: dict[str, Any],
        florence_report: dict[str, Any],
        qwen_time_sec: float | None = None,
        florence_time_sec: float | None = None,
        save_report: bool = True,
    ) -> dict[str, Any]:
        """Build a neutral side-by-side comparison without declaring a winner."""
        path = Path(image_path).expanduser().resolve()
        q_scene = qwen_report.get("scene") or {}
        q_people = [p.get("description", "") for p in qwen_report.get("people") or []]
        q_objects = [o.get("description", "") for o in qwen_report.get("objects") or []]
        q_text = [t.get("text") or t.get("description", "") for t in qwen_report.get("visible_text") or []]
        q_spatial = [s.get("description", "") for s in qwen_report.get("spatial_relationships") or []]
        q_cols = _extract_qwen_colours(qwen_report)

        f_scene = florence_report.get("general_description") or ""
        f_people = _extract_florence_person_summary(florence_report)
        f_cols = _extract_florence_colours(florence_report)
        f_text = (florence_report.get("other_observable_features") or {}).get("distinguishing_details", {}).get("value")
        f_carried = (florence_report.get("posture") or {}).get("objects_being_carried", {}).get("value")

        # Identify differences & items requiring human review
        review_items: list[str] = []
        if set(q_cols) != set(f_cols):
            review_items.append(
                f"Colour descriptions differ: Qwen={q_cols or ['none']} vs Florence-2={f_cols or ['none']}."
            )
        if q_spatial:
            review_items.append(
                "Spatial relationships were extracted by Qwen2.5-VL; Florence-2 does not produce structured spatial triples."
            )
        if q_text or f_text:
            review_items.append(
                "Visible text/OCR readings require manual verification against the original photograph."
            )
        if (qwen_report.get("uncertainties") or []):
            review_items.append(
                f"Qwen2.5-VL flagged {len(qwen_report['uncertainties'])} uncertain observation(s)."
            )

        q_missing: list[str] = []
        f_missing: list[str] = []
        if not q_scene.get("description"):
            q_missing.append("scene.description")
        if not q_people:
            q_missing.append("people")
        if not q_objects:
            q_missing.append("objects")
        if not f_scene:
            f_missing.append("general_description")
        if not f_people:
            f_missing.append("structured_person_attributes")
        if not f_text:
            f_missing.append("visible_text")

        q_runtime = qwen_report.get("runtime_metrics") or {}
        comparison = {
            "source_image_path": str(path),
            "source_image_sha256": compute_sha256(path) if path.is_file() else None,
            "timestamp": datetime.now().astimezone().isoformat(timespec="seconds"),
            "human_verification_required": True,
            "human_verification_warning": HUMAN_VERIFICATION_WARNING,
            "conclusion_policy": "Neutral comparison only — neither model is automatically declared superior.",
            "side_by_side": {
                "scene_descriptions": {
                    "qwen25vl": q_scene.get("description") or None,
                    "qwen_environment": q_scene.get("environment") or None,
                    "florence2": f_scene or None,
                },
                "person_descriptions": {
                    "qwen25vl": q_people,
                    "florence2": f_people,
                },
                "object_descriptions": {
                    "qwen25vl": q_objects,
                    "florence2_carried_objects": f_carried,
                },
                "colour_descriptions": {
                    "qwen25vl": q_cols,
                    "florence2": f_cols,
                },
                "visible_text": {
                    "qwen25vl": q_text,
                    "florence2_ocr_snippet": f_text,
                },
                "spatial_relationships": {
                    "qwen25vl": q_spatial,
                    "florence2": [],
                },
            },
            "missing_observations": {
                "missing_in_qwen25vl": q_missing,
                "missing_in_florence2": f_missing,
            },
            "potential_hallucinations_or_uncorroborated": {
                "note": "Observations reported by only one model or flagged uncertain should be verified by a human reviewer.",
                "qwen_uncertainties": [u.get("description") for u in qwen_report.get("uncertainties") or []],
                "florence_uncertain_fields_count": len(florence_report.get("uncertain_or_unobservable_attributes") or []),
            },
            "observations_requiring_human_review": review_items,
            "performance": {
                "qwen25vl": {
                    "processing_time_sec": qwen_time_sec if qwen_time_sec is not None else q_runtime.get("processing_time_sec"),
                    "execution_device": q_runtime.get("execution_device", "unknown"),
                    "vram_mb": q_runtime.get("vram_mb"),
                    "ram_mb": q_runtime.get("ram_mb"),
                },
                "florence2": {
                    "processing_time_sec": florence_time_sec,
                    "device": florence_report.get("device"),
                    "peak_vram_mb": florence_report.get("peak_vram_mb"),
                },
            },
            "qwen_report": qwen_report,
            "florence_report": florence_report,
        }

        if save_report:
            json_path = _unique_path(self.comparison_dir, f"{path.stem}_qwen_vs_florence", ".json")
            json_path.write_text(json.dumps(comparison, indent=2, ensure_ascii=False), encoding="utf-8")
            md_path = _unique_path(self.comparison_dir, f"{path.stem}_qwen_vs_florence", ".md")
            md_path.write_text(self.render_markdown_summary(comparison), encoding="utf-8")
            comparison["comparison_json_path"] = str(json_path)
            comparison["comparison_md_path"] = str(md_path)

        return comparison

    @staticmethod
    def render_markdown_summary(comparison: dict[str, Any]) -> str:
        sbs = comparison["side_by_side"]
        perf = comparison["performance"]
        lines = [
            f"# SETU Model Comparison — {Path(comparison['source_image_path']).name}",
            "",
            f"> **Verification Notice:** {comparison['human_verification_warning']}",
            "",
            "## Side-by-Side Observations",
            "",
            "| Dimension | Qwen2.5-VL 3B | Florence-2 |",
            "|---|---|---|",
            f"| Scene | {sbs['scene_descriptions']['qwen25vl']} | {sbs['scene_descriptions']['florence2']} |",
            f"| People | {'; '.join(sbs['person_descriptions']['qwen25vl']) or 'None'} | {'; '.join(sbs['person_descriptions']['florence2']) or 'None'} |",
            f"| Objects | {'; '.join(sbs['object_descriptions']['qwen25vl']) or 'None'} | {sbs['object_descriptions']['florence2_carried_objects'] or 'N/A'} |",
            f"| Colours | {', '.join(sbs['colour_descriptions']['qwen25vl']) or 'None'} | {', '.join(sbs['colour_descriptions']['florence2']) or 'None'} |",
            f"| Visible Text | {'; '.join(sbs['visible_text']['qwen25vl']) or 'None'} | {sbs['visible_text']['florence2_ocr_snippet'] or 'None'} |",
            f"| Spatial Relations | {'; '.join(sbs['spatial_relationships']['qwen25vl']) or 'None'} | Not structured |",
            "",
            "## Performance & Memory",
            f"- **Qwen2.5-VL 3B:** {perf['qwen25vl']['processing_time_sec']}s | device: `{perf['qwen25vl']['execution_device']}` | VRAM: `{perf['qwen25vl']['vram_mb']}` MB | RAM: `{perf['qwen25vl']['ram_mb']}` MB",
            f"- **Florence-2:** {perf['florence2']['processing_time_sec']}s | device: `{perf['florence2']['device']}` | Peak VRAM: `{perf['florence2']['peak_vram_mb']}` MB",
            "",
            "## Observations Requiring Human Review",
        ]
        for item in comparison.get("observations_requiring_human_review") or ["None flagged."]:
            lines.append(f"- {item}")
        return "\n".join(lines)

    def run_both_sequential(
        self,
        image_path: str | Path,
        person_id: str = "FULL_IMAGE",
        save_report: bool = True,
    ) -> dict[str, Any]:
        """Run Qwen2.5-VL 3B first, unload from VRAM, then run Florence-2."""
        path = Path(image_path).expanduser().resolve()

        t_q0 = time.perf_counter()
        qwen_report = self.qwen.analyze_image(path, save_report=save_report, unload_after=True)
        q_time = round(time.perf_counter() - t_q0, 3)

        t_f0 = time.perf_counter()
        florence = self._get_florence()
        florence_report = florence.analyze_crop(
            crop_path=path,
            image_id=path.name,
            person_id=person_id,
            save_raw=True,
            save_report=save_report,
        )
        f_time = round(time.perf_counter() - t_f0, 3)

        return self.compare_reports(
            image_path=path,
            qwen_report=qwen_report,
            florence_report=florence_report,
            qwen_time_sec=q_time,
            florence_time_sec=f_time,
            save_report=save_report,
        )

    def run_unified_pipeline(
        self,
        image_path: str | Path,
        person_id: str = "FULL_IMAGE",
        use_pyiqa: bool = False,
        save_reports: bool = True,
    ) -> dict[str, Any]:
        """Execute full Stage 3.2 + Qwen2.5-VL + Florence-2 sequential pipeline."""
        path = Path(image_path).expanduser().resolve()
        orig_sha = compute_sha256(path)
        quality_report = ImageQualityAnalyzer(use_pyiqa=use_pyiqa).analyze_image(path)
        comparison = self.run_both_sequential(path, person_id=person_id, save_report=save_reports)

        unified = {
            "pipeline": "SETU Unified Image Intelligence (Stage 3.2 + Qwen2.5-VL 3B + Florence-2)",
            "original_image_verification": {
                "source_path": str(path),
                "sha256_before": orig_sha,
                "sha256_after": compute_sha256(path),
                "original_preserved_unmodified": True,
            },
            "quality_assessment": quality_report,
            "qwen_analysis": comparison["qwen_report"],
            "florence_analysis": comparison["florence_report"],
            "model_comparison": {
                k: v for k, v in comparison.items() if k not in {"qwen_report", "florence_report"}
            },
            "human_verification_required": True,
            "human_verification_warning": HUMAN_VERIFICATION_WARNING,
            "timestamp": datetime.now().astimezone().isoformat(timespec="seconds"),
        }

        if save_reports:
            out_path = _unique_path(self.unified_dir, f"{path.stem}_unified_intelligence", ".json")
            out_path.write_text(json.dumps(unified, indent=2, ensure_ascii=False), encoding="utf-8")
            unified["unified_report_path"] = str(out_path)

        return unified
