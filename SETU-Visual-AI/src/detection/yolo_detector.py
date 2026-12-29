"""YOLOv11 detection wrapper for SETU Visual AI.

Loads an existing user-trained YOLOv11 checkpoint (`best.pt`) without
retraining, modifying, overwriting, or downloading any replacement detector.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Iterable

import cv2
import numpy as np
import torch
from ultralytics import YOLO

logger = logging.getLogger(__name__)

SUPPORTED_IMAGE_EXTENSIONS: frozenset[str] = frozenset(
    {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}
)

DEFAULT_HUMAN_CLASS_ALIASES: frozenset[str] = frozenset(
    {
        "person",
        "human",
        "people",
        "man",
        "woman",
        "adult",
        "child",
        "boy",
        "girl",
        "pedestrian",
        "individual",
        "worker",
        "farmer",
        "intruder",
    }
)


class SETUDetectionError(RuntimeError):
    """Base exception for SETU Visual AI detection failures."""


class ModelWeightsNotFoundError(SETUDetectionError, FileNotFoundError):
    """Raised when the configured `best.pt` weights file does not exist."""


class InvalidImageError(SETUDetectionError, ValueError):
    """Raised when an input image path is missing, unsupported, or unreadable."""


class InvalidClassMappingError(SETUDetectionError, ValueError):
    """Raised when configured human class names do not match the model."""


class InferenceError(SETUDetectionError):
    """Raised when model inference fails on the input image."""


class SETUYoloDetector:
    """Reusable YOLOv11 detector built around an existing `best.pt` model.

    Parameters
    ----------
    weights_path:
        Path to the existing trained YOLOv11 checkpoint (`best.pt`).
    imgsz:
        Inference image size. Defaults to 640 (matching training resolution).
    confidence_threshold:
        Minimum confidence score required to retain a detection.
    iou_threshold:
        IoU threshold for non-maximum suppression.
    human_classes:
        Optional explicit iterable of trained class names representing humans.
        When omitted, actual model class names are matched case-insensitively
        against `DEFAULT_HUMAN_CLASS_ALIASES`.
    device:
        Optional explicit device (`"cuda:0"`, `"0"`, `"cpu"`). When omitted,
        CUDA GPU is selected automatically when available with CPU fallback.
    annotated_output_dir:
        Directory where annotated photographs are saved.
    """

    def __init__(
        self,
        weights_path: str | Path,
        imgsz: int = 640,
        confidence_threshold: float = 0.25,
        iou_threshold: float = 0.45,
        human_classes: Iterable[str] | None = None,
        device: str | None = None,
        annotated_output_dir: str | Path | None = None,
    ) -> None:
        self.weights_path = Path(weights_path).expanduser().resolve()
        if not self.weights_path.is_file():
            raise ModelWeightsNotFoundError(
                f"YOLOv11 weights not found at: {self.weights_path}\n"
                "Please copy your already-trained 'best.pt' file into "
                "'models/person_detection/best.pt'. No placeholder weights "
                "were created and no model was downloaded."
            )

        if imgsz <= 0:
            raise ValueError(f"imgsz must be a positive integer, got {imgsz!r}.")
        if not (0.0 <= confidence_threshold <= 1.0):
            raise ValueError(
                f"confidence_threshold must be between 0.0 and 1.0, "
                f"got {confidence_threshold!r}."
            )
        if not (0.0 <= iou_threshold <= 1.0):
            raise ValueError(
                f"iou_threshold must be between 0.0 and 1.0, got {iou_threshold!r}."
            )

        self.imgsz = int(imgsz)
        self.confidence_threshold = float(confidence_threshold)
        self.iou_threshold = float(iou_threshold)
        self.annotated_output_dir = (
            Path(annotated_output_dir).expanduser().resolve()
            if annotated_output_dir is not None
            else Path(__file__).resolve().parents[2] / "outputs" / "annotated_images"
        )
        self.device = self._resolve_device(device)

        # Load existing local weights only (never downloads or overwrites).
        try:
            self.model = YOLO(str(self.weights_path))
        except Exception as exc:
            raise SETUDetectionError(
                f"Failed to load YOLOv11 weights from '{self.weights_path}': {exc}"
            ) from exc

        self.class_names: dict[int, str] = self._extract_class_names()
        self.human_class_names: set[str] = self._resolve_human_classes(human_classes)

        self._print_model_summary()

    @staticmethod
    def _resolve_device(requested: str | None) -> str:
        """Select GPU when available and fall back cleanly to CPU."""
        if requested is not None:
            req = requested.strip().lower()
            if req == "cpu":
                return "cpu"
            if torch.cuda.is_available():
                return requested
            logger.warning(
                "Requested device '%s' is unavailable because CUDA is not ready. "
                "Falling back to CPU.",
                requested,
            )
            return "cpu"

        if torch.cuda.is_available():
            return "cuda:0"

        logger.info("CUDA GPU unavailable; running YOLOv11 inference on CPU.")
        return "cpu"

    def _extract_class_names(self) -> dict[int, str]:
        """Retrieve actual trained class names directly from the loaded model."""
        raw_names = getattr(self.model, "names", None)
        if isinstance(raw_names, dict) and raw_names:
            return {int(k): str(v) for k, v in sorted(raw_names.items())}
        if isinstance(raw_names, (list, tuple)) and raw_names:
            return {idx: str(name) for idx, name in enumerate(raw_names)}
        raise SETUDetectionError(
            "Loaded YOLOv11 model does not expose valid class names (`model.names`)."
        )

    def _resolve_human_classes(
        self, configured: Iterable[str] | None
    ) -> set[str]:
        """Validate/resolve which actual model class names correspond to humans."""
        available_by_lower = {name.lower(): name for name in self.class_names.values()}

        if configured is not None:
            requested_list = [str(item).strip() for item in configured if str(item).strip()]
            if not requested_list:
                raise InvalidClassMappingError(
                    "human_classes was provided but is empty. Pass one or more "
                    f"valid model class names: {sorted(self.class_names.values())}"
                )
            missing = [name for name in requested_list if name.lower() not in available_by_lower]
            if missing:
                raise InvalidClassMappingError(
                    f"Configured human class(es) not found in model: {missing}. "
                    f"Actual trained classes in '{self.weights_path.name}': "
                    f"{self.class_names}"
                )
            return {available_by_lower[name.lower()] for name in requested_list}

        # Auto-match known human aliases against actual trained model names.
        matched = {
            name
            for name in self.class_names.values()
            if name.strip().lower() in DEFAULT_HUMAN_CLASS_ALIASES
        }
        return matched

    def _print_model_summary(self) -> None:
        """Print loaded model metadata and actual trained class names."""
        print(f"Loaded YOLOv11 weights : {self.weights_path}")
        print(f"Inference device       : {self.device}")
        print(f"Inference image size   : {self.imgsz}x{self.imgsz}")
        print(f"Actual trained classes : {self.class_names}")
        if self.human_class_names:
            print(f"Mapped human class(es) : {sorted(self.human_class_names)}")
        else:
            print(
                "Warning: No trained class matched default human aliases "
                f"{sorted(DEFAULT_HUMAN_CLASS_ALIASES)}. "
                "Provide `human_classes=[...]` explicitly after reviewing the "
                "trained class list above."
            )

    def get_class_names(self) -> dict[int, str]:
        """Return a copy of the model's actual class-ID-to-name mapping."""
        return dict(self.class_names)

    def set_human_classes(self, human_classes: Iterable[str]) -> set[str]:
        """Update and validate the human class mapping at runtime."""
        self.human_class_names = self._resolve_human_classes(human_classes)
        return set(self.human_class_names)

    @staticmethod
    def _load_image(image_path: str | Path) -> tuple[Path, np.ndarray]:
        """Validate path, extension, and readability before inference."""
        path = Path(image_path).expanduser().resolve()
        if not path.exists():
            raise InvalidImageError(f"Input image does not exist: {path}")
        if not path.is_file():
            raise InvalidImageError(f"Input path is not a file: {path}")
        if path.suffix.lower() not in SUPPORTED_IMAGE_EXTENSIONS:
            raise InvalidImageError(
                f"Unsupported image format '{path.suffix}' for '{path.name}'. "
                f"Supported formats: {sorted(SUPPORTED_IMAGE_EXTENSIONS)}"
            )

        # Use numpy.fromfile + cv2.imdecode to handle Unicode/Windows paths reliably.
        try:
            raw_bytes = np.fromfile(str(path), dtype=np.uint8)
            image = cv2.imdecode(raw_bytes, cv2.IMREAD_COLOR)
        except Exception as exc:
            raise InvalidImageError(
                f"Unable to read image '{path}': {exc}"
            ) from exc

        if image is None or image.size == 0:
            raise InvalidImageError(
                f"Image file appears corrupted or unreadable: {path}"
            )
        return path, image

    def _run_predict(self, image: np.ndarray) -> Any:
        """Execute YOLOv11 inference with clean GPU-to-CPU fallback."""
        try:
            results = self.model.predict(
                source=image,
                imgsz=self.imgsz,
                conf=self.confidence_threshold,
                iou=self.iou_threshold,
                device=self.device,
                verbose=False,
            )
        except RuntimeError as exc:
            if self.device != "cpu" and (
                "cuda" in str(exc).lower() or "out of memory" in str(exc).lower()
            ):
                logger.warning(
                    "GPU inference failed (%s). Falling back to CPU.", exc
                )
                self.device = "cpu"
                try:
                    results = self.model.predict(
                        source=image,
                        imgsz=self.imgsz,
                        conf=self.confidence_threshold,
                        iou=self.iou_threshold,
                        device="cpu",
                        verbose=False,
                    )
                except Exception as cpu_exc:
                    raise InferenceError(
                        f"YOLOv11 inference failed on both GPU and CPU: {cpu_exc}"
                    ) from cpu_exc
            else:
                raise InferenceError(f"YOLOv11 inference failed: {exc}") from exc
        except Exception as exc:
            raise InferenceError(f"YOLOv11 inference failed: {exc}") from exc

        if not results:
            raise InferenceError("YOLOv11 returned no result objects.")
        return results[0]

    @staticmethod
    def _clip_box(
        coords: Iterable[float], width: int, height: int
    ) -> dict[str, int]:
        x1, y1, x2, y2 = [float(v) for v in coords]
        return {
            "x1": max(0, min(width - 1, int(round(x1)))),
            "y1": max(0, min(height - 1, int(round(y1)))),
            "x2": max(0, min(width, int(round(x2)))),
            "y2": max(0, min(height, int(round(y2)))),
        }

    @staticmethod
    def _draw_box(
        canvas: np.ndarray,
        bbox: dict[str, int],
        label: str,
        color: tuple[int, int, int],
        thickness: int | None = None,
    ) -> None:
        h, w = canvas.shape[:2]
        scale_unit = max(h, w) / 1000.0
        box_thickness = thickness if thickness is not None else max(2, int(round(2.4 * scale_unit)))
        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = max(0.55, round(0.52 * scale_unit, 2))
        text_thickness = max(1, int(round(1.4 * scale_unit)))

        x1, y1, x2, y2 = bbox["x1"], bbox["y1"], bbox["x2"], bbox["y2"]
        cv2.rectangle(canvas, (x1, y1), (x2, y2), color, box_thickness)

        (tw, th), baseline = cv2.getTextSize(label, font, font_scale, text_thickness)
        pad_x = max(6, int(round(5 * scale_unit)))
        pad_y = max(4, int(round(4 * scale_unit)))
        top_y = max(y1 - th - baseline - pad_y * 2, 0)
        cv2.rectangle(
            canvas,
            (x1, top_y),
            (min(w, x1 + tw + pad_x * 2), top_y + th + baseline + pad_y * 2),
            color,
            -1,
        )
        cv2.putText(
            canvas,
            label,
            (x1 + pad_x, top_y + th + pad_y),
            font,
            font_scale,
            (255, 255, 255),
            text_thickness,
            cv2.LINE_AA,
        )

    def _save_annotated(
        self,
        source_path: Path,
        canvas: np.ndarray,
        output_path: str | Path | None = None,
    ) -> Path:
        destination = (
            Path(output_path).expanduser().resolve()
            if output_path is not None
            else self.annotated_output_dir / f"{source_path.stem}_annotated{source_path.suffix}"
        )
        destination.parent.mkdir(parents=True, exist_ok=True)
        ext = destination.suffix or ".jpg"
        ok, encoded = cv2.imencode(ext, canvas)
        if not ok:
            raise SETUDetectionError(
                f"Failed to encode annotated image for '{destination}'."
            )
        encoded.tofile(str(destination))
        return destination

    def detect(
        self,
        image_path: str | Path,
        save_annotated: bool = True,
        annotated_output_path: str | Path | None = None,
        draw_all_classes: bool = False,
    ) -> dict[str, Any]:
        """Run YOLOv11 detection on a single photograph and return structured output.

        Always detects every trained class in the model, separates human
        detections via `self.human_class_names`, draws bounding boxes around
        detected humans, and saves the annotated image to
        `outputs/annotated_images/` when `save_annotated=True`.
        """
        source_path, image = self._load_image(image_path)
        height, width = image.shape[:2]

        result = self._run_predict(image)
        boxes = getattr(result, "boxes", None)

        all_detections: list[dict[str, Any]] = []
        people: list[dict[str, Any]] = []
        annotated_canvas = image.copy()

        if boxes is not None and len(boxes) > 0:
            xyxy_list = boxes.xyxy.detach().cpu().numpy()
            conf_list = boxes.conf.detach().cpu().numpy()
            cls_list = boxes.cls.detach().cpu().numpy().astype(int)

            for idx, (coords, conf, cls_id) in enumerate(
                zip(xyxy_list, conf_list, cls_list), start=1
            ):
                class_name = self.class_names.get(int(cls_id), f"class_{cls_id}")
                confidence = round(float(conf), 4)
                bbox = self._clip_box(coords, width, height)
                det_id = f"DET_{idx:03d}"

                detection_entry = {
                    "detection_id": det_id,
                    "class": class_name,
                    "class_id": int(cls_id),
                    "confidence": confidence,
                    "bounding_box": bbox,
                }
                all_detections.append(detection_entry)

                if class_name in self.human_class_names:
                    person_id = f"PERSON_{len(people) + 1:03d}"
                    people.append(
                        {
                            "person_id": person_id,
                            "class": class_name,
                            "confidence": confidence,
                            "bounding_box": bbox,
                        }
                    )
                    self._draw_box(
                        annotated_canvas,
                        bbox,
                        f"{person_id} ({class_name} {confidence:.2f})",
                        color=(20, 124, 242),  # High-contrast saffron-orange (BGR)
                    )
                elif draw_all_classes:
                    self._draw_box(
                        annotated_canvas,
                        bbox,
                        f"{class_name} {confidence:.2f}",
                        color=(107, 45, 11),  # Deep navy (BGR)
                        thickness=2,
                    )

        annotated_path_str: str | None = None
        if save_annotated:
            saved_path = self._save_annotated(
                source_path, annotated_canvas, annotated_output_path
            )
            annotated_path_str = str(saved_path)

        return {
            "source_image": source_path.name,
            "image_width": int(width),
            "image_height": int(height),
            "total_people_detected": len(people),
            "people": people,
            "total_detections": len(all_detections),
            "all_detections": all_detections,
            "human_classes_used": sorted(self.human_class_names),
            "model_classes": {str(k): v for k, v in self.class_names.items()},
            "annotated_image": annotated_path_str,
            "device": self.device,
            "imgsz": self.imgsz,
        }
