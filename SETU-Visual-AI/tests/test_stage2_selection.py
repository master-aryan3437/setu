"""Stage 2 end-to-end tests: selection, highlighting, cropping, and JSON reports.

Uses `inputs/images/stage2_test.jpg` when present, otherwise tests against the
real photograph available in `inputs/images/` (e.g. `IMG_20230624_073607.jpg`).
Reports actual model detections only — never fabricates detections.
"""

from __future__ import annotations

import hashlib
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

from annotation import (  # noqa: E402
    BoundingBoxSelector,
    CropError,
    InvalidSelectionError,
    crop_person,
)
from detection import (  # noqa: E402
    SETUYoloDetector,
    SUPPORTED_IMAGE_EXTENSIONS,
)
from json_generation import VisualReportGenerator  # noqa: E402

WEIGHTS_PATH = PROJECT_ROOT / "models" / "person_detection" / "best.pt"
INPUT_DIR = PROJECT_ROOT / "inputs" / "images"
PREFERRED_IMAGE = INPUT_DIR / "stage2_test.jpg"


def _resolve_test_image() -> Path | None:
    if PREFERRED_IMAGE.is_file():
        return PREFERRED_IMAGE
    if not INPUT_DIR.is_dir():
        return None
    for candidate in sorted(INPUT_DIR.iterdir()):
        if candidate.is_file() and candidate.suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS:
            return candidate
    return None


def _sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


class TestStage2ValidationUnit(unittest.TestCase):
    """Unit tests covering invalid selections and invalid crop bounds."""

    def test_invalid_selection_id_raises(self) -> None:
        sample_people = [
            {
                "person_id": "PERSON_001",
                "class": "human",
                "confidence": 0.85,
                "bounding_box": {"x1": 10, "y1": 10, "x2": 100, "y2": 200},
            }
        ]
        selector = BoundingBoxSelector(sample_people)
        self.assertEqual(selector.get_label("PERSON_001"), "Person 1")
        with self.assertRaises(InvalidSelectionError):
            selector.get_person("PERSON_999")

    def test_empty_crop_region_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            img_path = Path(tmp) / "tiny.png"
            cv2.imwrite(str(img_path), np.zeros((100, 100, 3), dtype=np.uint8))
            bad_person = {
                "person_id": "PERSON_001",
                "class": "human",
                "confidence": 0.5,
                "bounding_box": {"x1": 80, "y1": 80, "x2": 40, "y2": 20},
            }
            with self.assertRaises(CropError):
                crop_person(img_path, bad_person, output_dir=Path(tmp) / "crops")


@unittest.skipUnless(
    WEIGHTS_PATH.is_file() and _resolve_test_image() is not None,
    "Requires real best.pt and at least one real photograph in inputs/images/.",
)
class TestStage2RealImageWorkflow(unittest.TestCase):
    """Real end-to-end Stage 2 test against the user's photograph."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.test_image = _resolve_test_image()
        assert cls.test_image is not None
        cls.original_sha = _sha256(cls.test_image)
        cls.tmp_dir = tempfile.TemporaryDirectory()
        cls.detector = SETUYoloDetector(
            weights_path=WEIGHTS_PATH,
            imgsz=640,
            annotated_output_dir=Path(cls.tmp_dir.name) / "annotated",
        )
        cls.detection = cls.detector.detect(cls.test_image, save_annotated=True)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.tmp_dir.cleanup()

    def test_multiple_people_separate_ids_selection_switching_crops_and_json(self) -> None:
        people = self.detection["people"]
        self.assertGreaterEqual(
            len(people),
            1,
            f"Model detected 0 people in {self.test_image.name}.",
        )

        selector = BoundingBoxSelector(people)
        ids = selector.available_ids()
        self.assertEqual(len(ids), len(set(ids)), "Person IDs must be unique.")

        crops_dir = Path(self.tmp_dir.name) / "crops"
        reports_dir = Path(self.tmp_dir.name) / "selection_reports"
        generated_crops: list[tuple[int, int]] = []
        overlays: list[np.ndarray] = []

        # Test selecting each detected person (including switching from 1 -> 2 -> 1 if >=2).
        sequence = ids[:2] + ([ids[0]] if len(ids) >= 2 else [])
        for step, pid in enumerate(sequence):
            status = "selected" if step == 0 else "updated"
            person = selector.get_person(pid)
            label = selector.get_label(pid)
            self.assertTrue(label.startswith("Person "))

            overlay = selector.render_overlay(self.test_image, selected_person_id=pid)
            self.assertEqual(overlay.shape[0], self.detection["image_height"])
            self.assertEqual(overlay.shape[1], self.detection["image_width"])
            overlays.append(overlay)

            crop_info = crop_person(self.test_image, person, output_dir=crops_dir)
            crop_file = Path(crop_info["crop_path"])
            self.assertTrue(crop_file.is_file())
            self.assertGreater(crop_info["crop_width"], 0)
            self.assertGreater(crop_info["crop_height"], 0)
            generated_crops.append((crop_info["crop_width"], crop_info["crop_height"]))

            report = VisualReportGenerator.build_selection_report(
                original_image_path=self.test_image,
                image_width=self.detection["image_width"],
                image_height=self.detection["image_height"],
                selected_person=person,
                selected_person_label=label,
                crop_path=crop_info["crop_path"],
                selection_status=status,
                total_people_detected=len(people),
                device=self.detection["device"],
                imgsz=self.detection["imgsz"],
            )
            saved_json = VisualReportGenerator.save_selection_report(
                report, reports_dir / f"{self.test_image.stem}_{pid}_{step}.json"
            )
            self.assertTrue(saved_json.is_file())

            loaded = json.loads(saved_json.read_text(encoding="utf-8"))
            for key in (
                "original_image_path",
                "image_dimensions",
                "selected_person_id",
                "class_name",
                "confidence",
                "bounding_box",
                "selected_crop_path",
                "selection_timestamp",
                "selection_status",
            ):
                self.assertIn(key, loaded)
            self.assertEqual(loaded["selected_person_id"], pid)
            self.assertEqual(loaded["selection_status"], status)
            self.assertEqual(loaded["class_name"], person["class"])

        if len(ids) >= 2:
            # Verify switching highlight visibly changes the rendered overlay!
            self.assertFalse(
                np.array_equal(overlays[0], overlays[1]),
                "Highlighting Person 2 must visually differ from highlighting Person 1.",
            )

        # Confirm the original photograph was never modified.
        self.assertEqual(_sha256(self.test_image), self.original_sha)


if __name__ == "__main__":
    unittest.main(verbosity=2)
