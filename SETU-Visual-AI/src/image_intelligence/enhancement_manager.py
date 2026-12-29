"""Selective enhancement manager preserving originals & full traceability."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

import cv2
import numpy as np

from .deblur_manager import deblur_motion_wiener
from .opencv_enhancer import correct_brightness_contrast, denoise_image, sharpen_mild
from .quality_analyzer import ImageQualityAnalyzer, compute_sha256, load_image_bgr
from .quality_schema import validate_enhancement_report
from .realesrgan_enhancer import RealESRGANEnhancer, RealESRGANError

DEFAULT_ENHANCED_DIR = Path(__file__).resolve().parents[2] / "outputs" / "enhanced_images"
DEFAULT_ENH_REPORT_DIR = Path(__file__).resolve().parents[2] / "outputs" / "enhancement_reports"
DEFAULT_QUALITY_DIR = Path(__file__).resolve().parents[2] / "outputs" / "image_quality_reports"


def _unique_path(directory: Path, stem: str, suffix: str) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    candidate = directory / f"{stem}{suffix}"
    if not candidate.exists():
        return candidate
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    candidate = directory / f"{stem}_{stamp}{suffix}"
    idx = 1
    while candidate.exists():
        candidate = directory / f"{stem}_{stamp}_{idx}{suffix}"
        idx += 1
    return candidate


def _save_bgr(bgr: np.ndarray, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    ext = dest.suffix.lower() if dest.suffix.lower() in {".jpg", ".jpeg", ".png", ".bmp", ".webp"} else ".png"
    params = [cv2.IMWRITE_JPEG_QUALITY, 95] if ext in {".jpg", ".jpeg"} else []
    ok, encoded = cv2.imencode(ext, bgr, params)
    if not ok:
        raise RuntimeError(f"Failed to encode enhanced image: {dest}")
    encoded.tofile(str(dest))
    return dest


class EnhancementManager:
    """Applies only explicitly selected (or recommended) enhancements safely."""

    def __init__(
        self,
        enhanced_dir: str | Path | None = None,
        enhancement_report_dir: str | Path | None = None,
        quality_report_dir: str | Path | None = None,
        use_pyiqa: bool = False,
    ) -> None:
        self.enhanced_dir = Path(enhanced_dir).expanduser().resolve() if enhanced_dir else DEFAULT_ENHANCED_DIR
        self.enhancement_report_dir = Path(enhancement_report_dir).expanduser().resolve() if enhancement_report_dir else DEFAULT_ENH_REPORT_DIR
        self.quality_report_dir = Path(quality_report_dir).expanduser().resolve() if quality_report_dir else DEFAULT_QUALITY_DIR
        self.quality_analyzer = ImageQualityAnalyzer(use_pyiqa=use_pyiqa)
        self.esrgan = RealESRGANEnhancer()

    def save_quality_report(self, report: dict[str, Any], stem: str) -> Path:
        dest = _unique_path(self.quality_report_dir, f"{stem}_quality", ".json")
        dest.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        return dest

    def enhance(
        self,
        image_path: str | Path,
        operations: Iterable[str],
        save_outputs: bool = True,
        denoise_strength: float = 6.0,
        sharpen_amount: float = 0.6,
        allow_bicubic_fallback: bool = True,
    ) -> dict[str, Any]:
        """Apply chosen enhancement operations to a COPY of `image_path`."""
        orig_path = Path(image_path).expanduser().resolve()
        orig_sha = compute_sha256(orig_path)
        bgr = load_image_bgr(orig_path)

        before_quality = self.quality_analyzer.analyze_image(
            orig_path, source_sha256=orig_sha, modified=False
        )

        requested = [op.strip() for op in operations if str(op).strip()]
        if not requested:
            raise ValueError("Select at least one enhancement operation.")

        current = bgr.copy()
        applied_ops: list[dict[str, Any]] = []
        models_used: list[str] = []
        warnings: list[str] = []

        for op in requested:
            if op == "opencv_denoise":
                current, meta = denoise_image(current, strength=denoise_strength)
                applied_ops.append(meta)
                models_used.append(f"OpenCV {cv2.__version__} (NLM denoise)")
            elif op == "opencv_brightness_contrast":
                current, meta = correct_brightness_contrast(current)
                applied_ops.append(meta)
                models_used.append(f"OpenCV {cv2.__version__} (LAB CLAHE)")
            elif op == "opencv_mild_sharpen":
                current, meta = sharpen_mild(current, amount=sharpen_amount)
                applied_ops.append(meta)
                models_used.append(f"OpenCV {cv2.__version__} (unsharp mask)")
            elif op == "wiener_motion_deblur":
                current, meta = deblur_motion_wiener(current)
                applied_ops.append(meta)
                models_used.append("Wiener Motion Deblur 1.0")
            elif op == "realesrgan_upscale":
                try:
                    current, meta = self.esrgan.upscale(current)
                    applied_ops.append(meta)
                    models_used.append(f"Real-ESRGAN ({meta.get('model_file')})")
                except RealESRGANError as exc:
                    if allow_bicubic_fallback:
                        warnings.append(f"Real-ESRGAN unavailable ({exc}); used OpenCV bicubic fallback.")
                        current, meta = self.esrgan.upscale_bicubic_preview(current, scale=2.0)
                        applied_ops.append(meta)
                        models_used.append(f"OpenCV {cv2.__version__} (bicubic fallback)")
                    else:
                        raise
            else:
                raise ValueError(f"Unsupported enhancement operation: {op!r}")

        # Save enhanced copy (NEVER overwrite original!)
        suffix = orig_path.suffix.lower() if orig_path.suffix.lower() in {".jpg", ".jpeg", ".png", ".bmp", ".webp"} else ".png"
        tag = "_".join(op.replace("opencv_", "") for op in requested)[:48]
        enhanced_path = _unique_path(self.enhanced_dir, f"{orig_path.stem}_enhanced_{tag}", suffix)
        _save_bgr(current, enhanced_path)

        after_quality = self.quality_analyzer.analyze_image(
            enhanced_path, source_sha256=orig_sha, modified=True
        )

        report: dict[str, Any] = {
            "original_image_path": str(orig_path),
            "original_image_sha256": orig_sha,
            "enhanced_image_path": str(enhanced_path),
            "processing_operations": applied_ops,
            "processing_models": list(dict.fromkeys(models_used)),
            "processing_timestamp": datetime.now().astimezone().isoformat(timespec="seconds"),
            "modified": True,
            "evidence_label": "AI_OR_ALGORITHM_ENHANCED_NOT_ORIGINAL_EVIDENCE",
            "before_quality": before_quality,
            "after_quality": after_quality,
            "warnings": warnings,
        }
        validate_enhancement_report(report)

        if save_outputs:
            rep_path = _unique_path(self.enhancement_report_dir, f"{enhanced_path.stem}_report", ".json")
            rep_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
            report["enhancement_report_path"] = str(rep_path)

        return report
