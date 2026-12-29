"""Noise and JPEG compression artifact estimation using OpenCV / NumPy."""

from __future__ import annotations

from typing import Any

import cv2
import numpy as np


def analyze_noise(bgr: np.ndarray) -> dict[str, Any]:
    """Estimate additive pixel noise (Immerkaer filter) and 8x8 JPEG blockiness."""
    if bgr is None or bgr.size == 0:
        raise ValueError("Input image array is empty.")

    gray = (
        cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY).astype(np.float64)
        if bgr.ndim == 3
        else bgr.astype(np.float64)
    )
    h, w = gray.shape[:2]

    # Immerkaer (1996) fast noise variance estimation kernel
    kernel = np.array(
        [[1.0, -2.0, 1.0], [-2.0, 4.0, -2.0], [1.0, -2.0, 1.0]],
        dtype=np.float64,
    )
    if h >= 3 and w >= 3:
        conv = cv2.filter2D(gray, cv2.CV_64F, kernel)
        inner = conv[1:-1, 1:-1]
        sigma = float(np.sum(np.abs(inner)) * np.sqrt(0.5 * np.pi) / (6.0 * max(1, inner.size)))
    else:
        sigma = 0.0

    # 8x8 JPEG block-boundary discontinuity ratio
    blockiness = 1.0
    if h >= 24 and w >= 24:
        col_diff = np.abs(np.diff(gray, axis=1))
        b_cols = col_diff[:, 7::8]
        nb_mask = np.ones(col_diff.shape[1], dtype=bool)
        nb_mask[7::8] = False
        nb_cols = col_diff[:, nb_mask]
        if b_cols.size > 0 and nb_cols.size > 0:
            blockiness = float(np.mean(b_cols)) / (float(np.mean(nb_cols)) + 1e-6)

    if sigma >= 10.0:
        noise_level = "high"
    elif sigma >= 4.5:
        noise_level = "moderate"
    else:
        noise_level = "low"

    compression_artifacts = bool(blockiness >= 1.25)

    return {
        "estimated_noise_sigma": round(sigma, 3),
        "noise_level": noise_level,
        "jpeg_blockiness_ratio": round(blockiness, 3),
        "compression_artifacts_suspected": compression_artifacts,
        "needs_denoising": noise_level in {"moderate", "high"},
    }
