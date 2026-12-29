"""Tests for Stage 3.1 Florence-2 attribute extraction improvements."""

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

from attribute_extraction import (  # noqa: E402
    AttributeSchemaError,
    DEFAULT_CHECKPOINT,
    FlorenceAttributeAnalyzer,
    process_florence_output,
    validate_attribute_report,
)

SAMPLE_SELECTION_JSON = (
    PROJECT_ROOT / "outputs" / "selection_reports" / "IMG_20230624_073607_PERSON_001_selection.json"
)


class TestStage31FieldIsolationUnit(unittest.TestCase):
    """Strict isolation tests preventing cross-field leakage and fabrication."""

    def _make_crop(self, tmp: str) -> Path:
        p = Path(tmp) / "crop.jpg"
        cv2.imwrite(str(p), np.full((320, 220, 3), 150, dtype=np.uint8))
        return p

    def test_hair_never_leaks_into_clothing_and_clothing_never_leaks_into_hair(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            crop = self._make_crop(tmp)
            # Deliberately tricky mixed sentence that broke Stage 3 sentence-level parsing!
            tricky_sentence = (
                "A person is standing wearing dark trousers and has short curly black hair, "
                "a white button-up shirt with blue stripes, and no glasses."
            )
            report = process_florence_output(
                image_id="mixed.jpg",
                person_id="PERSON_001",
                source_crop_path=crop,
                checkpoint=DEFAULT_CHECKPOINT,
                detailed_caption=tricky_sentence,
            )
            validate_attribute_report(report)

            # Check ALL clothing fields contain NO hair tokens!
            for k, entry in report["clothing"].items():
                val = (entry["value"] or "").lower()
                for forbidden in ("hair", "curly", "braid", "ponytail", "mustache", "beard"):
                    self.assertNotIn(forbidden, val, f"Hair word '{forbidden}' leaked into clothing.{k}: {val}")

            # Check ALL hair fields contain NO clothing tokens!
            for k, entry in report["hair"].items():
                val = (entry["value"] or "").lower()
                for forbidden in ("trousers", "shirt", "pants", "jeans", "stripes", "jacket"):
                    self.assertNotIn(forbidden, val, f"Clothing word '{forbidden}' leaked into hair.{k}: {val}")

            # Verify exact atomic extraction
            self.assertEqual(report["clothing"]["lower_body_type"]["value"], "trousers")
            self.assertEqual(report["clothing"]["upper_body_type"]["value"], "button-up shirt")
            self.assertEqual(report["hair"]["colour"]["value"], "black")
            self.assertEqual(report["hair"]["hairstyle"]["value"], "curly")
            self.assertEqual(report["hair"]["approximate_length"]["value"], "short")
            self.assertEqual(report["posture"]["pose"]["value"], "standing")

            # Negated "no glasses" must NOT be reported as present!
            self.assertIsNone(report["accessories"]["glasses"]["value"])
            self.assertEqual(report["accessories"]["glasses"]["visibility"], "not_visible")

    def test_missing_accessories_and_unobservable_fields_not_fabricated(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            crop = self._make_crop(tmp)
            report = process_florence_output(
                image_id="minimal.jpg",
                person_id="PERSON_001",
                source_crop_path=crop,
                checkpoint=DEFAULT_CHECKPOINT,
                detailed_caption="A person wearing a plain green t-shirt.",
            )
            validate_attribute_report(report)
            for acc_key, acc_entry in report["accessories"].items():
                self.assertIsNone(acc_entry["value"], f"Fabricated accessory: {acc_key}")
                self.assertEqual(acc_entry["visibility"], "not_visible")
                self.assertIsNone(acc_entry["confidence"])
            self.assertIsNone(report["clothing"]["footwear"]["value"])
            self.assertIn("clothing.footwear", report["uncertain_or_unobservable_attributes"])
            self.assertIn("hair.colour", report["uncertain_or_unobservable_attributes"])
            self.assertIn("accessories.watch", report["uncertain_or_unobservable_attributes"])

    def test_echoed_compound_ovd_prompt_never_contaminates_fields(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            crop = self._make_crop(tmp)
            report = process_florence_output(
                image_id="echo.jpg",
                person_id="PERSON_001",
                source_crop_path=crop,
                checkpoint=DEFAULT_CHECKPOINT,
                detailed_caption="A person wearing a white shirt.",
                ovd_labels=["backpack . bag . glasses . watch . hat . shoes . jewelry . strap"],
            )
            validate_attribute_report(report)
            self.assertIsNone(report["clothing"]["footwear"]["value"])
            for acc_key, acc_entry in report["accessories"].items():
                self.assertIsNone(acc_entry["value"], f"Echoed OVD leaked into accessories.{acc_key}")

    def test_uniform_held_object_and_ocr_extraction(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            crop = self._make_crop(tmp)
            report = process_florence_output(
                image_id="guard.jpg",
                person_id="PERSON_001",
                source_crop_path=crop,
                checkpoint=DEFAULT_CHECKPOINT,
                detailed_caption="A man is wearing a blue uniform. He is holding a small cake in his hand. There is a window behind the man.",
                short_caption="A man in an Ansec uniform holding a cake.",
                dense_region_labels=["AnSEC officer", "hat"],
                od_labels=["hat", "human face", "person"],
                ocr_text="ANSEC H.R. SERVICES LTD.",
            )
            validate_attribute_report(report)
            self.assertEqual(report["clothing"]["upper_body_type"]["value"], "uniform")
            self.assertEqual(report["clothing"]["primary_colour"]["value"], "blue")
            self.assertIsNone(report["clothing"]["lower_body_type"]["value"])
            self.assertEqual(report["accessories"]["hat"]["value"], "hat")
            self.assertEqual(report["posture"]["objects_being_carried"]["value"], "small cake")
            self.assertIn("ANSEC", report["clothing"]["distinctive_details"]["value"])
            self.assertIn("ANSEC", report["other_observable_features"]["distinguishing_details"]["value"])
            self.assertIsNone(report["hair"]["colour"]["value"])
            self.assertIsNone(report["hair"]["hairstyle"]["value"])
            self.assertIsNone(report["hair"]["approximate_length"]["value"])

    def test_schema_validator_rejects_bad_visibility_and_fake_confidence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            crop = self._make_crop(tmp)
            report = process_florence_output(
                image_id="ok.jpg",
                person_id="PERSON_001",
                source_crop_path=crop,
                checkpoint=DEFAULT_CHECKPOINT,
                detailed_caption="A person wearing a blue shirt.",
            )
            report["clothing"]["upper_body_type"]["visibility"] = "invented_state"
            with self.assertRaises(AttributeSchemaError):
                validate_attribute_report(report)

            report["clothing"]["upper_body_type"]["visibility"] = "clearly_visible"
            report["clothing"]["upper_body_type"]["confidence"] = 1.7
            with self.assertRaises(AttributeSchemaError):
                validate_attribute_report(report)


@unittest.skipUnless(
    SAMPLE_SELECTION_JSON.is_file(),
    "Stage 2 selection report not found; run Stage 2 selection first.",
)
class TestStage31FlorenceIntegration(unittest.TestCase):
    """Real multi-task Florence-2 test on the Stage 2 selected person crop."""

    def test_multitask_florence_on_stage2_crop_and_raw_outputs(self) -> None:
        analyzer = FlorenceAttributeAnalyzer(checkpoint=DEFAULT_CHECKPOINT, run_targeted_tasks=True)
        report = analyzer.analyze_from_selection_report(
            SAMPLE_SELECTION_JSON,
            save_raw=True,
            save_report=True,
        )
        validate_attribute_report(report)
        self.assertEqual(report["analysis_status"], "completed")
        self.assertTrue(report["general_description"])
        self.assertTrue(Path(report["raw_output_path"]).is_file())
        self.assertTrue(Path(report["report_path"]).is_file())

        # Verify zero fabricated confidence scores anywhere
        for sec in ("clothing", "hair", "accessories", "posture", "other_observable_features"):
            for k, entry in report[sec].items():
                self.assertIsNone(entry["confidence"], f"Confidence unexpectedly populated at {sec}.{k}")

        # Verify all 5 non-forced raw task outputs were saved
        raw = json.loads(Path(report["raw_output_path"]).read_text(encoding="utf-8"))
        for task in (
            "<MORE_DETAILED_CAPTION>",
            "<CAPTION>",
            "<DENSE_REGION_CAPTION>",
            "<OD>",
            "<OCR>",
        ):
            self.assertIn(task, raw["tasks"])

        # Verify absent items (glasses, watch, hat, footwear) were NOT fabricated on upper-body crop!
        self.assertIsNone(report["accessories"]["glasses"]["value"])
        self.assertIsNone(report["accessories"]["watch"]["value"])
        self.assertIsNone(report["accessories"]["hat"]["value"])
        self.assertIsNone(report["clothing"]["footwear"]["value"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
