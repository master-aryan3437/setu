"""Unit & mocked tests for Qwen2.5-VL 3B manager and analyzer."""

from __future__ import annotations

import json
import socket
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from qwen_image_intelligence import (  # noqa: E402
    QwenImageAnalyzer,
    QwenImageError,
    QwenManager,
    QwenTimeoutError,
    QwenUnavailableError,
    validate_qwen_report,
)


class TestQwenImageIntelligence(unittest.TestCase):
    def _save_img(self, path: Path, fmt: str, size: tuple[int, int] = (400, 300)) -> Path:
        img = Image.new("RGB", size, color=(40, 90, 160))
        img.save(path, format=fmt)
        return path

    def test_blocks_external_hosts_for_privacy(self) -> None:
        with self.assertRaises(QwenImageError):
            QwenManager(host="https://example.com:11434")

    def test_supports_jpg_jpeg_png_webp_and_preserves_original(self) -> None:
        mgr = QwenManager(max_image_edge=200)
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            for ext, fmt in ((".jpg", "JPEG"), (".jpeg", "JPEG"), (".png", "PNG"), (".webp", "WEBP")):
                p = self._save_img(t / f"sample{ext}", fmt, size=(640, 480))
                sha_before = mgr.compute_sha256(p)
                b64, meta = mgr.prepare_image_payload(p)
                self.assertTrue(b64)
                self.assertEqual(meta["original_dimensions"], {"width": 640, "height": 480})
                self.assertEqual(meta["analyzed_dimensions"], {"width": 200, "height": 150})
                self.assertTrue(meta["was_resized_for_inference"])
                self.assertEqual(sha_before, mgr.compute_sha256(p))

    def test_invalid_path_and_unsupported_format_rejected(self) -> None:
        mgr = QwenManager()
        with self.assertRaises(QwenImageError):
            mgr.prepare_image_payload("nonexistent_12345.jpg")
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "notes.txt"
            bad.write_text("not an image", encoding="utf-8")
            with self.assertRaises(QwenImageError):
                mgr.prepare_image_payload(bad)

    def test_availability_and_unavailable_handling(self) -> None:
        mgr = QwenManager(model_name="qwen2.5vl:3b")
        with patch.object(mgr, "list_local_models", return_value=["qwen2.5vl:3b"]):
            ok, msg = mgr.is_available()
            self.assertTrue(ok)
            self.assertIn("qwen2.5vl:3b", msg)

        with patch.object(mgr, "list_local_models", return_value=["llama3:latest"]):
            ok, msg = mgr.is_available()
            self.assertFalse(ok)
            self.assertIn("ollama pull", msg)

        with patch.object(mgr, "_http_json", side_effect=QwenUnavailableError("connection refused")):
            ok, msg = mgr.is_available()
            self.assertFalse(ok)
            self.assertIn("connection refused", msg)

    def test_timeout_handling(self) -> None:
        mgr = QwenManager(timeout_sec=1.0)
        with patch("urllib.request.urlopen", side_effect=urllib.error.URLError(socket.timeout("timed out"))):
            with self.assertRaises(QwenTimeoutError):
                mgr._http_json("/api/tags")

    def test_mocked_analyzer_saves_validated_report_and_batch(self) -> None:
        mock_payload = json.dumps(
            {
                "scene": {"environment": "indoor", "description": "Office hallway"},
                "people": [],
                "objects": [{"name": "chair", "description": "blue chair", "colour": "blue"}],
                "visible_text": [],
                "spatial_relationships": [],
                "observable_activities": [],
                "uncertainties": [],
                "limitations": [],
            }
        )
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            p1 = self._save_img(t / "a.jpg", "JPEG")
            p2 = self._save_img(t / "b.png", "PNG")
            out_dir = t / "reports"

            analyzer = QwenImageAnalyzer(report_dir=out_dir)
            with patch.object(analyzer.manager, "chat_with_image", return_value=(mock_payload, {"processing_time_sec": 0.5, "execution_device": "cpu"})), \
                 patch.object(analyzer.manager, "unload_model", return_value=None):
                reps = analyzer.analyze_batch([p1, p2], save_reports=True)
                self.assertEqual(len(reps), 2)
                for r in reps:
                    validate_qwen_report(r)
                    self.assertTrue(Path(r["report_path"]).is_file())


if __name__ == "__main__":
    unittest.main(verbosity=2)
