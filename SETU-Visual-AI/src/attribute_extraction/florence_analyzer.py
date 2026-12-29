"""Stage 3.1 multi-task Florence-2 analyzer for SETU Visual AI.

Executes targeted Florence-2 tasks on the ORIGINAL selected-person crop:
1. `<MORE_DETAILED_CAPTION>` — general description (stored separately)
2. `<CAPTION>` — concise caption cross-check
3. `<DENSE_REGION_CAPTION>` — small-detail region captions
4. `<OD>` — object detection inside crop
5. `<OPEN_VOCABULARY_DETECTION>` — targeted accessory grounding
   (`backpack . bag . glasses . watch . hat . shoes . jewelry`)

Never blindly upscales the crop, caches Florence-2 once per session, fits
cleanly on the RTX 2050 (FP16) with CPU fallback, tracks peak GPU VRAM,
preserves raw outputs from every task, and never overwrites existing reports.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any

import torch
from PIL import Image

from .attribute_processor import process_florence_output

logger = logging.getLogger(__name__)

DEFAULT_CHECKPOINT = "microsoft/Florence-2-base-ft"
DEFAULT_CACHE_DIR = Path(__file__).resolve().parents[2] / "models" / "florence_2_cache"
DEFAULT_RAW_DIR = Path(__file__).resolve().parents[2] / "outputs" / "florence_raw_outputs"
DEFAULT_REPORT_DIR = Path(__file__).resolve().parents[2] / "outputs" / "attribute_reports"

DETAILED_CAPTION_TASK = "<MORE_DETAILED_CAPTION>"
SHORT_CAPTION_TASK = "<CAPTION>"
DENSE_REGION_TASK = "<DENSE_REGION_CAPTION>"
OBJECT_DETECTION_TASK = "<OD>"
OCR_TASK = "<OCR>"
OPEN_VOCAB_TASK = "<OPEN_VOCABULARY_DETECTION>"
INDIVIDUAL_ACCESSORY_QUERIES: tuple[str, ...] = (
    "backpack",
    "glasses",
    "watch",
    "hat",
    "shoes",
)


class FlorenceAnalysisError(RuntimeError):
    """Raised when Florence-2 loading or inference fails."""


def _unique_path(directory: Path, stem: str, suffix: str) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    candidate = directory / f"{stem}{suffix}"
    if not candidate.exists():
        return candidate
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    candidate = directory / f"{stem}_{stamp}{suffix}"
    counter = 1
    while candidate.exists():
        candidate = directory / f"{stem}_{stamp}_{counter}{suffix}"
        counter += 1
    return candidate


class FlorenceAttributeAnalyzer:
    """Reusable multi-task Florence-2 analyzer for cropped person images."""

    def __init__(
        self,
        checkpoint: str = DEFAULT_CHECKPOINT,
        cache_dir: str | Path | None = None,
        device: str | None = None,
        raw_output_dir: str | Path | None = None,
        report_output_dir: str | Path | None = None,
        run_targeted_tasks: bool = True,
        run_open_vocab_probes: bool = False,
    ) -> None:
        self.checkpoint = str(checkpoint)
        self.cache_dir = Path(cache_dir).expanduser().resolve() if cache_dir else DEFAULT_CACHE_DIR
        self.raw_output_dir = Path(raw_output_dir).expanduser().resolve() if raw_output_dir else DEFAULT_RAW_DIR
        self.report_output_dir = Path(report_output_dir).expanduser().resolve() if report_output_dir else DEFAULT_REPORT_DIR
        self.run_targeted_tasks = bool(run_targeted_tasks)
        # Florence-2 OVD has no "absent" output class and tends to force-box missing
        # items on upper-body crops. Disabled by default so unobservable accessories
        # are never fabricated; raw OVD probing remains opt-in for debugging.
        self.run_open_vocab_probes = bool(run_open_vocab_probes)

        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.device, self.torch_dtype = self._resolve_device(device)
        self.model: Any = None
        self.processor: Any = None
        self._load_model()

    @staticmethod
    def _resolve_device(requested: str | None) -> tuple[str, torch.dtype]:
        if requested is not None:
            req = requested.strip().lower()
            if req == "cpu":
                return "cpu", torch.float32
            if torch.cuda.is_available():
                return requested, torch.float16
            logger.warning("CUDA unavailable; falling back to CPU for Florence-2.")
            return "cpu", torch.float32
        if torch.cuda.is_available():
            return "cuda:0", torch.float16
        return "cpu", torch.float32

    def _load_model(self) -> None:
        try:
            from transformers import AutoModelForCausalLM, AutoProcessor
        except ImportError as exc:
            raise FlorenceAnalysisError(
                "Hugging Face `transformers` is not installed. Run: "
                "`pip install transformers==4.49.0 accelerate timm einops`"
            ) from exc

        try:
            self.processor = AutoProcessor.from_pretrained(
                self.checkpoint,
                trust_remote_code=True,
                cache_dir=str(self.cache_dir),
            )
            self.model = AutoModelForCausalLM.from_pretrained(
                self.checkpoint,
                torch_dtype=self.torch_dtype,
                trust_remote_code=True,
                cache_dir=str(self.cache_dir),
                attn_implementation="eager",
            ).to(self.device)
            self.model.eval()
        except RuntimeError as exc:
            if self.device != "cpu" and ("cuda" in str(exc).lower() or "out of memory" in str(exc).lower()):
                logger.warning("GPU load failed (%s). Falling back to CPU.", exc)
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
                self.device = "cpu"
                self.torch_dtype = torch.float32
                self.model = AutoModelForCausalLM.from_pretrained(
                    self.checkpoint,
                    torch_dtype=torch.float32,
                    trust_remote_code=True,
                    cache_dir=str(self.cache_dir),
                    attn_implementation="eager",
                ).to("cpu")
                self.model.eval()
            else:
                raise FlorenceAnalysisError(f"Florence-2 load failed: {exc}") from exc
        except Exception as exc:
            raise FlorenceAnalysisError(f"Florence-2 load failed: {exc}") from exc

    def _run_task(
        self,
        image: Image.Image,
        task_prompt: str,
        text_input: str | None = None,
        max_new_tokens: int = 512,
    ) -> tuple[str, Any]:
        """Run one Florence-2 task on the original PIL crop."""
        full_prompt = task_prompt if text_input is None else f"{task_prompt}{text_input}"
        inputs = self.processor(text=full_prompt, images=image, return_tensors="pt")
        moved: dict[str, Any] = {}
        for k, v in inputs.items():
            if hasattr(v, "to"):
                if k == "pixel_values":
                    moved[k] = v.to(device=self.device, dtype=self.torch_dtype)
                else:
                    moved[k] = v.to(device=self.device)
            else:
                moved[k] = v

        with torch.inference_mode():
            generated_ids = self.model.generate(
                input_ids=moved["input_ids"],
                pixel_values=moved["pixel_values"],
                max_new_tokens=max_new_tokens,
                do_sample=False,
                num_beams=3,
            )

        raw_text = self.processor.batch_decode(generated_ids, skip_special_tokens=False)[0]
        parsed = self.processor.post_process_generation(
            raw_text,
            task=task_prompt,
            image_size=(image.width, image.height),
        )
        return raw_text, parsed

    def _execute_all_tasks(self, image: Image.Image) -> tuple[dict[str, Any], dict[str, Any]]:
        """Run detailed caption plus targeted region/object/accessory tasks."""
        tasks_raw: dict[str, Any] = {}
        extracted: dict[str, Any] = {
            "detailed_caption": "",
            "short_caption": "",
            "dense_region_labels": [],
            "od_labels": [],
            "ovd_labels": [],
        }

        # 1. General detailed caption
        raw_det, parsed_det = self._run_task(image, DETAILED_CAPTION_TASK, max_new_tokens=512)
        tasks_raw[DETAILED_CAPTION_TASK] = {"raw_generated_text": raw_det, "parsed_output": parsed_det}
        extracted["detailed_caption"] = str(parsed_det.get(DETAILED_CAPTION_TASK, "")).strip()

        if self.run_targeted_tasks:
            # 2. Concise caption for cross-task consistency
            raw_short, parsed_short = self._run_task(image, SHORT_CAPTION_TASK, max_new_tokens=128)
            tasks_raw[SHORT_CAPTION_TASK] = {"raw_generated_text": raw_short, "parsed_output": parsed_short}
            extracted["short_caption"] = str(parsed_short.get(SHORT_CAPTION_TASK, "")).strip()

            # 3. Dense region captioning for fine clothing/collar/strap details
            raw_dense, parsed_dense = self._run_task(image, DENSE_REGION_TASK, max_new_tokens=384)
            tasks_raw[DENSE_REGION_TASK] = {"raw_generated_text": raw_dense, "parsed_output": parsed_dense}
            dense_body = parsed_dense.get(DENSE_REGION_TASK, {}) if isinstance(parsed_dense, dict) else {}
            if isinstance(dense_body, dict) and isinstance(dense_body.get("labels"), list):
                extracted["dense_region_labels"] = [str(x) for x in dense_body["labels"]]

            # 4. General object detection inside crop
            raw_od, parsed_od = self._run_task(image, OBJECT_DETECTION_TASK, max_new_tokens=256)
            tasks_raw[OBJECT_DETECTION_TASK] = {"raw_generated_text": raw_od, "parsed_output": parsed_od}
            od_body = parsed_od.get(OBJECT_DETECTION_TASK, {}) if isinstance(parsed_od, dict) else {}
            if isinstance(od_body, dict) and isinstance(od_body.get("labels"), list):
                extracted["od_labels"] = [str(x) for x in od_body["labels"]]

            # 4b. OCR for readable text on uniforms, badges, caps, or ID cards
            raw_ocr, parsed_ocr = self._run_task(image, OCR_TASK, max_new_tokens=192)
            tasks_raw[OCR_TASK] = {"raw_generated_text": raw_ocr, "parsed_output": parsed_ocr}
            extracted["ocr_text"] = str(parsed_ocr.get(OCR_TASK, "")).strip() if isinstance(parsed_ocr, dict) else ""

            # 5. Optional opt-in open-vocabulary probes (NOT fed into attributes by default
            # because Florence-2 OVD force-boxes absent queries).
            if self.run_open_vocab_probes:
                ovd_results: dict[str, Any] = {}
                for query in INDIVIDUAL_ACCESSORY_QUERIES:
                    raw_q, parsed_q = self._run_task(
                        image,
                        OPEN_VOCAB_TASK,
                        text_input=query,
                        max_new_tokens=128,
                    )
                    ovd_results[query] = {
                        "raw_generated_text": raw_q,
                        "parsed_output": parsed_q,
                    }
                tasks_raw[OPEN_VOCAB_TASK] = ovd_results

        return tasks_raw, extracted

    def _save_raw_output(self, image_id: str, person_id: str, payload: dict[str, Any]) -> Path:
        stem = f"{Path(image_id).stem}_{person_id}_florence_v31_raw"
        out_path = _unique_path(self.raw_output_dir, stem, ".json")
        out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        return out_path

    def save_attribute_report(
        self,
        report: dict[str, Any],
        output_path: str | Path | None = None,
    ) -> Path:
        """Persist validated Stage 3.1 report without overwriting existing files."""
        if output_path is not None:
            dest = Path(output_path).expanduser().resolve()
            dest.parent.mkdir(parents=True, exist_ok=True)
            if dest.exists():
                dest = _unique_path(dest.parent, dest.stem, dest.suffix or ".json")
        else:
            stem = f"{Path(report['image_id']).stem}_{report['person_id']}_attributes_v31"
            dest = _unique_path(self.report_output_dir, stem, ".json")
        dest.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        return dest

    def analyze_crop(
        self,
        crop_path: str | Path,
        image_id: str | None = None,
        person_id: str = "PERSON_001",
        save_raw: bool = True,
        save_report: bool = False,
    ) -> dict[str, Any]:
        """Run multi-task Florence-2 inference on the untouched selected crop."""
        path = Path(crop_path).expanduser().resolve()
        if not path.is_file():
            raise FlorenceAnalysisError(f"Selected person crop not found: {path}")

        try:
            image = Image.open(path).convert("RGB")
        except Exception as exc:
            raise FlorenceAnalysisError(f"Could not open crop image '{path}': {exc}") from exc

        resolved_image_id = image_id or path.stem
        peak_vram_mb: float | None = None

        if self.device != "cpu" and torch.cuda.is_available():
            torch.cuda.reset_peak_memory_stats()

        try:
            tasks_raw, extracted = self._execute_all_tasks(image)
        except RuntimeError as exc:
            if self.device != "cpu" and ("cuda" in str(exc).lower() or "out of memory" in str(exc).lower()):
                logger.warning("GPU OOM/error (%s). Retrying on CPU.", exc)
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
                self.device = "cpu"
                self.torch_dtype = torch.float32
                self.model = self.model.to(device="cpu", dtype=torch.float32)
                tasks_raw, extracted = self._execute_all_tasks(image)
            else:
                raise FlorenceAnalysisError(f"Florence-2 inference failed: {exc}") from exc

        if self.device != "cpu" and torch.cuda.is_available():
            peak_vram_mb = torch.cuda.max_memory_allocated() / (1024.0 * 1024.0)

        raw_payload = {
            "image_id": resolved_image_id,
            "person_id": person_id,
            "source_crop": str(path),
            "crop_dimensions": {"width": image.width, "height": image.height},
            "checkpoint": self.checkpoint,
            "device": self.device,
            "peak_vram_mb": round(peak_vram_mb, 1) if peak_vram_mb is not None else None,
            "timestamp": datetime.now().astimezone().isoformat(timespec="seconds"),
            "tasks": tasks_raw,
        }

        raw_path: Path | None = None
        if save_raw:
            raw_path = self._save_raw_output(resolved_image_id, person_id, raw_payload)

        report = process_florence_output(
            image_id=resolved_image_id,
            person_id=person_id,
            source_crop_path=path,
            checkpoint=self.checkpoint,
            detailed_caption=extracted["detailed_caption"],
            short_caption=extracted["short_caption"],
            dense_region_labels=extracted["dense_region_labels"],
            od_labels=extracted["od_labels"],
            ovd_labels=extracted["ovd_labels"],
            ocr_text=extracted.get("ocr_text", ""),
            device=self.device,
            peak_vram_mb=peak_vram_mb,
            tasks_executed=list(tasks_raw.keys()),
            raw_output_path=raw_path,
        )

        if save_report:
            report_path = self.save_attribute_report(report)
            report["report_path"] = str(report_path)

        return report

    def analyze_from_selection_report(
        self,
        selection_report_path: str | Path,
        save_raw: bool = True,
        save_report: bool = True,
    ) -> dict[str, Any]:
        """Read a Stage 2 selection JSON report and analyze its selected crop."""
        sel_path = Path(selection_report_path).expanduser().resolve()
        if not sel_path.is_file():
            raise FlorenceAnalysisError(f"Stage 2 selection report not found: {sel_path}")
        try:
            selection = json.loads(sel_path.read_text(encoding="utf-8"))
        except Exception as exc:
            raise FlorenceAnalysisError(f"Invalid selection JSON '{sel_path}': {exc}") from exc

        crop_path = selection.get("selected_crop_path")
        person_id = selection.get("selected_person_id", "PERSON_001")
        orig_path = selection.get("original_image_path", "")
        image_id = Path(orig_path).name if orig_path else Path(str(crop_path)).stem

        if not crop_path:
            raise FlorenceAnalysisError(
                f"Selection report '{sel_path}' is missing 'selected_crop_path'."
            )
        return self.analyze_crop(
            crop_path=crop_path,
            image_id=image_id,
            person_id=str(person_id),
            save_raw=save_raw,
            save_report=save_report,
        )
