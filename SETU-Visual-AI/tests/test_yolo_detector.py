"""Tests for SETU Visual AI YOLOv11 detection module.

Unit tests covering error handling and JSON report serialization always run.
Integration tests requiring the real trained `models/person_detection/best.pt`
weights and sample images skip cleanly until those real files are provided.
No fake models or fabricated detection results are used.
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from detection.yolo_detector import (  # noqa: E402
    InvalidClassMappingError,
    InvalidImageError,
    ModelWeightsNotFoundError,
    SETUYoloDetector,
    SUPPORTED_IMAGE_EXTENSIONS,
)
from json_generation.report_generator import VisualReportGenerator  # noqa: E402

WEIGHTS_PATH = PROJECT_ROOT / "models" / "person_detection" / "best.pt"
INPUT_IMAGES_DIR = PROJECT_ROOT / "inputs" / "images"


def _find_input_images() -> list[Path]:
    if not INPUT_IMAGES_DIR.is_dir():
        return []
    return [
        p
        for p in sorted(INPUT_IMAGES_DIR.iterdir())
        if p.is_file() and p.suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS
    ]


class TestSETUYoloDetectorUnit(unittest.TestCase):
    """Tests that do not require trained `best.pt` weights."""

    def test_missing_weights_raises_clear_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "does_not_exist_best.pt"
            with self.assertRaises(ModelWeightsNotFoundError):
                SETUYoloDetector(weights_path=missing)

    def test_json_report_writer_creates_valid_json(self) -> None:
        sample_payload = {
            "source_image": "example.jpg",
            "image_width": 640,
            "image_height": 480,
            "total_people_detected": 0,
            "people": [],
        }
        with tempfile.TemporaryDirectory() as tmp:
            out_file = Path(tmp) / "reports" / "example_detection.json"
            saved = VisualReportGenerator.save_detection_report(sample_payload, out_file)
            self.assertTrue(saved.is_file())
            loaded = json.loads(saved.read_text(encoding="utf-8"))
            self.assertEqual(loaded, sample_payload)

    def test_invalid_image_path_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad_path = Path(tmp) / "missing.jpg"
            with self.assertRaises(InvalidImageError):
                SETUYoloDetector._load_image(bad_path)

    def test_unsupported_extension_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            txt_file = Path(tmp) / "notes.txt"
            txt_file.write_text("not an image", encoding="utf-8")
            with self.assertRaises(InvalidImageError):
                SETUYoloDetector._load_image(txt_file)

    def test_corrupted_image_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad_jpg = Path(tmp) / "corrupt.jpg"
            bad_jpg.write_bytes(b"not-a-valid-jpeg-stream")
            with self.assertRaises(InvalidImageError):
                SETUYoloDetector._load_image(bad_jpg)


@unittest.skipUnless(
    WEIGHTS_PATH.is_file(),
    "Real YOLOv11 weights not found at models/person_detection/best.pt.",
)
class TestSETUYoloDetectorIntegration(unittest.TestCase):
    """Integration tests executed only against the real trained `best.pt`."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp_dir = tempfile.TemporaryDirectory()
        cls.detector = SETUYoloDetector(
            weights_path=WEIGHTS_PATH,
            imgsz=640,
            annotated_output_dir=Path(cls.tmp_dir.name) / "annotated",
        )

    @classmethod
    def tearDownClass(cls) -> None:
        cls.tmp_dir.cleanup()

    def test_model_loads_and_exposes_class_names(self) -> None:
        names = self.detector.get_class_names()
        self.assertIsInstance(names, dict)
        self.assertGreater(len(names), 0)

    def test_invalid_human_class_mapping_raises(self) -> None:
        with self.assertRaises(InvalidClassMappingError):
            self.detector.set_human_classes(["__definitely_not_a_trained_class__"])

    def test_no_person_blank_image(self) -> None:
        import cv2
        import numpy as np

        blank_path = Path(self.tmp_dir.name) / "blank.png"
        cv2.imwrite(str(blank_path), np.zeros((640, 640, 3), dtype=np.uint8))
        report = self.detector.detect(blank_path, save_annotated=True)
        self.assertEqual(report["total_people_detected"], 0)
        self.assertEqual(report["people"], [])
        self.assertTrue(Path(report["annotated_image"]).is_file())

    def test_real_input_image_detection_and_outputs(self) -> None:
        images = _find_input_images()
        if not images:
            self.skipTest("No sample images found in inputs/images/.")
        report = self.detector.detect(images[0], save_annotated=True)
        for key in (
            "source_image",
            "image_width",
            "image_height",
            "total_people_detected",
            "people",
        ):
            self.assertIn(key, report)
        self.assertTrue(Path(report["annotated_image"]).is_file())
        for person in report["people"]:
            self.assertIn("person_id", person)
            self.assertIn("class", person)
            self.assertIn("confidence", person)
            bb = person["bounding_box"]
            self.assertLessEqual(bb["x1"], bb["x2"])
            self.assertLessEqual(bb["y1"], bb["y2"])

        json_out = Path(self.tmp_dir.name) / "json" / "report.json"
        saved = VisualReportGenerator.save_detection_report(report, json_out)
        self.assertTrue(saved.is_file())
        self.assertEqual(json.loads(saved.read_text(encoding="utf-8")), report)


if __name__ == "__main__":
    unittest.main(verbosity=2)
