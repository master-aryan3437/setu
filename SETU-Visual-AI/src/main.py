"""CLI entry point for SETU Visual AI YOLOv11 detection.

Run from the `SETU-Visual-AI/` directory:
    python src/main.py
Or pass explicit arguments:
    python src/main.py --image inputs/images/test.jpg --human-classes human
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Ensure `src/` is importable when invoked directly as `python src/main.py`.
SRC_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SRC_DIR.parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from detection.yolo_detector import (  # noqa: E402
    SETUDetectionError,
    SETUYoloDetector,
    SUPPORTED_IMAGE_EXTENSIONS,
)
from json_generation.report_generator import VisualReportGenerator  # noqa: E402

DEFAULT_WEIGHTS = PROJECT_ROOT / "models" / "person_detection" / "best.pt"
DEFAULT_INPUT_DIR = PROJECT_ROOT / "inputs" / "images"
DEFAULT_ANNOTATED_DIR = PROJECT_ROOT / "outputs" / "annotated_images"
DEFAULT_REPORT_DIR = PROJECT_ROOT / "outputs" / "json_reports"


def find_first_input_image(input_dir: Path) -> Path | None:
    """Locate the first supported image inside `inputs/images/`."""
    if not input_dir.is_dir():
        return None
    for candidate in sorted(input_dir.iterdir()):
        if (
            candidate.is_file()
            and candidate.suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS
        ):
            return candidate
    return None


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="SETU Visual AI — YOLOv11 person & multi-class detection"
    )
    parser.add_argument(
        "--weights",
        type=Path,
        default=DEFAULT_WEIGHTS,
        help="Path to existing trained YOLOv11 best.pt weights.",
    )
    parser.add_argument(
        "--image",
        type=Path,
        default=None,
        help="Path to input image. Defaults to first image in inputs/images/.",
    )
    parser.add_argument(
        "--imgsz",
        type=int,
        default=640,
        help="Inference image size (default: 640).",
    )
    parser.add_argument(
        "--conf",
        type=float,
        default=0.25,
        help="Confidence threshold (default: 0.25).",
    )
    parser.add_argument(
        "--human-classes",
        nargs="+",
        default=None,
        help="Explicit trained class name(s) representing humans.",
    )
    parser.add_argument(
        "--device",
        type=str,
        default=None,
        help="Optional device override (e.g. 'cuda:0' or 'cpu').",
    )
    parser.add_argument(
        "--draw-all",
        action="store_true",
        help="Also draw bounding boxes for non-human trained classes.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    try:
        detector = SETUYoloDetector(
            weights_path=args.weights,
            imgsz=args.imgsz,
            confidence_threshold=args.conf,
            human_classes=args.human_classes,
            device=args.device,
            annotated_output_dir=DEFAULT_ANNOTATED_DIR,
        )
    except SETUDetectionError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    image_path = args.image or find_first_input_image(DEFAULT_INPUT_DIR)
    if image_path is None:
        print(
            f"[ERROR] No input images found in: {DEFAULT_INPUT_DIR}\n"
            f"Supported formats: {sorted(SUPPORTED_IMAGE_EXTENSIONS)}\n"
            "Place a test image in 'inputs/images/' or pass '--image <path>'.",
            file=sys.stderr,
        )
        return 1

    try:
        report = detector.detect(
            image_path=image_path,
            save_annotated=True,
            draw_all_classes=args.draw_all,
        )
    except SETUDetectionError as exc:
        print(f"[ERROR] Detection failed: {exc}", file=sys.stderr)
        return 1

    report_path = DEFAULT_REPORT_DIR / f"{Path(image_path).stem}_detection.json"
    VisualReportGenerator.save_detection_report(report, report_path)

    print("\n=== SETU Visual AI Detection Summary ===")
    print(f"Source image           : {report['source_image']}")
    print(f"Dimensions             : {report['image_width']} x {report['image_height']}")
    print(f"Total detections (all) : {report['total_detections']}")
    print(f"Total people detected  : {report['total_people_detected']}")
    if report["people"]:
        for person in report["people"]:
            bb = person["bounding_box"]
            print(
                f"  - {person['person_id']}: class={person['class']}, "
                f"conf={person['confidence']:.4f}, "
                f"box=({bb['x1']}, {bb['y1']}, {bb['x2']}, {bb['y2']})"
            )
    else:
        print("  - No human detections above the current confidence threshold.")
    print(f"Annotated image saved  : {report['annotated_image']}")
    print(f"JSON report saved      : {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
