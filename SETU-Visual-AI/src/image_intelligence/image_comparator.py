"""Original vs Enhanced image quality & Florence-2 attribute comparator."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from .quality_schema import validate_comparison_report

DEFAULT_COMPARISON_DIR = Path(__file__).resolve().parents[2] / "outputs" / "comparison_reports"


def _flatten_stage31_attributes(report: dict[str, Any]) -> dict[str, str | None]:
    """Flatten nested Stage 3.1 `{value, confidence, visibility}` report entries."""
    flat: dict[str, str | None] = {}
    for section in ("clothing", "hair", "accessories", "posture", "other_observable_features"):
        sec_data = report.get(section, {})
        if isinstance(sec_data, dict):
            for key, entry in sec_data.items():
                if isinstance(entry, dict) and "value" in entry:
                    flat[f"{section}.{key}"] = entry["value"]
    return flat


def compare_florence_reports(
    original_report: dict[str, Any],
    enhanced_report: dict[str, Any],
) -> dict[str, Any]:
    """Identify consistent, original-only, enhanced-only, and uncertain attributes."""
    orig_flat = _flatten_stage31_attributes(original_report)
    enh_flat = _flatten_stage31_attributes(enhanced_report)
    all_keys = sorted(set(orig_flat.keys()) | set(enh_flat.keys()))

    consistent: dict[str, str] = {}
    original_only: dict[str, str] = {}
    enhanced_only: dict[str, str] = {}
    changed: dict[str, dict[str, str | None]] = {}
    still_uncertain: list[str] = []

    for key in all_keys:
        ov = orig_flat.get(key)
        ev = enh_flat.get(key)
        if ov is None and ev is None:
            still_uncertain.append(key)
        elif ov is not None and ev is not None:
            if ov.strip().lower() == ev.strip().lower():
                consistent[key] = ov
            else:
                changed[key] = {"original": ov, "enhanced": ev}
        elif ov is not None and ev is None:
            original_only[key] = ov
        else:
            enhanced_only[key] = str(ev)

    return {
        "original_general_description": original_report.get("general_description"),
        "enhanced_general_description": enhanced_report.get("general_description"),
        "consistent_attributes": consistent,
        "original_only_attributes": original_only,
        "changed_attributes": changed,
        "enhanced_only_potentially_artificial": enhanced_only,
        "still_uncertain_attributes": still_uncertain,
        "caution": (
            "Attributes appearing ONLY in the enhanced image must NEVER be treated "
            "as verified original observations without human inspection of the source photo."
        ),
    }


def _compute_quality_deltas(
    before_q: dict[str, Any],
    after_q: dict[str, Any],
) -> dict[str, Any]:
    deltas: dict[str, Any] = {
        "laplacian_variance_delta": round(
            after_q["sharpness"]["laplacian_variance"]
            - before_q["sharpness"]["laplacian_variance"],
            2,
        ),
        "mean_brightness_delta": round(
            after_q["lighting"]["mean_brightness"]
            - before_q["lighting"]["mean_brightness"],
            2,
        ),
        "contrast_std_delta": round(
            after_q["lighting"]["contrast_std"]
            - before_q["lighting"]["contrast_std"],
            2,
        ),
        "noise_sigma_delta": round(
            after_q["noise"]["estimated_noise_sigma"]
            - before_q["noise"]["estimated_noise_sigma"],
            3,
        ),
        "dimensions_before": f"{before_q['image_dimensions']['width']}x{before_q['image_dimensions']['height']}",
        "dimensions_after": f"{after_q['image_dimensions']['width']}x{after_q['image_dimensions']['height']}",
    }

    b_iqa = before_q.get("iqa_metrics", {}).get("scores", {})
    a_iqa = after_q.get("iqa_metrics", {}).get("scores", {})
    iqa_deltas: dict[str, float] = {}
    for k in set(b_iqa.keys()) & set(a_iqa.keys()):
        iqa_deltas[k] = round(float(a_iqa[k]["score"]) - float(b_iqa[k]["score"]), 4)
    if iqa_deltas:
        deltas["iqa_deltas"] = iqa_deltas
    return deltas


def build_and_save_comparison(
    enhancement_report: dict[str, Any],
    original_florence_report: dict[str, Any] | None = None,
    enhanced_florence_report: dict[str, Any] | None = None,
    output_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Create and save a full traceability comparison report."""
    q_deltas = _compute_quality_deltas(
        enhancement_report["before_quality"],
        enhancement_report["after_quality"],
    )
    if original_florence_report is not None and enhanced_florence_report is not None:
        florence_comp = compare_florence_reports(
            original_florence_report, enhanced_florence_report
        )
    else:
        florence_comp = {
            "status": "not_run",
            "note": "Run Florence-2 on both original and enhanced crops to populate description comparison.",
        }

    report: dict[str, Any] = {
        "original_image_path": enhancement_report["original_image_path"],
        "original_image_sha256": enhancement_report["original_image_sha256"],
        "enhanced_image_path": enhancement_report["enhanced_image_path"],
        "processing_operations": [op["operation"] for op in enhancement_report["processing_operations"]],
        "processing_timestamp": datetime.now().astimezone().isoformat(timespec="seconds"),
        "quality_deltas": q_deltas,
        "florence_comparison": florence_comp,
        "version_attribution": {
            "original_evidence_file": enhancement_report["original_image_path"],
            "enhanced_preview_file": enhancement_report["enhanced_image_path"],
        },
        "evidence_warning": (
            "Enhanced images are derived visual aids and MUST NOT replace original evidence. "
            "Observations appearing solely in enhanced versions require independent verification."
        ),
    }
    validate_comparison_report(report)

    target_dir = Path(output_dir).expanduser().resolve() if output_dir else DEFAULT_COMPARISON_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    stem = Path(enhancement_report["enhanced_image_path"]).stem
    dest = target_dir / f"{stem}_comparison.json"
    if dest.exists():
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        dest = target_dir / f"{stem}_comparison_{stamp}.json"
    dest.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    report["comparison_report_path"] = str(dest)
    return report
