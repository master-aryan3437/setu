"""Local HTTP JSON bridge connecting SETU-Landing portal to SETU Visual AI models.

Runs strictly on loopback (127.0.0.1:8502) and exposes:
  GET  /api/health   - Model & service readiness
  POST /api/detect   - YOLOv11 person detection + numbered bounding boxes
  POST /api/analyze  - Selected person crop + Florence-2 / Qwen2.5-VL 3B profile auto-fill

Never overwrites original inputs; temporary uploaded images stay in temp session storage.
"""

from __future__ import annotations

import base64
import json
import sys
import tempfile
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import cv2
import numpy as np

SRC_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SRC_DIR.parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from annotation import BoundingBoxSelector, crop_person, draw_selection_overlay  # noqa: E402
from attribute_extraction import FlorenceAttributeAnalyzer  # noqa: E402
from detection import SETUYoloDetector  # noqa: E402
from image_intelligence.model_comparison import ModelComparisonManager  # noqa: E402
from qwen_image_intelligence import QwenImageAnalyzer  # noqa: E402

WEIGHTS_PATH = PROJECT_ROOT / "models" / "person_detection" / "best.pt"
CROPS_DIR = PROJECT_ROOT / "outputs" / "person_crops"
TEMP_UPLOAD_DIR = Path(tempfile.gettempdir()) / "setu_bridge_uploads"

_LOCK = threading.Lock()
_DETECTOR: SETUYoloDetector | None = None
_FLORENCE: FlorenceAttributeAnalyzer | None = None
_SESSIONS: dict[str, dict[str, Any]] = {}


def _get_detector() -> SETUYoloDetector:
    global _DETECTOR
    if _DETECTOR is None:
        _DETECTOR = SETUYoloDetector(weights_path=WEIGHTS_PATH, imgsz=640, confidence_threshold=0.25)
    return _DETECTOR


def _get_florence() -> FlorenceAttributeAnalyzer:
    global _FLORENCE
    if _FLORENCE is None:
        _FLORENCE = FlorenceAttributeAnalyzer()
    return _FLORENCE


def _bgr_to_data_url(bgr: np.ndarray, quality: int = 88) -> str:
    ok, buf = cv2.imencode(".jpg", bgr, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
    if not ok:
        raise RuntimeError("Failed to encode image preview.")
    b64 = base64.b64encode(buf.tobytes()).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


def _build_profile_summary(
    person_id: str,
    model_choice: str,
    florence_rep: dict[str, Any] | None,
    qwen_rep: dict[str, Any] | None,
) -> dict[str, Any]:
    """Assemble an official, human-readable visual profile for form auto-fill."""
    profile: dict[str, str] = {}
    lines: list[str] = []
    marks: list[str] = []

    if florence_rep:
        cl = florence_rep.get("clothing") or {}
        hr = florence_rep.get("hair") or {}
        acc = florence_rep.get("accessories") or {}
        pos = florence_rep.get("posture") or {}
        oth = florence_rep.get("other_observable_features") or {}

        upper = (cl.get("upper_body_type") or {}).get("value")
        pcol = (cl.get("primary_colour") or {}).get("value")
        scol = (cl.get("secondary_colour") or {}).get("value")
        lower = (cl.get("lower_body_type") or {}).get("value")
        footwear = (cl.get("footwear") or {}).get("value")
        sleeves = (cl.get("sleeve_characteristics") or {}).get("value")
        patterns = (cl.get("patterns_and_designs") or {}).get("value")

        upper_desc = " ".join(x for x in (pcol, scol, sleeves, patterns, upper) if x).strip()
        if upper_desc:
            profile["Upper Clothing"] = upper_desc
            marks.append(upper_desc)
        if lower:
            profile["Lower Clothing"] = lower
            marks.append(lower)
        if footwear:
            profile["Footwear"] = footwear

        hair_parts = [
            (hr.get("approximate_length") or {}).get("value"),
            (hr.get("hairstyle") or {}).get("value"),
            (hr.get("colour") or {}).get("value"),
        ]
        hair_desc = " ".join(x for x in hair_parts if x).strip()
        if hair_desc:
            profile["Hair"] = hair_desc

        acc_list = [f"{k}: {v['value']}" for k, v in acc.items() if (v or {}).get("value")]
        if acc_list:
            profile["Accessories"] = ", ".join(acc_list)
            marks.extend(v["value"] for v in acc.values() if (v or {}).get("value"))

        pose = (pos.get("pose") or {}).get("value")
        carried = (pos.get("objects_being_carried") or {}).get("value")
        if pose or carried:
            profile["Posture / Carrying"] = "; ".join(x for x in (pose, f"carrying {carried}" if carried else None) if x)

        fhair = (oth.get("facial_hair") or {}).get("value")
        if fhair:
            profile["Facial Hair"] = fhair

        if florence_rep.get("general_description"):
            lines.append(f"[Florence-2 Summary] {florence_rep['general_description']}")

    if qwen_rep:
        sc = qwen_rep.get("scene") or {}
        if sc.get("description"):
            profile["Scene Context"] = f"{sc.get('environment', 'unknown')}: {sc['description']}"
            lines.append(f"[Qwen2.5-VL Scene] {sc['description']}")

        people = qwen_rep.get("people") or []
        if people:
            p0 = people[0]
            if p0.get("description"):
                lines.append(f"[Qwen2.5-VL Person] {p0['description']}")
                if not marks:
                    marks.append(p0["description"][:70])
            if p0.get("accessories") and "Accessories" not in profile:
                profile["Accessories"] = ", ".join(p0["accessories"])

        vtext = [t.get("text") for t in (qwen_rep.get("visible_text") or []) if t.get("text")]
        if vtext:
            profile["Visible Text / Badges"] = ", ".join(vtext)
            marks.append(", ".join(vtext[:2]))
            lines.append(f"[Visible Text] {', '.join(vtext)}")

        spatial = [s.get("description") for s in (qwen_rep.get("spatial_relationships") or []) if s.get("description")]
        if spatial:
            profile["Spatial Context"] = "; ".join(spatial[:3])

    if not lines and profile:
        lines.append("; ".join(f"{k}: {v}" for k, v in profile.items()))

    statement_text = (
        f"Visual Profile ({person_id}, model: {model_choice} — AI-assisted, requires human verification):\n"
        + "\n".join(lines)
    ).strip()

    return {
        "distinguishing_mark": ", ".join(dict.fromkeys(marks))[:75],
        "statement_summary": statement_text[:1200],
        "structured_profile": profile,
    }


class SETUBridgeHandler(BaseHTTPRequestHandler):
    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self) -> None:  # noqa: N802
        self._send_json(200, {"ok": True})

    def do_GET(self) -> None:  # noqa: N802
        if self.path.rstrip("/") == "/api/health":
            q_ok, q_msg = QwenImageAnalyzer().is_available()
            self._send_json(
                200,
                {
                    "ok": True,
                    "yolo_ready": WEIGHTS_PATH.is_file(),
                    "florence_ready": True,
                    "qwen_ready": q_ok,
                    "qwen_status": q_msg,
                },
            )
            return
        self._send_json(404, {"ok": False, "error": "Not found"})

    def do_POST(self) -> None:  # noqa: N802
        try:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length)
            data = json.loads(raw.decode("utf-8")) if raw else {}
        except Exception as exc:
            self._send_json(400, {"ok": False, "error": f"Invalid JSON request: {exc}"})
            return

        try:
            if self.path.rstrip("/") == "/api/detect":
                self._handle_detect(data)
            elif self.path.rstrip("/") == "/api/analyze":
                self._handle_analyze(data)
            else:
                self._send_json(404, {"ok": False, "error": "Not found"})
        except Exception as exc:
            self._send_json(500, {"ok": False, "error": str(exc)})

    def _handle_detect(self, data: dict[str, Any]) -> None:
        b64 = str(data.get("image_base64") or "")
        if "," in b64:
            b64 = b64.split(",", 1)[1]
        if not b64:
            self._send_json(400, {"ok": False, "error": "Missing image_base64."})
            return

        filename = Path(str(data.get("filename") or "upload.jpg")).name
        suffix = Path(filename).suffix.lower()
        if suffix not in {".jpg", ".jpeg", ".png", ".webp"}:
            suffix = ".jpg"

        TEMP_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        session_id = uuid.uuid4().hex[:12]
        img_path = TEMP_UPLOAD_DIR / f"{session_id}_{Path(filename).stem}{suffix}"
        img_path.write_bytes(base64.b64decode(b64))

        with _LOCK:
            detector = _get_detector()
            det = detector.detect(img_path, save_annotated=False)
            annotated_rgb = draw_selection_overlay(img_path, det["people"], selected_person_id=None)
            annotated_bgr = cv2.cvtColor(annotated_rgb, cv2.COLOR_RGB2BGR)

        _SESSIONS[session_id] = {"image_path": img_path, "detection": det}
        self._send_json(
            200,
            {
                "ok": True,
                "session_id": session_id,
                "total_people_detected": det["total_people_detected"],
                "people": det["people"],
                "annotated_image_data_url": _bgr_to_data_url(annotated_bgr),
            },
        )

    def _handle_analyze(self, data: dict[str, Any]) -> None:
        session_id = str(data.get("session_id") or "")
        person_id = str(data.get("person_id") or "")
        model_choice = str(data.get("model_choice") or "florence2").lower()

        sess = _SESSIONS.get(session_id)
        if not sess:
            self._send_json(404, {"ok": False, "error": "Detection session expired. Please re-upload photo."})
            return

        img_path: Path = sess["image_path"]
        det: dict[str, Any] = sess["detection"]
        selector = BoundingBoxSelector(det["people"])
        try:
            person_record = selector.get_person(person_id)
        except Exception as exc:
            self._send_json(400, {"ok": False, "error": str(exc)})
            return

        highlighted_rgb = draw_selection_overlay(img_path, det["people"], selected_person_id=person_id)
        highlighted_bgr = cv2.cvtColor(highlighted_rgb, cv2.COLOR_RGB2BGR)
        crop_info = crop_person(img_path, person_record, output_dir=CROPS_DIR)
        crop_path = Path(crop_info["crop_path"])
        raw_crop = np.fromfile(str(crop_path), dtype=np.uint8)
        crop_bgr = cv2.imdecode(raw_crop, cv2.IMREAD_COLOR)

        t0 = time.perf_counter()
        florence_rep: dict[str, Any] | None = None
        qwen_rep: dict[str, Any] | None = None
        comparison: dict[str, Any] | None = None

        with _LOCK:
            if model_choice == "qwen25vl":
                qwen_rep = QwenImageAnalyzer().analyze_image(crop_path, save_report=True, unload_after=True)
            elif model_choice == "both":
                mgr = ModelComparisonManager(florence_analyzer=_get_florence())
                cmp_res = mgr.run_both_sequential(crop_path, person_id=person_id, save_report=True)
                qwen_rep = cmp_res["qwen_report"]
                florence_rep = cmp_res["florence_report"]
                comparison = {k: v for k, v in cmp_res.items() if k not in {"qwen_report", "florence_report"}}
            else:
                florence_rep = _get_florence().analyze_crop(
                    crop_path=crop_path,
                    image_id=img_path.name,
                    person_id=person_id,
                    save_raw=True,
                    save_report=True,
                )

        elapsed = round(time.perf_counter() - t0, 2)
        auto_fill = _build_profile_summary(person_id, model_choice, florence_rep, qwen_rep)

        self._send_json(
            200,
            {
                "ok": True,
                "person_id": person_id,
                "model_choice": model_choice,
                "elapsed_sec": elapsed,
                "highlighted_image_data_url": _bgr_to_data_url(highlighted_bgr),
                "selected_crop_data_url": _bgr_to_data_url(crop_bgr),
                "auto_fill": auto_fill,
                "florence_report": florence_rep,
                "qwen_report": qwen_rep,
                "comparison": comparison,
            },
        )

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return


def main() -> None:
    server = ThreadingHTTPServer(("127.0.0.1", 8502), SETUBridgeHandler)
    print("SETU Visual AI Bridge listening on http://127.0.0.1:8502")
    server.serve_forever()


if __name__ == "__main__":
    main()
