"""Optional motion-blur restoration interface (Richardson-Lucy / Wiener-style).

IMPORTANT: Deblurring is mathematical estimation, NOT factual recovery of
missing visual details. Enhanced outputs must never replace original evidence.
"""

from __future__ import annotations

from typing import Any

import cv2
import numpy as np


def _linear_motion_psf(size: int = 9, angle_deg: float = 0.0) -> np.ndarray:
    k = max(3, int(size) | 1)
    psf = np.zeros((k, k), dtype=np.float32)
    cv2.line(psf, (0, k // 2), (k - 1, k // 2), 1.0, thickness=1)
    if abs(angle_deg) > 0.1:
        rot = cv2.getRotationMatrix2D((k / 2.0 - 0.5, k / 2.0 - 0.5), angle_deg, 1.0)
        psf = cv2.warpAffine(psf, rot, (k, k))
    psf_sum = float(np.sum(psf))
    return psf / psf_sum if psf_sum > 0 else psf


def deblur_motion_wiener(
    bgr: np.ndarray,
    kernel_size: int = 7,
    angle_deg: float = 0.0,
    noise_balance: float = 0.02,
) -> tuple[np.ndarray, dict[str, Any]]:
    """Apply conservative frequency-domain Wiener deconvolution per channel."""
    psf = _linear_motion_psf(size=kernel_size, angle_deg=angle_deg)
    h, w = bgr.shape[:2]
    pad_psf = np.zeros((h, w), dtype=np.float32)
    kh, kw = psf.shape
    pad_psf[:kh, :kw] = psf
    pad_psf = np.roll(pad_psf, -kh // 2, axis=0)
    pad_psf = np.roll(pad_psf, -kw // 2, axis=1)

    H = np.fft.fft2(pad_psf)
    denom = np.abs(H) ** 2 + max(1e-4, float(noise_balance))
    wiener_filter = np.conj(H) / denom

    out = np.empty_like(bgr)
    for c in range(bgr.shape[2]):
        ch = bgr[:, :, c].astype(np.float32)
        restored = np.fft.ifft2(np.fft.fft2(ch) * wiener_filter).real
        out[:, :, c] = np.clip(restored, 0, 255).astype(np.uint8)

    return out, {
        "operation": "wiener_motion_deblur",
        "method": "frequency_wiener_deconvolution",
        "version": "opencv-numpy-1.0",
        "parameters": {
            "kernel_size": int(kernel_size),
            "angle_deg": float(angle_deg),
            "noise_balance": float(noise_balance),
        },
        "disclaimer": (
            "Deblurring is mathematical estimation and may introduce ringing or "
            "synthetic textures. It cannot accurately recover lost details."
        ),
    }
