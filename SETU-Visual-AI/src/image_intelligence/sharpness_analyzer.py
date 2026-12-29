"""Sharpness measurement module using OpenCV traditional metrics."""

from __future__ import annotations

from typing import Any

import cv2
import numpy as np


def analyze_sharpness(bgr: np.ndarray) -> dict[str, Any]:
    """Compute metric-specific sharpness indicators (NOT accuracy percentages).

    Returns Laplacian variance, Tenengrad Sobel gradient energy, and Canny
    edge density alongside a conservative human-readable label.
    """
    if bgr is None or bgr.size == 0:
        raise ValueError("Input image array is empty.")

    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY) if bgr.ndim == 3 else bgr
    lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())

    gx = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
    tenengrad = float(np.mean(gx * gx + gy * gy))

    edges = cv2.Canny(gray, 80, 160)
    edge_density = float(np.count_nonzero(edges)) / float(gray.size)

    if lap_var < 60.0:
        status = "low_sharpness"
    elif lap_var < 140.0:
        status = "moderate_sharpness"
    else:
        status = "high_sharpness"

    return {
        "laplacian_variance": round(lap_var, 2),
        "tenengrad_energy": round(tenengrad, 2),
        "edge_density": round(edge_density, 5),
        "status": status,
        "interpretation": (
            f"Laplacian variance={lap_var:.1f} ({status.replace('_', ' ')}). "
            "Sharpness scores are content- and resolution-dependent and are not identity evidence."
        ),
    }
