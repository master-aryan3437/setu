"""Tests for Qwen2.5-VL 3B JSON schema validation and response parsing."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from qwen_image_intelligence import (  # noqa: E402
    QwenSchemaError,
    parse_qwen_response,
    validate_qwen_report,
)


class TestQwenSchemaAndParser(unittest.TestCase):
    def _meta(self) -> dict:
        return {"source_path": "sample.jpg", "sha256": "abc123"}

    def test_valid_fenced_json_parses_and_validates(self) -> None:
        raw = """```json
        {
          "scene": {
            "environment": "outdoor",
            "description": "A street corner with a parked car."
          },
          "people": [
            {
              "person_label": "Person 1",
              "description": "Person wearing a blue shirt",
              "clothing": "blue shirt",
              "clothing_colours": ["blue"],
              "posture": "standing",
              "evidence_category": "directly_visible"
            }
          ],
          "objects": [{"name": "car", "description": "white sedan", "colour": "white"}],
          "visible_text": [{"text": "STOP", "source_type": "signboard"}],
          "spatial_relationships": [{"subject": "Person 1", "relation": "beside", "object": "car"}],
          "observable_activities": [{"description": "standing near the road"}],
          "uncertainties": [{"description": "Distant license plate unreadable", "uncertainty_notes": "low resolution"}],
          "limitations": [{"type": "distance", "description": "Background objects are distant."}]
        }
        ```"""
        rep = parse_qwen_response(raw, "qwen2.5vl:3b", self._meta())
        validate_qwen_report(rep)
        self.assertEqual(rep["analysis_status"], "completed")
        self.assertEqual(rep["scene"]["environment"], "outdoor")
        self.assertEqual(len(rep["people"]), 1)
        self.assertIsNone(rep["people"][0]["confidence"])
        self.assertEqual(len(rep["spatial_relationships"]), 1)
        self.assertEqual(len(rep["uncertainties"]), 1)

    def test_empty_response_handled_without_fabrication(self) -> None:
        rep = parse_qwen_response("   ", "qwen2.5vl:3b", self._meta())
        validate_qwen_report(rep)
        self.assertEqual(rep["analysis_status"], "completed_empty_response")
        self.assertEqual(rep["people"], [])
        self.assertEqual(rep["objects"], [])
        self.assertTrue(rep["uncertainties"])

    def test_non_json_response_uses_honest_fallback(self) -> None:
        rep = parse_qwen_response("A person standing near a doorway.", "qwen2.5vl:3b", self._meta())
        validate_qwen_report(rep)
        self.assertEqual(rep["analysis_status"], "completed_unstructured_fallback")
        self.assertEqual(rep["scene"]["evidence_category"], "uncertain_interpretation")

    def test_schema_rejects_missing_keys_and_invalid_confidence(self) -> None:
        rep = parse_qwen_response('{"scene":{"environment":"indoor","description":"room"}}', "qwen2.5vl:3b", self._meta())
        bad = dict(rep)
        del bad["spatial_relationships"]
        with self.assertRaises(QwenSchemaError):
            validate_qwen_report(bad)

        rep["objects"].append(
            {
                "description": "bag",
                "evidence_category": "directly_visible",
                "confidence": 2.5,
                "uncertainty_notes": None,
            }
        )
        with self.assertRaises(QwenSchemaError):
            validate_qwen_report(rep)


if __name__ == "__main__":
    unittest.main(verbosity=2)
