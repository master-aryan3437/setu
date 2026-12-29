"""Local Ollama runtime manager for Qwen2.5-VL 3B (privacy-first, sequential VRAM)."""

from __future__ import annotations

import base64
import hashlib
import io
import json
import socket
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from PIL import Image, ImageOps

from .qwen_config import (
    DEFAULT_MAX_IMAGE_EDGE,
    DEFAULT_OLLAMA_HOST,
    DEFAULT_QWEN_MODEL,
    DEFAULT_REQUEST_TIMEOUT_SEC,
    SUPPORTED_IMAGE_EXTENSIONS,
)


class QwenImageError(RuntimeError):
    """Base error for Qwen2.5-VL image intelligence."""


class QwenUnavailableError(QwenImageError):
    """Raised when Ollama service or the requested Qwen model is unavailable."""


class QwenTimeoutError(QwenImageError):
    """Raised when an Ollama request exceeds the configured timeout."""


class QwenManager:
    """Manages local Ollama connectivity, model availability, safe image prep, and VRAM."""

    def __init__(
        self,
        model_name: str = DEFAULT_QWEN_MODEL,
        host: str = DEFAULT_OLLAMA_HOST,
        timeout_sec: float = DEFAULT_REQUEST_TIMEOUT_SEC,
        max_image_edge: int = DEFAULT_MAX_IMAGE_EDGE,
    ) -> None:
        self.model_name = str(model_name).strip()
        self.host = self._validate_local_host(host)
        self.timeout_sec = float(timeout_sec)
        self.max_image_edge = int(max_image_edge)

    @staticmethod
    def _validate_local_host(host: str) -> str:
        parsed = urllib.parse.urlparse(host.strip())
        hostname = (parsed.hostname or "").lower()
        if hostname not in {"127.0.0.1", "localhost", "::1"}:
            raise QwenImageError(
                f"External Ollama endpoints are blocked by SETU privacy policy (got '{host}'). "
                "Only local loopback hosts (127.0.0.1 / localhost) are permitted."
            )
        return host.rstrip("/")

    def _http_json(
        self,
        path: str,
        payload: dict[str, Any] | None = None,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        url = f"{self.host}{path}"
        req_timeout = float(timeout if timeout is not None else self.timeout_sec)
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        headers = {"Content-Type": "application/json"} if payload is not None else {}
        req = urllib.request.Request(url, data=data, headers=headers, method="POST" if data else "GET")
        try:
            with urllib.request.urlopen(req, timeout=req_timeout) as resp:
                body = resp.read().decode("utf-8", errors="replace")
                return json.loads(body) if body.strip() else {}
        except urllib.error.URLError as exc:
            if isinstance(exc.reason, (TimeoutError, socket.timeout)):
                raise QwenTimeoutError(f"Ollama request timed out after {req_timeout:.1f}s.") from exc
            raise QwenUnavailableError(f"Could not connect to local Ollama at {self.host}: {exc}") from exc
        except (TimeoutError, socket.timeout) as exc:
            raise QwenTimeoutError(f"Ollama request timed out after {req_timeout:.1f}s.") from exc
        except Exception as exc:
            raise QwenImageError(f"Ollama HTTP error on '{path}': {exc}") from exc

    def list_local_models(self) -> list[str]:
        """Return locally pulled Ollama model names."""
        data = self._http_json("/api/tags", payload=None, timeout=10.0)
        models = data.get("models") or []
        return [str(m.get("name")) for m in models if m.get("name")]

    def is_available(self) -> tuple[bool, str]:
        """Check whether Ollama service is reachable and `qwen2.5vl:3b` is pulled."""
        try:
            models = self.list_local_models()
        except QwenImageError as exc:
            return False, str(exc)

        if self.model_name in models:
            return True, f"Ready ({self.model_name} via local Ollama at {self.host})"
        base = self.model_name.split(":")[0]
        if any(m == self.model_name or m.startswith(f"{base}:") for m in models):
            return True, f"Ready ({self.model_name} matched in local Ollama models)"
        return (
            False,
            f"Ollama is running, but '{self.model_name}' is not downloaded. "
            f"Run: `ollama pull {self.model_name}`",
        )

    def get_running_processor_info(self) -> dict[str, Any]:
        """Inspect `/api/ps` so GPU/CPU execution is reported honestly from Ollama."""
        try:
            ps = self._http_json("/api/ps", payload=None, timeout=5.0)
        except QwenImageError:
            return {"execution_device": "unknown", "vram_bytes": None, "ram_bytes": None}

        for m in ps.get("models") or []:
            if str(m.get("name", "")).startswith(self.model_name.split(":")[0]):
                size_total = int(m.get("size") or 0)
                size_vram = int(m.get("size_vram") or 0)
                size_ram = max(0, size_total - size_vram)
                if size_vram > 0 and size_ram == 0:
                    exec_dev = "gpu"
                elif size_vram > 0 and size_ram > 0:
                    exec_dev = "gpu_cpu_hybrid"
                elif size_total > 0:
                    exec_dev = "cpu"
                else:
                    exec_dev = "unknown"
                return {
                    "execution_device": exec_dev,
                    "vram_mb": round(size_vram / (1024.0 * 1024.0), 1),
                    "ram_mb": round(size_ram / (1024.0 * 1024.0), 1),
                    "total_model_mb": round(size_total / (1024.0 * 1024.0), 1),
                }
        return {"execution_device": "unknown", "vram_mb": None, "ram_mb": None}

    def unload_model(self) -> None:
        """Unload Qwen from Ollama VRAM/RAM before running Florence-2 sequentially."""
        try:
            self._http_json(
                "/api/generate",
                payload={"model": self.model_name, "keep_alive": 0},
                timeout=10.0,
            )
        except QwenImageError:
            pass

    @staticmethod
    def compute_sha256(image_path: Path) -> str:
        h = hashlib.sha256()
        with image_path.open("rb") as fh:
            for chunk in iter(lambda: fh.read(65536), b""):
                h.update(chunk)
        return h.hexdigest()

    def prepare_image_payload(self, image_path: str | Path) -> tuple[str, dict[str, Any]]:
        """Validate, hash, and resize an in-memory copy without touching the original file."""
        path = Path(image_path).expanduser().resolve()
        if not path.is_file():
            raise QwenImageError(f"Image file not found: {path}")
        if path.suffix.lower() not in SUPPORTED_IMAGE_EXTENSIONS:
            raise QwenImageError(
                f"Unsupported image format '{path.suffix}'. "
                f"Supported formats: {sorted(SUPPORTED_IMAGE_EXTENSIONS)}"
            )

        sha256 = self.compute_sha256(path)
        try:
            with Image.open(path) as img:
                img = ImageOps.exif_transpose(img).convert("RGB")
                orig_w, orig_h = img.size
                max_side = max(orig_w, orig_h)
                was_resized = False
                if max_side > self.max_image_edge:
                    scale = self.max_image_edge / float(max_side)
                    new_w = max(1, int(round(orig_w * scale)))
                    new_h = max(1, int(round(orig_h * scale)))
                    work_img = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
                    was_resized = True
                else:
                    work_img = img
                    new_w, new_h = orig_w, orig_h

                buf = io.BytesIO()
                work_img.save(buf, format="JPEG", quality=92)
                b64 = base64.b64encode(buf.getvalue()).decode("ascii")
        except Exception as exc:
            raise QwenImageError(f"Could not read/decode image '{path}': {exc}") from exc

        metadata = {
            "source_path": str(path),
            "filename": path.name,
            "format": path.suffix.lower().lstrip("."),
            "sha256": sha256,
            "original_dimensions": {"width": orig_w, "height": orig_h},
            "analyzed_dimensions": {"width": new_w, "height": new_h},
            "was_resized_for_inference": was_resized,
            "original_file_modified": False,
        }
        return b64, metadata

    def chat_with_image(
        self,
        system_prompt: str,
        user_prompt: str,
        image_base64: str,
    ) -> tuple[str, dict[str, Any]]:
        """Send a single local multimodal chat request via `ollama` SDK or local HTTP."""
        ok, msg = self.is_available()
        if not ok:
            raise QwenUnavailableError(msg)

        t0 = time.perf_counter()
        raw_content = ""
        client_backend = "http_loopback"

        try:
            import ollama  # Available in isolated .venv_qwen (or if installed)

            client_backend = "ollama_python_sdk"
            client = ollama.Client(host=self.host, timeout=self.timeout_sec)
            resp = client.chat(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt, "images": [image_base64]},
                ],
                format="json",
                options={"temperature": 0.1, "num_predict": 900},
                keep_alive="2m",
            )
            if isinstance(resp, dict):
                raw_content = str((resp.get("message") or {}).get("content") or "")
            else:
                raw_content = str(getattr(getattr(resp, "message", None), "content", "") or "")
        except ImportError:
            payload = {
                "model": self.model_name,
                "stream": False,
                "format": "json",
                "options": {"temperature": 0.1, "num_predict": 900},
                "keep_alive": "2m",
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt, "images": [image_base64]},
                ],
            }
            resp = self._http_json("/api/chat", payload=payload, timeout=self.timeout_sec)
            raw_content = str((resp.get("message") or {}).get("content") or "")
        except QwenImageError:
            raise
        except Exception as exc:
            err_l = str(exc).lower()
            if "timed out" in err_l or "timeout" in err_l:
                raise QwenTimeoutError(f"Ollama request timed out: {exc}") from exc
            raise QwenImageError(f"Ollama chat failed: {exc}") from exc

        elapsed = round(time.perf_counter() - t0, 3)
        proc_info = self.get_running_processor_info()
        runtime_metrics = {
            "processing_time_sec": elapsed,
            "client_backend": client_backend,
            **proc_info,
        }
        return raw_content, runtime_metrics
