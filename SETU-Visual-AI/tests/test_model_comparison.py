"""Tests for side-by-side Qwen2.5-VL 3B vs Florence-2 comparison manager."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from attribute_extraction import DEFAULT_CHECKPOINT, process_florence_output  # noqa: E402
from image_intelligence.model_comparison import ModelComparisonManager  # noqa: E402
from qwen_image_intelligence import parse_qwen_response  # noqa: E402


class TestModelComparison(unittest.TestCase):
    def test_comparison_report_neutral_and_saves_json_and_md(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            img = t / "scene.jpg"
            Image.new("RGB", (320, 240), (120, 130, 140)).save(img)

            qwen_rep = parse_qwen_response(
                '{"scene":{"environment":"outdoor","description":"Person beside a car"},'
                '"people":[{"person_label":"Person 1","description":"Person in red jacket","clothing":"red jacket","clothing_colours":["red"]}],'
                '"objects":[{"name":"car","description":"silver car","colour":"silver"}],'
                '"visible_text":[{"text":"EXIT","source_type":"signboard"}],'
                '"spatial_relationships":[{"subject":"Person 1","relation":"beside","object":"car"}],'
                '"observable_activities":[],"uncertainties":[{"description":"Plate blurred","uncertainty_notes":"blur"}],'
                '"limitations":[{"type":"blur","description":"Slight motion blur"}]}',
                "qwen2.5vl:3b",
                {"source_path": str(img), "sha256": "deadbeef"},
                {"processing_time_sec": 2.1, "execution_device": "gpu", "vram_mb": 2400.0, "ram_mb": 100.0},
            )
            florence_rep = process_florence_output(
                image_id="scene.jpg",
                person_id="PERSON_001",
                source_crop_path=img,
                checkpoint=DEFAULT_CHECKPOINT,
                detailed_caption="A person wearing a red jacket standing.",
                device="cuda:0",
                peak_vram_mb=620.0,
            )

            mgr = ModelComparisonManager(comparison_dir=t / "cmp", unified_dir=t / "uni")
            cmp_rep = mgr.compare_reports(
                img,
                qwen_rep,
                florence_rep,
                qwen_time_sec=2.1,
                florence_time_sec=1.4,
                save_report=True,
            )

            self.assertTrue(cmp_rep["human_verification_required"])
            self.assertIn("neither model", cmp_rep["conclusion_policy"].lower())
            self.assertTrue(Path(cmp_rep["comparison_json_path"]).is_file())
            self.assertTrue(Path(cmp_rep["comparison_md_path"]).is_file())
            self.assertTrue(cmp_rep["observations_requiring_human_review"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
