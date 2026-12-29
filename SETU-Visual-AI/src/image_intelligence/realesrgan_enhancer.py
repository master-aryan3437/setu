"""Optional Real-ESRGAN super-resolution interface (spandrel / PyTorch).

Never downloads multi-gigabyte models unexpectedly and never claims missing
details were factually recovered. Reports honestly whether Real-ESRGAN ran
or whether weights/spandrel are unavailable.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import torch

logger = logging.getLogger(__name__)

DEFAULT_ESRGAN_DIR = Path(__file__).resolve().parents[2] / "models" / "realesrgan"


class RealESRGANError(RuntimeError):
    """Raised when Real-ESRGAN super-resolution is requested but unavailable/fails."""


class RealESRGANEnhancer:
    """Lazy loader for local Real-ESRGAN `.pth` weights via `spandrel`."""

    def __init__(
        self,
        weights_path: str | Path | None = None,
        device: str | None = None,
    ) -> None:
        self.device = device or ("cuda:0" if torch.cuda.is_available() else "cpu")
        self.weights_path = self._find_weights(weights_path)
        self._model: Any = None
        self._scale: int = 2
        self._spandrel: Any = None

    @staticmethod
    def _find_weights(explicit: str | Path | None) -> Path | None:
        if explicit is not None:
            p = Path(explicit).expanduser().resolve()
            return p if p.is_file() else None
        if DEFAULT_ESRGAN_DIR.is_dir():
            for candidate in sorted(DEFAULT_ESRGAN_DIR.glob("*.pth")):
                return candidate
        return None

    def is_available(self) -> tuple[bool, str]:
        try:
            import spandrel  # noqa: F401
        except ImportError:
            return False, "Package `spandrel` is not installed (optional for Real-ESRGAN)."
        if self.weights_path is None:
            return (
                False,
                f"No Real-ESRGAN `.pth` weights found in '{DEFAULT_ESRGAN_DIR}'. "
                "Place RealESRGAN_x2plus.pth or RealESRGAN_x4plus.pth there to enable AI upscaling.",
            )
        return True, f"Ready ({self.weights_path.name} on {self.device})"

    def _ensure_loaded(self) -> None:
        ok, msg = self.is_available()
        if not ok:
            raise RealESRGANError(msg)
        if self._model is not None:
            return
        import spandrel

        self._spandrel = spandrel
        descriptor = spandrel.ModelLoader().load_from_file(str(self.weights_path))
        self._scale = int(getattr(descriptor, "scale", 2) or 2)
        self._model = descriptor.model.to(self.device).eval()

    def upscale(self, bgr: np.ndarray, tile_size: int = 256, tile_pad: int = 16) -> tuple[np.ndarray, dict[str, Any]]:
        """Run memory-safe tiled Real-ESRGAN super-resolution on a BGR image."""
        self._ensure_loaded()
        scale = int(self._scale or getattr(self._model, "scale", 2) or 2)
        h, w = bgr.shape[:2]
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
        out_rgb = np.zeros((h * scale, w * scale, 3), dtype=np.float32)

        def _infer_tile(tile: np.ndarray) -> np.ndarray:
            t = torch.from_numpy(tile).permute(2, 0, 1).unsqueeze(0).to(self.device)
            with torch.inference_mode():
                o = self._model(t)
            return o.squeeze(0).permute(1, 2, 0).clamp(0.0, 1.0).cpu().numpy()

        try:
            for y0 in range(0, h, tile_size):
                for x0 in range(0, w, tile_size):
                    y1, x1 = min(h, y0 + tile_size), min(w, x0 + tile_size)
                    py0, px0 = max(0, y0 - tile_pad), max(0, x0 - tile_pad)
                    py1, px1 = min(h, y1 + tile_pad), min(w, x1 + tile_pad)
                    sr = _infer_tile(rgb[py0:py1, px0:px1])
                    top, left = (y0 - py0) * scale, (x0 - px0) * scale
                    out_rgb[y0 * scale : y1 * scale, x0 * scale : x1 * scale] = sr[
                        top : top + (y1 - y0) * scale,
                        left : left + (x1 - x0) * scale,
                    ]
        except RuntimeError as exc:
            if self.device != "cpu" and ("cuda" in str(exc).lower() or "out of memory" in str(exc).lower()):
                logger.warning("Real-ESRGAN GPU OOM (%s); falling back to CPU.", exc)
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
                self.device = "cpu"
                self._model = self._model.to("cpu")
                return self.upscale(bgr, tile_size=tile_size, tile_pad=tile_pad)
            raise RealESRGANError(f"Real-ESRGAN inference failed: {exc}") from exc

        out_bgr = cv2.cvtColor((out_rgb * 255.0).round().astype(np.uint8), cv2.COLOR_RGB2BGR)
        return out_bgr, {
            "operation": "realesrgan_upscale",
            "method": "Real-ESRGAN (spandrel, tiled)",
            "model_file": self.weights_path.name if self.weights_path else None,
            "scale": scale,
            "device": self.device,
            "input_size": f"{w}x{h}",
            "output_size": f"{out_bgr.shape[1]}x{out_bgr.shape[0]}",
            "disclaimer": (
                "AI super-resolution synthesizes plausible high-frequency texture and "
                "must NEVER be treated as verified forensic evidence or original pixels."
            ),
        }

    def upscale_bicubic_preview(
        self, bgr: np.ndarray, scale: float = 2.0
    ) -> tuple[np.ndarray, dict[str, Any]]:
        """Deterministic OpenCV bicubic fallback (labelled honestly as non-AI)."""
        factor = max(1.25, min(4.0, float(scale)))
        new_w = int(round(bgr.shape[1] * factor))
        new_h = int(round(bgr.shape[0] * factor))
        out = cv2.resize(bgr, (new_w, new_h), interpolation=cv2.INTER_CUBIC)
        return out, {
            "operation": "opencv_bicubic_upscale",
            "method": "cv2.INTER_CUBIC (non-AI fallback; Real-ESRGAN weights not loaded)",
            "version": cv2.__version__,
            "parameters": {"scale": factor},
            "input_size": f"{bgr.shape[1]}x{bgr.shape[0]}",
            "output_size": f"{new_w}x{new_h}",
            "disclaimer": "Interpolation enlarges pixel grid without recovering missing visual detail.",
        }
