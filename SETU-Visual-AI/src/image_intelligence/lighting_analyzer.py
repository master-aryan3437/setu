"""Brightness, contrast, and exposure analysis using OpenCV."""

from __future__ import annotations

from typing import Any

import cv2
import numpy as np


def analyze_lighting(bgr: np.ndarray) -> dict[str, Any]:
    """Evaluate brightness, contrast, dynamic range, and clipping ratios."""
    if bgr is None or bgr.size == 0:
        raise ValueError("Input image array is empty.")

    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY) if bgr.ndim == 3 else bgr
    mean_lum = float(np.mean(gray))
    std_lum = float(np.std(gray))
    p5, p95 = np.percentile(gray, [5, 95])
    dynamic_range = float(p95 - p5)

    dark_clip = float(np.mean(gray <= 15))
    bright_clip = float(np.mean(gray >= 245))

    if mean_lum < 65.0 or dark_clip > 0.35:
        exposure = "underexposed_dark"
    elif mean_lum > 205.0 or bright_clip > 0.30:
        exposure = "overexposed_bright"
    elif std_lum < 32.0:
        exposure = "low_contrast"
    else:
        exposure = "adequate"

    return {
        "mean_brightness": round(mean_lum, 2),
        "contrast_std": round(std_lum, 2),
        "dynamic_range_p5_p95": round(dynamic_range, 2),
        "dark_pixel_ratio": round(dark_clip, 4),
        "bright_pixel_ratio": round(bright_clip, 4),
        "exposure_status": exposure,
        "needs_correction": exposure in {"underexposed_dark", "overexposed_bright", "low_contrast"},
    }
