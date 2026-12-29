"""Comprehensive image quality assessment integrating OpenCV and optional pyiqa."""

from __future__ import annotations

import hashlib
import logging
from datetime import datetime
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import torch

from .blur_detector import detect_blur
from .lighting_analyzer import analyze_lighting
from .noise_analyzer import analyze_noise
from .quality_schema import validate_quality_report
from .sharpness_analyzer import analyze_sharpness

logger = logging.getLogger(__name__)


def compute_sha256(path: str | Path) -> str:
    p = Path(path).expanduser().resolve()
    with p.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load_image_bgr(path: str | Path) -> np.ndarray:
    p = Path(path).expanduser().resolve()
    if not p.is_file():
        raise FileNotFoundError(f"Image not found: {p}")
    raw = np.fromfile(str(p), dtype=np.uint8)
    bgr = cv2.imdecode(raw, cv2.IMREAD_COLOR)
    if bgr is None or bgr.size == 0:
        raise ValueError(f"Could not decode image: {p}")
    return bgr


class PyIQARunner:
    """Lazy, cached wrapper around IQA-PyTorch (`pyiqa`) metrics.

    Supports BRISQUE (lower = better), NIQE (lower = better), and MUSIQ
    (higher = better). Metrics load ONLY when requested and degrade cleanly
    if `pyiqa` or weights are unavailable.
    """

    def __init__(self, device: str | None = None) -> None:
        self.device = device or ("cuda:0" if torch.cuda.is_available() else "cpu")
        self._metrics: dict[str, Any] = {}
        self.available = False
        try:
            import pyiqa  # noqa: F401

            self._pyiqa = pyiqa
            self.available = True
        except ImportError:
            self._pyiqa = None

    def _get_metric(self, name: str) -> Any:
        if not self.available or self._pyiqa is None:
            return None
        if name not in self._metrics:
            self._metrics[name] = self._pyiqa.create_metric(name, device=self.device)
        return self._metrics[name]

    def evaluate(
        self,
        image_path: str | Path,
        metric_names: tuple[str, ...] = ("brisque", "niqe", "musiq"),
    ) -> dict[str, Any]:
        if not self.available:
            return {
                "available": False,
                "device": self.device,
                "scores": {},
                "note": "pyiqa is not installed in this environment; OpenCV metrics remain active.",
            }

        scores: dict[str, dict[str, Any]] = {}
        direction = {
            "brisque": "lower_is_better",
            "niqe": "lower_is_better",
            "musiq": "higher_is_better",
        }
        errors: dict[str, str] = {}
        for name in metric_names:
            try:
                metric = self._get_metric(name)
                if metric is None:
                    continue
                val = float(metric(str(Path(image_path).resolve())).item())
                scores[name] = {
                    "score": round(val, 4),
                    "direction": direction.get(name, "metric_specific"),
                }
            except RuntimeError as exc:
                if self.device != "cpu" and ("cuda" in str(exc).lower() or "out of memory" in str(exc).lower()):
                    logger.warning("pyiqa %s GPU error (%s); retrying on CPU.", name, exc)
                    self.device = "cpu"
                    self._metrics.pop(name, None)
                    try:
                        val = float(self._get_metric(name)(str(Path(image_path).resolve())).item())
                        scores[name] = {
                            "score": round(val, 4),
                            "direction": direction.get(name, "metric_specific"),
                        }
                    except Exception as cpu_exc:
                        errors[name] = str(cpu_exc)
                else:
                    errors[name] = str(exc)
            except Exception as exc:
                errors[name] = str(exc)

        out: dict[str, Any] = {
            "available": True,
            "device": self.device,
            "scores": scores,
            "note": (
                "BRISQUE, NIQE, and MUSIQ are distinct learned perceptual metrics "
                "on incompatible scales. Do not combine them into an accuracy percentage "
                "or treat them as identity evidence."
            ),
        }
        if errors:
            out["errors"] = errors
        return out


class ImageQualityAnalyzer:
    """Orchestrates OpenCV + optional pyiqa inspection with evidence traceability."""

    def __init__(self, use_pyiqa: bool = True, device: str | None = None) -> None:
        self.use_pyiqa = bool(use_pyiqa)
        self.pyiqa_runner = PyIQARunner(device=device) if use_pyiqa else None

    def analyze_image(
        self,
        image_path: str | Path,
        iqa_metrics: tuple[str, ...] = ("brisque", "niqe", "musiq"),
        source_sha256: str | None = None,
        modified: bool = False,
    ) -> dict[str, Any]:
        """Inspect image quality without modifying or rejecting the photograph."""
        path = Path(image_path).expanduser().resolve()
        bgr = load_image_bgr(path)
        h, w = bgr.shape[:2]
        sha = source_sha256 or compute_sha256(path)

        sharpness = analyze_sharpness(bgr)
        blur = detect_blur(bgr, laplacian_variance=sharpness["laplacian_variance"])
        lighting = analyze_lighting(bgr)
        noise = analyze_noise(bgr)

        low_resolution = bool(min(h, w) < 220 or (w * h) < 90_000)
        res_status = "low_resolution" if low_resolution else ("moderate_resolution" if min(h, w) < 480 else "high_resolution")

        if self.use_pyiqa and self.pyiqa_runner is not None:
            iqa = self.pyiqa_runner.evaluate(path, metric_names=iqa_metrics)
        else:
            iqa = {
                "available": False,
                "device": None,
                "scores": {},
                "note": "pyiqa evaluation skipped for this call.",
            }

        # Recommend only targeted enhancements supported by measured conditions
        recommended: list[str] = []
        notes: list[str] = []

        if noise["needs_denoising"]:
            recommended.append("opencv_denoise")
            notes.append(f"Noise estimate is {noise['noise_level']} (sigma={noise['estimated_noise_sigma']}).")
        if lighting["needs_correction"]:
            recommended.append("opencv_brightness_contrast")
            notes.append(f"Lighting condition: {lighting['exposure_status'].replace('_', ' ')}.")
        if blur["likely_motion_blur"]:
            recommended.append("wiener_motion_deblur")
            notes.append("Gradient anisotropy suggests possible motion blur (deblurring is experimental).")
        elif blur["blur_detected"] or blur["blur_type"] == "slightly_soft":
            recommended.append("opencv_mild_sharpen")
            notes.append(f"Blur check reported '{blur['blur_type'].replace('_', ' ')}'.")
        if low_resolution:
            recommended.append("realesrgan_upscale")
            notes.append(f"Resolution is {w}x{h} px; optional upscaling may aid visual review (does not recover lost facts).")

        if not notes:
            interpretation = (
                "Image metrics indicate adequate resolution, sharpness, lighting, and low noise "
                "for direct visual review and attribute analysis without mandatory restoration."
            )
        else:
            interpretation = (
                "Targeted optional review notes: " + " ".join(notes) +
                " Quality metrics are informational and never automatically reject evidence."
            )

        report: dict[str, Any] = {
            "original_image_path": str(path),
            "original_image_sha256": sha,
            "image_dimensions": {
                "width": int(w),
                "height": int(h),
                "resolution_status": res_status,
                "low_resolution": low_resolution,
            },
            "processing_timestamp": datetime.now().astimezone().isoformat(timespec="seconds"),
            "sharpness": sharpness,
            "blur": blur,
            "lighting": lighting,
            "noise": noise,
            "iqa_metrics": iqa,
            "overall_interpretation": interpretation,
            "recommended_enhancements": recommended,
            "further_analysis_appropriate": True,
            "modified": bool(modified),
            "disclaimer": (
                "Quality scores are metric-specific indicators, not accuracy percentages "
                "or identity evidence. Original photographs are always preserved unmodified."
            ),
        }
        return validate_quality_report(report)
