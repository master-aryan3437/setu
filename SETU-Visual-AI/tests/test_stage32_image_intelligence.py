"""Tests for Stage 3.2 Image Intelligence quality, restoration, and comparison."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from image_intelligence import (  # noqa: E402
    EnhancementManager,
    ImageQualityAnalyzer,
    build_and_save_comparison,
    compare_florence_reports,
    compute_sha256,
    validate_comparison_report,
    validate_enhancement_report,
    validate_quality_report,
)
from attribute_extraction import DEFAULT_CHECKPOINT, process_florence_output  # noqa: E402


class TestStage32ImageIntelligenceConditions(unittest.TestCase):
    """Tests covering clear, blurry, dark, noisy, low-res images & comparisons."""

    def _create_variants(self, tmp: Path) -> dict[str, Path]:
        # Textured sharp synthetic test pattern (clear baseline)
        base = np.full((320, 320, 3), 135, dtype=np.uint8)
        for y in range(0, 320, 20):
            cv2.line(base, (0, y), (320, y), (40, 60, 80), 2)
        for x in range(0, 320, 20):
            cv2.line(base, (x, 0), (x, 320), (220, 200, 170), 2)
        cv2.rectangle(base, (80, 80), (240, 240), (30, 120, 220), -1)
        cv2.putText(base, "SETU", (105, 175), cv2.FONT_HERSHEY_SIMPLEX, 1.4, (255, 255, 255), 3)

        paths: dict[str, Path] = {}
        variants = {
            "clear": base,
            "low_res": cv2.resize(base, (96, 96), interpolation=cv2.INTER_AREA),
            "blurry": cv2.GaussianBlur(base, (21, 21), 6.0),
            "dark": (base.astype(np.float32) * 0.22).astype(np.uint8),
            "noisy": np.clip(
                base.astype(np.int16)
                + np.random.default_rng(42).normal(0, 22, base.shape).astype(np.int16),
                0,
                255,
            ).astype(np.uint8),
        }
        for name, img in variants.items():
            out = tmp / f"{name}.png"
            cv2.imwrite(str(out), img)
            paths[name] = out
        return paths

    def test_quality_metrics_distinguish_conditions(self) -> None:
        qa = ImageQualityAnalyzer(use_pyiqa=False)
        with tempfile.TemporaryDirectory() as tmp:
            paths = self._create_variants(Path(tmp))
            reports = {k: validate_quality_report(qa.analyze_image(p)) for k, p in paths.items()}

            # Sharpness drops drastically on blurry vs clear
            self.assertGreater(
                reports["clear"]["sharpness"]["laplacian_variance"],
                reports["blurry"]["sharpness"]["laplacian_variance"] * 5,
            )
            self.assertTrue(reports["blurry"]["blur"]["blur_detected"])

            # Low resolution flagged accurately
            self.assertTrue(reports["low_res"]["image_dimensions"]["low_resolution"])
            self.assertFalse(reports["clear"]["image_dimensions"]["low_resolution"])

            # Dark image flagged underexposed
            self.assertEqual(reports["dark"]["lighting"]["exposure_status"], "underexposed_dark")
            self.assertIn("opencv_brightness_contrast", reports["dark"]["recommended_enhancements"])

            # Noisy image shows much higher noise sigma & triggers denoise recommendation
            self.assertGreater(
                reports["noisy"]["noise"]["estimated_noise_sigma"],
                reports["clear"]["noise"]["estimated_noise_sigma"] * 3,
            )
            self.assertIn("opencv_denoise", reports["noisy"]["recommended_enhancements"])

    def test_enhancement_preserves_original_and_generates_valid_reports(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            paths = self._create_variants(t)
            orig_sha = compute_sha256(paths["dark"])
            mgr = EnhancementManager(
                enhanced_dir=t / "enh",
                enhancement_report_dir=t / "erep",
                quality_report_dir=t / "qrep",
                use_pyiqa=False,
            )
            rep = mgr.enhance(
                paths["dark"],
                operations=["opencv_brightness_contrast", "opencv_mild_sharpen"],
                save_outputs=True,
            )
            validate_enhancement_report(rep)
            self.assertEqual(compute_sha256(paths["dark"]), orig_sha)
            self.assertTrue(Path(rep["enhanced_image_path"]).is_file())
            self.assertGreater(
                rep["after_quality"]["lighting"]["mean_brightness"],
                rep["before_quality"]["lighting"]["mean_brightness"],
            )

            # Test Florence comparison flags enhancement-only attributes honestly
            r_orig = process_florence_output(
                "dark.png", "PERSON_001", paths["dark"], DEFAULT_CHECKPOINT,
                detailed_caption="A person wearing a white shirt."
            )
            r_enh = process_florence_output(
                "dark_enh.png", "PERSON_001", rep["enhanced_image_path"], DEFAULT_CHECKPOINT,
                detailed_caption="A person wearing a white shirt and glasses."
            )
            comp = build_and_save_comparison(rep, r_orig, r_enh, output_dir=t / "comp")
            validate_comparison_report(comp)
            fc = comp["florence_comparison"]
            self.assertEqual(fc["consistent_attributes"]["clothing.upper_body_type"], "shirt")
            self.assertIn("accessories.glasses", fc["enhanced_only_potentially_artificial"])
            self.assertTrue(Path(comp["comparison_report_path"]).is_file())


if __name__ == "__main__":
    unittest.main(verbosity=2)
