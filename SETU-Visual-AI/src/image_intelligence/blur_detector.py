"""Blur detection module distinguishing softness vs potential motion blur."""

from __future__ import annotations

from typing import Any

import cv2
import numpy as np


def detect_blur(bgr: np.ndarray, laplacian_variance: float | None = None) -> dict[str, Any]:
    """Assess image blur using Laplacian variance, FFT energy, and gradient anisotropy."""
    if bgr is None or bgr.size == 0:
        raise ValueError("Input image array is empty.")

    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY) if bgr.ndim == 3 else bgr
    lap_var = (
        float(laplacian_variance)
        if laplacian_variance is not None
        else float(cv2.Laplacian(gray, cv2.CV_64F).var())
    )

    # High-frequency ratio in log-FFT spectrum (resize large images down solely for fast metric calc)
    h, w = gray.shape[:2]
    sample = cv2.resize(gray, (256, 256)) if max(h, w) > 256 else gray
    fft = np.fft.fftshift(np.fft.fft2(sample.astype(np.float32)))
    mag = np.abs(fft)
    cy, cx = mag.shape[0] // 2, mag.shape[1] // 2
    yy, xx = np.ogrid[: mag.shape[0], : mag.shape[1]]
    r_inner = min(cy, cx) * 0.25
    hf_mask = (yy - cy) ** 2 + (xx - cx) ** 2 >= r_inner * r_inner
    total_energy = float(np.sum(mag)) + 1e-9
    hf_ratio = float(np.sum(mag[hf_mask])) / total_energy

    # Directional gradient anisotropy hints at motion blur when one axis dominates strongly
    gx = np.abs(cv2.Sobel(sample, cv2.CV_64F, 1, 0, ksize=3))
    gy = np.abs(cv2.Sobel(sample, cv2.CV_64F, 0, 1, ksize=3))
    mean_gx, mean_gy = float(np.mean(gx)) + 1e-6, float(np.mean(gy)) + 1e-6
    anisotropy = round(max(mean_gx / mean_gy, mean_gy / mean_gx), 3)

    is_blurry = lap_var < 60.0 or hf_ratio < 0.28
    is_soft = (not is_blurry) and (lap_var < 140.0)
    likely_motion_blur = bool(is_blurry and anisotropy >= 1.65)

    if likely_motion_blur:
        blur_type = "possible_motion_blur"
    elif is_blurry:
        blur_type = "blurry"
    elif is_soft:
        blur_type = "slightly_soft"
    else:
        blur_type = "sharp"

    return {
        "blur_detected": bool(is_blurry),
        "blur_type": blur_type,
        "laplacian_variance": round(lap_var, 2),
        "fft_high_freq_ratio": round(hf_ratio, 4),
        "gradient_anisotropy": anisotropy,
        "likely_motion_blur": likely_motion_blur,
        "note": (
            "Blur indicators depend on scene texture and smooth backgrounds; "
            "they do not automatically disqualify a photograph."
        ),
    }
