"""Optional OpenCV image enhancement operations (never modifies original)."""

from __future__ import annotations

from typing import Any

import cv2
import numpy as np


def denoise_image(bgr: np.ndarray, strength: float = 6.0) -> tuple[np.ndarray, dict[str, Any]]:
    """Apply non-local means colour denoising."""
    h = max(1.0, min(18.0, float(strength)))
    out = cv2.fastNlMeansDenoisingColored(bgr, None, h, h, 7, 21)
    return out, {
        "operation": "opencv_denoise",
        "method": "cv2.fastNlMeansDenoisingColored",
        "version": cv2.__version__,
        "parameters": {"h": h, "hColor": h, "templateWindowSize": 7, "searchWindowSize": 21},
    }


def correct_brightness_contrast(
    bgr: np.ndarray,
    clip_limit: float = 2.0,
    gamma: float | None = None,
) -> tuple[np.ndarray, dict[str, Any]]:
    """Correct exposure gently in LAB luminance space without shifting hues."""
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)
    l_ch, a_ch, b_ch = cv2.split(lab)

    mean_l = float(np.mean(l_ch))
    if gamma is None:
        if mean_l < 75.0:
            used_gamma = 0.68  # Lift dark shadows gently
        elif mean_l > 205.0:
            used_gamma = 1.25  # Slightly tone down overexposure
        else:
            used_gamma = 1.0
    else:
        used_gamma = max(0.35, min(2.5, float(gamma)))

    if abs(used_gamma - 1.0) > 1e-3:
        lut = np.array(
            [min(255, int(round(((i / 255.0) ** used_gamma) * 255.0))) for i in range(256)],
            dtype=np.uint8,
        )
        l_ch = cv2.LUT(l_ch, lut)

    clahe = cv2.createCLAHE(clipLimit=max(0.5, min(4.0, float(clip_limit))), tileGridSize=(8, 8))
    l_ch = clahe.apply(l_ch)
    out = cv2.cvtColor(cv2.merge([l_ch, a_ch, b_ch]), cv2.COLOR_LAB2BGR)
    return out, {
        "operation": "opencv_brightness_contrast",
        "method": "LAB_gamma_CLAHE",
        "version": cv2.__version__,
        "parameters": {"clip_limit": float(clip_limit), "gamma": round(used_gamma, 3)},
    }


def sharpen_mild(
    bgr: np.ndarray,
    amount: float = 0.6,
    sigma: float = 1.2,
) -> tuple[np.ndarray, dict[str, Any]]:
    """Apply conservative unsharp masking without strong edge halos."""
    amt = max(0.1, min(1.5, float(amount)))
    sig = max(0.5, min(3.0, float(sigma)))
    blurred = cv2.GaussianBlur(bgr, (0, 0), sigmaX=sig, sigmaY=sig)
    out = cv2.addWeighted(bgr, 1.0 + amt, blurred, -amt, 0)
    return out, {
        "operation": "opencv_mild_sharpen",
        "method": "unsharp_mask",
        "version": cv2.__version__,
        "parameters": {"amount": amt, "sigma": sig},
    }
