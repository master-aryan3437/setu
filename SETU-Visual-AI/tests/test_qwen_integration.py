"""Real-model integration tests for Qwen2.5-VL 3B + Florence-2 + Stage 3.2.

Skips honestly when Ollama / qwen2.5vl:3b is unreachable (e.g., inside network-
isolated sandboxes) and never fabricates passing results.
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from image_intelligence.model_comparison import ModelComparisonManager  # noqa: E402
from image_intelligence.quality_analyzer import compute_sha256  # noqa: E402
from qwen_image_intelligence import QwenImageAnalyzer, validate_qwen_report  # noqa: E402

SAMPLE_PHOTO = PROJECT_ROOT / "inputs" / "images" / "IMG_20230624_073607.jpg"
GUARD_CROP = PROJECT_ROOT / "outputs" / "person_crops" / "IMG_20231208_101915_PERSON_001.jpg"


def _qwen_ready() -> bool:
    ok, _ = QwenImageAnalyzer().is_available()
    return ok


class TestQwenRealIntegration(unittest.TestCase):
    @unittest.skipUnless(_qwen_ready() and SAMPLE_PHOTO.is_file(), "Ollama qwen2.5vl:3b or sample photo unavailable")
    def test_real_qwen_analysis_preserves_original_and_validates(self) -> None:
        sha_before = compute_sha256(SAMPLE_PHOTO)
        with tempfile.TemporaryDirectory() as tmp:
            analyzer = QwenImageAnalyzer(report_dir=Path(tmp) / "qwen_reports")
            rep = analyzer.analyze_image(SAMPLE_PHOTO, save_report=True, unload_after=True)
            validate_qwen_report(rep)
            self.assertEqual(sha_before, compute_sha256(SAMPLE_PHOTO))
            self.assertTrue(Path(rep["report_path"]).is_file())
            self.assertTrue(rep["scene"]["description"])

    @unittest.skipUnless(_qwen_ready() and GUARD_CROP.is_file(), "Ollama qwen2.5vl:3b or guard crop unavailable")
    def test_real_unified_stage32_qwen_and_florence_sequential(self) -> None:
        sha_before = compute_sha256(GUARD_CROP)
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            mgr = ModelComparisonManager(
                qwen_analyzer=QwenImageAnalyzer(report_dir=t / "qwen"),
                comparison_dir=t / "cmp",
                unified_dir=t / "uni",
            )
            uni = mgr.run_unified_pipeline(GUARD_CROP, person_id="PERSON_001", use_pyiqa=False, save_reports=True)
            self.assertEqual(sha_before, compute_sha256(GUARD_CROP))
            self.assertTrue(uni["original_image_verification"]["original_preserved_unmodified"])
            self.assertTrue(Path(uni["unified_report_path"]).is_file())
            self.assertIn("quality_assessment", uni)
            self.assertIn("qwen_analysis", uni)
            self.assertIn("florence_analysis", uni)


if __name__ == "__main__":
    unittest.main(verbosity=2)
