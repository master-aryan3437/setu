# SETU Visual AI — YOLOv11 Detection Module

Modular computer-vision workspace integrating your **already-trained YOLOv11 (`best.pt`)** detector without retraining, overwriting, or downloading any replacement YOLO model.

## Project Structure

```text
SETU-Visual-AI/
├── models/
│   └── person_detection/
│       └── best.pt                  # Place your real trained YOLOv11 weights here
├── src/
│   ├── detection/
│   │   ├── __init__.py
│   │   └── yolo_detector.py         # SETUYoloDetector implementation
│   ├── annotation/
│   │   └── bounding_boxes.py        # Future interactive bounding-box selection
│   ├── attribute_extraction/
│   │   └── florence_analyzer.py     # Future Florence-2 integration (deferred)
│   ├── json_generation/
│   │   └── report_generator.py      # Detection JSON writer + future attribute reports
│   └── main.py                      # Entry point (`python src/main.py`)
├── inputs/
│   └── images/                      # Place test images (.jpg/.png/.webp/etc.) here
├── outputs/
│   ├── annotated_images/            # Output images with human bounding boxes
│   ├── person_crops/                # Reserved for cropped person outputs
│   └── json_reports/                # Structured detection JSON reports
├── tests/
│   └── test_yolo_detector.py        # Unit & real-weights integration tests
├── requirements.txt
└── README.md
```

## Local Environment Status (Verified)

- **OS:** Windows
- **Python installed:** `3.14` (64-bit) — *note: your spec mentioned Python 3.11; create a 3.11 venv if you specifically require 3.11.*
- **PyTorch:** `2.11.0+cu128`
- **CUDA available:** `True` (`CUDA 12.8`, **`NVIDIA GeForce RTX 2050`**)
- **Ultralytics:** `8.4.164`
- **OpenCV:** `5.1.0`
- **Pillow:** `12.3.0`

## Required Manual Actions Before Live Inference

1. Copy your real trained YOLOv11 checkpoint into:
   `models/person_detection/best.pt`
2. Place one or more test photos (`.jpg`, `.jpeg`, `.png`, `.bmp`, `.webp`, `.tif`, `.tiff`) into:
   `inputs/images/`

## How to Run

From inside `SETU-Visual-AI/`:

```powershell
# Run with default weights and first image in inputs/images/
python src/main.py

# Or specify options explicitly
python src/main.py --image inputs/images/test.jpg --conf 0.25 --imgsz 640

# If your human class has a custom trained name (check printed class list):
python src/main.py --human-classes human

# Draw non-human trained classes as well
python src/main.py --draw-all
```

Outputs are saved automatically to:
- `outputs/annotated_images/<stem>_annotated.<ext>`
- `outputs/json_reports/<stem>_detection.json`

## Running Tests

```powershell
python -m unittest discover -s tests -v
```

- Error-handling and JSON-writer unit tests always run.
- Model-loading, class-mapping, blank-image, and real-image integration tests run automatically once `models/person_detection/best.pt` (and images in `inputs/images/`) are present.

## Future Modules (Deferred)

- `src/annotation/bounding_boxes.py` — interactive bounding-box review/selection.
- `src/attribute_extraction/florence_analyzer.py` — Florence-2 attribute extraction.
- `src/json_generation/report_generator.py` — full visual attribute report schema.
