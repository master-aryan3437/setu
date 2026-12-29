"""SETU Visual AI — Stage 2: Interactive Person Selection (Streamlit UI).

Launch from inside `SETU-Visual-AI/`:
    streamlit run src/app_stage2.py
"""

from __future__ import annotations

import json
import sys
import tempfile
import time
from pathlib import Path

import cv2
import numpy as np
import streamlit as st

SRC_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SRC_DIR.parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from annotation import (  # noqa: E402
    BoundingBoxSelector,
    CropError,
    SelectionError,
    crop_person,
)
from attribute_extraction import (  # noqa: E402
    DEFAULT_CHECKPOINT as FLORENCE_CHECKPOINT,
    FlorenceAnalysisError,
    FlorenceAttributeAnalyzer,
)
from detection import (  # noqa: E402
    SETUDetectionError,
    SETUYoloDetector,
    SUPPORTED_IMAGE_EXTENSIONS,
)
from image_intelligence import (  # noqa: E402
    EnhancementManager,
    ImageQualityAnalyzer,
    build_and_save_comparison,
    load_image_bgr,
)
from image_intelligence.model_comparison import ModelComparisonManager  # noqa: E402
from json_generation import VisualReportGenerator  # noqa: E402
from qwen_image_intelligence import (  # noqa: E402
    HUMAN_VERIFICATION_WARNING,
    QwenImageAnalyzer,
    QwenImageError,
)

WEIGHTS_PATH = PROJECT_ROOT / "models" / "person_detection" / "best.pt"
INPUT_DIR = PROJECT_ROOT / "inputs" / "images"
ANNOTATED_DIR = PROJECT_ROOT / "outputs" / "annotated_images"
CROPS_DIR = PROJECT_ROOT / "outputs" / "person_crops"
SELECTION_REPORTS_DIR = PROJECT_ROOT / "outputs" / "selection_reports"
PREFERRED_DEFAULT_IMAGE = INPUT_DIR / "stage2_test.jpg"

st.set_page_config(
    page_title="SETU Visual AI · Stage 2 Person Selection",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Subtle civic navy & saffron accents matching SETU branding
st.markdown(
    """
    <style>
      .setu-banner {
        background: linear-gradient(90deg, #08234c 0%, #0f3a80 100%);
        border-bottom: 4px solid #f27c14;
        border-radius: 10px;
        padding: 16px 22px;
        color: #ffffff;
        margin-bottom: 18px;
      }
      .setu-banner h1 {
        margin: 0;
        font-size: 1.55rem;
        font-weight: 800;
        letter-spacing: 0.3px;
      }
      .setu-banner p {
        margin: 4px 0 0;
        font-size: 0.9rem;
        color: #d6e4f7;
      }
      .setu-meta-card {
        background: #f4f7fc;
        border: 1px solid #cddae9;
        border-left: 4px solid #f27c14;
        border-radius: 8px;
        padding: 12px 14px;
        margin-bottom: 12px;
        font-size: 0.9rem;
      }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource(show_spinner="Loading existing YOLOv11 model (best.pt)...")
def load_detector(weights_path_str: str) -> SETUYoloDetector:
    """Load the verified YOLOv11 checkpoint once per Streamlit session."""
    return SETUYoloDetector(
        weights_path=weights_path_str,
        imgsz=640,
        confidence_threshold=0.25,
        annotated_output_dir=ANNOTATED_DIR,
    )


@st.cache_resource(show_spinner="Loading Florence-2 (microsoft/Florence-2-base-ft)...")
def load_florence_analyzer(checkpoint: str = FLORENCE_CHECKPOINT) -> FlorenceAttributeAnalyzer:
    """Load Florence-2 once per Streamlit session (GPU FP16 with CPU fallback)."""
    return FlorenceAttributeAnalyzer(checkpoint=checkpoint)


@st.cache_resource(show_spinner=False)
def load_quality_analyzer(use_pyiqa: bool = True) -> ImageQualityAnalyzer:
    """Cache quality analyzer (lazy-loads pyiqa metrics only when invoked)."""
    return ImageQualityAnalyzer(use_pyiqa=use_pyiqa)


def list_input_images() -> list[Path]:
    if not INPUT_DIR.is_dir():
        return []
    images = [
        p
        for p in sorted(INPUT_DIR.iterdir())
        if p.is_file() and p.suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS
    ]
    if PREFERRED_DEFAULT_IMAGE in images:
        images.remove(PREFERRED_DEFAULT_IMAGE)
        images.insert(0, PREFERRED_DEFAULT_IMAGE)
    return images


def load_crop_rgb(crop_path: str) -> np.ndarray:
    raw = np.fromfile(crop_path, dtype=np.uint8)
    bgr = cv2.imdecode(raw, cv2.IMREAD_COLOR)
    if bgr is None:
        raise CropError(f"Could not decode saved crop: {crop_path}")
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)


def run_detection_cached(
    detector: SETUYoloDetector,
    image_path: Path,
    conf_threshold: float,
) -> dict:
    """Run detection once per (image, conf) pair so switching selection is instant."""
    cache_key = f"{image_path.resolve()}::{conf_threshold:.2f}"
    store = st.session_state.setdefault("detection_cache", {})
    if cache_key not in store:
        detector.confidence_threshold = conf_threshold
        store[cache_key] = detector.detect(
            image_path=image_path,
            save_annotated=True,
        )
    return store[cache_key]


def main() -> None:
    st.markdown(
        """
        <div class="setu-banner">
          <h1>SETU Visual AI · Stage 2 Interactive Person Selection</h1>
          <p>Select a detected person ID to highlight their bounding box, generate a crop from original coordinates, and save a JSON selection report.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    try:
        detector = load_detector(str(WEIGHTS_PATH))
    except SETUDetectionError as exc:
        st.error(f"Model loading failed: {exc}")
        st.stop()

    with st.sidebar:
        st.subheader("Image & Detection Controls")
        conf = st.slider(
            "Confidence threshold",
            min_value=0.10,
            max_value=0.95,
            value=0.25,
            step=0.05,
        )

        available_images = list_input_images()
        source_mode = st.radio(
            "Image source",
            options=["From inputs/images/", "Upload photograph"],
            index=0,
        )

        selected_image_path: Path | None = None
        if source_mode == "From inputs/images/":
            if not available_images:
                st.warning(
                    "No images found in `inputs/images/`. Place `stage2_test.jpg` "
                    "(or another photo) there, or choose **Upload photograph**."
                )
            else:
                names = [p.name for p in available_images]
                picked = st.selectbox("Select photograph", options=names, index=0)
                selected_image_path = INPUT_DIR / picked
                if not PREFERRED_DEFAULT_IMAGE.is_file():
                    st.caption(
                        "Note: `inputs/images/stage2_test.jpg` was not found; "
                        f"showing `{picked}` instead."
                    )
        else:
            uploaded = st.file_uploader(
                "Upload a photo",
                type=["jpg", "jpeg", "png", "bmp", "webp"],
            )
            if uploaded is not None:
                tmp_dir = Path(st.session_state.setdefault("upload_tmp_dir", tempfile.mkdtemp(prefix="setu_stage2_")))
                tmp_path = tmp_dir / uploaded.name
                tmp_path.write_bytes(uploaded.getvalue())
                selected_image_path = tmp_path

        st.divider()
        st.caption(f"**Device:** `{detector.device}`")
        st.caption(f"**Image size:** `{detector.imgsz}×{detector.imgsz}`")
        st.caption(f"**Human class:** `{', '.join(sorted(detector.human_class_names))}`")
        st.caption(f"**All trained classes:** `{len(detector.class_names)}`")

    if selected_image_path is None:
        st.info("Select or upload a photograph from the left panel to begin Stage 2 detection.")
        st.stop()

    try:
        report = run_detection_cached(detector, selected_image_path, conf)
    except SETUDetectionError as exc:
        st.error(f"Detection failed: {exc}")
        st.stop()

    people = report.get("people", [])
    total_people = len(people)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Image", report["source_image"])
    m2.metric("Dimensions", f"{report['image_width']} × {report['image_height']}")
    m3.metric("People Detected", total_people)
    m4.metric("Total Detections (All)", report["total_detections"])

    if total_people == 0:
        st.warning(
            "No human detections were found at the current confidence threshold. "
            "Try lowering the confidence slider or choosing another photograph."
        )
        raw_overlay = cv2.cvtColor(
            cv2.imdecode(np.fromfile(str(selected_image_path), dtype=np.uint8), cv2.IMREAD_COLOR),
            cv2.COLOR_BGR2RGB,
        )
        st.image(raw_overlay, caption="Original photograph (no human detections)", use_container_width=True)
        st.stop()

    try:
        selector = BoundingBoxSelector(people)
    except SelectionError as exc:
        st.error(f"Selection initialization failed: {exc}")
        st.stop()

    person_ids = selector.available_ids()
    label_map = {pid: f"{selector.get_label(pid)} ({pid} · conf {selector.get_person(pid)['confidence']:.2f})" for pid in person_ids}

    st.subheader("1. Choose a Detected Person")
    active_key = f"selected_pid::{selected_image_path.resolve()}::{conf:.2f}"
    if st.session_state.get(active_key) not in person_ids:
        st.session_state[active_key] = person_ids[0]

    selected_pid = st.radio(
        "Select person by ID (switch anytime to highlight and inspect another person):",
        options=person_ids,
        format_func=lambda pid: label_map[pid],
        horizontal=True,
        key=active_key,
    )

    prev_saved_pid = st.session_state.get("last_saved_pid")
    selection_status = (
        "updated"
        if prev_saved_pid is not None and prev_saved_pid != selected_pid
        else "selected"
    )
    selected_person = selector.get_person(selected_pid)
    selected_label = selector.get_label(selected_pid)

    left_col, right_col = st.columns([1.45, 1.0], gap="large")

    with left_col:
        st.subheader("2. Photograph with Highlighted Selection")
        try:
            overlay_rgb = selector.render_overlay(selected_image_path, selected_person_id=selected_pid)
        except SelectionError as exc:
            st.error(f"Failed to draw selection overlay: {exc}")
            st.stop()
        st.image(
            overlay_rgb,
            caption=f"{selected_label} highlighted in orange · Original photo preserved untouched",
            use_container_width=True,
        )

    with right_col:
        st.subheader(f"3. {selected_label} Crop & Metadata")
        bbox = selected_person["bounding_box"]
        st.markdown(
            f"""
            <div class="setu-meta-card">
              <strong>Selected ID:</strong> {selected_label} (<code>{selected_pid}</code>)<br/>
              <strong>YOLO Class:</strong> <code>{selected_person['class']}</code><br/>
              <strong>Confidence:</strong> <code>{selected_person['confidence']:.4f}</code><br/>
              <strong>Bounding Box:</strong> <code>({bbox['x1']}, {bbox['y1']}) → ({bbox['x2']}, {bbox['y2']})</code><br/>
              <strong>Status:</strong> <code>{selection_status}</code>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Generate crop immediately using untouched original coordinates
        try:
            crop_info = crop_person(
                image_path=selected_image_path,
                person=selected_person,
                output_dir=CROPS_DIR,
            )
            crop_rgb = load_crop_rgb(crop_info["crop_path"])
        except CropError as exc:
            st.error(f"Cropping failed: {exc}")
            st.stop()

        st.image(
            crop_rgb,
            caption=f"{selected_label} crop ({crop_info['crop_width']} × {crop_info['crop_height']} px)",
            use_container_width=True,
        )

        if st.button("Save Selection & Generate JSON Report", type="primary", use_container_width=True):
            selection_report = VisualReportGenerator.build_selection_report(
                original_image_path=selected_image_path,
                image_width=report["image_width"],
                image_height=report["image_height"],
                selected_person=selected_person,
                selected_person_label=selected_label,
                crop_path=crop_info["crop_path"],
                selection_status=selection_status,
                total_people_detected=total_people,
                device=report["device"],
                imgsz=report["imgsz"],
            )
            report_file = (
                SELECTION_REPORTS_DIR
                / f"{selected_image_path.stem}_{selected_pid}_selection.json"
            )
            saved_json = VisualReportGenerator.save_selection_report(
                selection_report, report_file
            )
            st.session_state["last_saved_pid"] = selected_pid
            st.session_state["last_saved_report"] = selection_report
            st.session_state["last_saved_json_path"] = str(saved_json)
            st.success(f"Saved crop & selection report for **{selected_label}**!")

        if st.session_state.get("last_saved_json_path"):
            st.caption(f"**Saved crop:** `{crop_info['crop_path']}`")
            st.caption(f"**Saved JSON:** `{st.session_state['last_saved_json_path']}`")
            with st.expander("View saved JSON selection report", expanded=False):
                st.json(st.session_state["last_saved_report"])

    # ==================== STAGE 3: VISUAL ATTRIBUTE EXTRACTION ====================
    st.divider()
    st.subheader("4. Visual Attribute Extraction")
    st.caption(
        f"Analyzes **only** the selected person's crop (`{selected_label}`) using "
        f"`{FLORENCE_CHECKPOINT}`. Inference runs only when you click the button "
        "below — never on normal UI reruns. No identity, age, or biometric matching."
    )

    s3_col_img, s3_col_ctrl = st.columns([0.85, 1.65], gap="large")
    with s3_col_img:
        st.image(
            crop_rgb,
            caption=f"Input crop: {selected_label} ({Path(crop_info['crop_path']).name})",
            use_container_width=True,
        )

    attr_cache = st.session_state.setdefault("attribute_cache", {})
    attr_key = f"{selected_image_path.stem}::{selected_pid}::{crop_info['crop_path']}"

    with s3_col_ctrl:
        btn_analyze = st.button(
            f"Analyze Selected Person ({selected_label})",
            type="primary",
            key=f"analyze_btn_{selected_pid}",
        )
        if btn_analyze:
            try:
                analyzer = load_florence_analyzer(FLORENCE_CHECKPOINT)
                with st.spinner(f"Running Florence-2 on {selected_label} crop..."):
                    attr_report = analyzer.analyze_crop(
                        crop_path=crop_info["crop_path"],
                        image_id=selected_image_path.name,
                        person_id=selected_pid,
                        save_raw=True,
                        save_report=False,
                    )
                attr_cache[attr_key] = attr_report
                st.session_state.pop(f"saved_attr_path::{attr_key}", None)
                st.success(f"Analysis complete for **{selected_label}** on `{attr_report.get('device', 'unknown')}`.")
            except FlorenceAnalysisError as exc:
                st.error(f"Florence-2 analysis failed: {exc}")

        active_attr = attr_cache.get(attr_key)
        if active_attr is not None and "clothing" not in active_attr:
            # Drop stale pre-v3.1 cached result from an earlier hot-reload cleanly.
            attr_cache.pop(attr_key, None)
            active_attr = None
        if active_attr is not None:
            def _fmt(entry: dict) -> str:
                val = entry.get("value")
                vis = entry.get("visibility", "not_visible").replace("_", " ")
                return f"**{val}** *({vis})*" if val else f"Not observed *({vis})*"

            cl = active_attr["clothing"]
            hr = active_attr["hair"]
            acc = active_attr["accessories"]
            pos = active_attr["posture"]
            oth = active_attr["other_observable_features"]
            iq = active_attr["image_quality"]

            st.markdown("##### 1. General Description")
            st.info(active_attr["general_description"] or "No description returned.")

            g1, g2 = st.columns(2)
            with g1:
                st.markdown("##### 2. Upper-body Clothing")
                st.write(f"- **Type:** {_fmt(cl['upper_body_type'])}")
                st.write(f"- **Style:** {_fmt(cl['style'])}")
                st.write(f"- **Primary colour:** {_fmt(cl['primary_colour'])}")
                st.write(f"- **Secondary colour:** {_fmt(cl['secondary_colour'])}")
                st.write(f"- **Patterns / designs:** {_fmt(cl['patterns_and_designs'])}")
                st.write(f"- **Sleeves:** {_fmt(cl['sleeve_characteristics'])}")
                st.write(f"- **Distinctive details:** {_fmt(cl['distinctive_details'])}")

                st.markdown("##### 4. Hair Description")
                st.write(f"- **Colour:** {_fmt(hr['colour'])}")
                st.write(f"- **Hairstyle:** {_fmt(hr['hairstyle'])}")
                st.write(f"- **Approximate length:** {_fmt(hr['approximate_length'])}")

                st.markdown("##### 6. Posture")
                st.write(f"- **Pose:** {_fmt(pos['pose'])}")
                st.write(f"- **Body orientation:** {_fmt(pos['body_orientation'])}")
                st.write(f"- **Objects carried:** {_fmt(pos['objects_being_carried'])}")

            with g2:
                st.markdown("##### 3. Lower-body Clothing")
                st.write(f"- **Type:** {_fmt(cl['lower_body_type'])}")
                st.write(f"- **Footwear:** {_fmt(cl['footwear'])}")

                st.markdown("##### 5. Accessories")
                for ak in ("glasses", "watch", "backpack", "bag", "hat", "jewellery", "other"):
                    st.write(f"- **{ak.capitalize()}:** {_fmt(acc[ak])}")

                st.markdown("##### 7. Other Observable Features")
                st.write(f"- **Facial hair:** {_fmt(oth['facial_hair'])}")
                st.write(f"- **Distinguishing details:** {_fmt(oth['distinguishing_details'])}")
                st.write(f"- **Other appearance:** {_fmt(oth['other_appearance_details'])}")

            st.markdown("##### 8. Image Quality and Uncertainty")
            q1, q2, q3 = st.columns(3)
            q1.caption(f"**Visibility:** {iq['visibility']}")
            q2.caption(f"**Blur:** {iq['blur']}")
            q3.caption(f"**Lighting:** {iq['lighting']}")
            if iq.get("limitations"):
                st.caption("**Limitations:** " + " | ".join(iq["limitations"]))
            if active_attr["uncertain_or_unobservable_attributes"]:
                st.caption(
                    "**Unobservable / uncertain fields:** "
                    + ", ".join(active_attr["uncertain_or_unobservable_attributes"])
                )
            vram_txt = f" · Peak VRAM: `{active_attr['peak_vram_mb']} MB`" if active_attr.get("peak_vram_mb") is not None else ""
            tasks_txt = ", ".join(active_attr.get("tasks_executed", []))
            st.caption(f"**Tasks executed:** `{tasks_txt}`{vram_txt}")
            if active_attr.get("raw_output_path"):
                st.caption(f"**Raw outputs preserved at:** `{active_attr['raw_output_path']}`")

            if st.button("Save Attribute JSON Report", key=f"save_attr_btn_{selected_pid}"):
                try:
                    analyzer = load_florence_analyzer(FLORENCE_CHECKPOINT)
                    saved_attr = analyzer.save_attribute_report(active_attr)
                    st.session_state[f"saved_attr_path::{attr_key}"] = str(saved_attr)
                    st.success(f"Saved report: `{saved_attr.name}`")
                except FlorenceAnalysisError as exc:
                    st.error(f"Could not save report: {exc}")
            saved_attr_path = st.session_state.get(f"saved_attr_path::{attr_key}")
            if saved_attr_path:
                st.caption(f"**Saved attribute report:** `{saved_attr_path}`")

            with st.expander("View Stage 3.1 JSON Attribute Report", expanded=False):
                st.json(active_attr)
        else:
            st.caption("Click **Analyze Selected Person** to extract observable visual attributes from this crop.")

    # ==================== STAGE 3.2: IMAGE INTELLIGENCE & QUALITY INSPECTION ====================
    st.divider()
    st.subheader("Image Intelligence & Quality Inspection")
    st.caption(
        "Inspect objective image quality metrics (OpenCV + optional pyiqa BRISQUE/NIQE/MUSIQ) "
        "and run **optional** restoration on a separate copy. Original photographs and crops "
        "are never overwritten or replaced as evidence."
    )

    iq_target = st.radio(
        "Inspect target:",
        options=["Selected person crop", "Full original photograph"],
        horizontal=True,
        key=f"iq_target_{selected_pid}",
    )
    iq_path = Path(crop_info["crop_path"]) if iq_target == "Selected person crop" else selected_image_path
    use_pyiqa_chk = st.checkbox(
        "Include learned IQA metrics (BRISQUE / NIQE / MUSIQ via pyiqa, if installed)",
        value=False,
        key=f"iq_pyiqa_{selected_pid}",
    )
    iq_cache = st.session_state.setdefault("quality_cache", {})
    iq_key = f"{iq_path.resolve()}::{use_pyiqa_chk}"

    if st.button("Run Quality Inspection", key=f"run_iq_{selected_pid}"):
        with st.spinner("Measuring sharpness, blur, exposure, noise, and IQA metrics..."):
            qa = load_quality_analyzer(use_pyiqa=use_pyiqa_chk)
            q_rep = qa.analyze_image(iq_path)
            saved_q = EnhancementManager().save_quality_report(q_rep, iq_path.stem)
            q_rep["saved_path"] = str(saved_q)
            iq_cache[iq_key] = q_rep

    q_rep = iq_cache.get(iq_key)
    if q_rep is not None:
        qm1, qm2, qm3, qm4 = st.columns(4)
        qm1.metric("Dimensions", f"{q_rep['image_dimensions']['width']}×{q_rep['image_dimensions']['height']}")
        qm2.metric("Laplacian Var", f"{q_rep['sharpness']['laplacian_variance']}")
        qm3.metric("Brightness", f"{q_rep['lighting']['mean_brightness']}/255")
        qm4.metric("Noise σ", f"{q_rep['noise']['estimated_noise_sigma']}")

        st.markdown(
            f"**Sharpness:** `{q_rep['sharpness']['status']}` · "
            f"**Blur:** `{q_rep['blur']['blur_type']}` · "
            f"**Exposure:** `{q_rep['lighting']['exposure_status']}` · "
            f"**Noise:** `{q_rep['noise']['noise_level']}` "
            f"(JPEG blockiness: `{q_rep['noise']['jpeg_blockiness_ratio']}`)"
        )
        iqa_info = q_rep.get("iqa_metrics", {})
        if iqa_info.get("scores"):
            score_cols = st.columns(len(iqa_info["scores"]))
            for col, (m_name, m_val) in zip(score_cols, iqa_info["scores"].items()):
                col.metric(m_name.upper(), f"{m_val['score']}", help=m_val["direction"])
        else:
            st.caption(iqa_info.get("note", "Learned IQA metrics not run."))

        st.info(q_rep["overall_interpretation"])
        if q_rep.get("recommended_enhancements"):
            st.caption("**Suggested optional operations:** " + ", ".join(q_rep["recommended_enhancements"]))
        if q_rep.get("saved_path"):
            st.caption(f"**Quality report saved:** `{q_rep['saved_path']}`")

    st.markdown("##### Optional Enhancement Controls (Applied to a Copy Only)")
    ec1, ec2, ec3, ec4, ec5 = st.columns(5)
    do_denoise = ec1.checkbox("Denoising", value=False, key=f"enh_den_{selected_pid}")
    do_bc = ec2.checkbox("Brightness / Contrast", value=False, key=f"enh_bc_{selected_pid}")
    do_sharp = ec3.checkbox("Mild Sharpening", value=False, key=f"enh_sh_{selected_pid}")
    do_upscale = ec4.checkbox("AI Upscaling (ESRGAN)", value=False, key=f"enh_up_{selected_pid}")
    do_deblur = ec5.checkbox("Motion Deblurring", value=False, key=f"enh_db_{selected_pid}")

    enh_cache = st.session_state.setdefault("enhancement_cache", {})
    enh_key = f"{iq_path.resolve()}::{selected_pid}"

    if st.button("Generate Enhanced Copy", key=f"gen_enh_{selected_pid}"):
        ops = []
        if do_denoise:
            ops.append("opencv_denoise")
        if do_bc:
            ops.append("opencv_brightness_contrast")
        if do_sharp:
            ops.append("opencv_mild_sharpen")
        if do_deblur:
            ops.append("wiener_motion_deblur")
        if do_upscale:
            ops.append("realesrgan_upscale")

        if not ops:
            st.warning("Select at least one enhancement checkbox above.")
        else:
            with st.spinner("Generating enhanced copy and traceability report..."):
                mgr = EnhancementManager(use_pyiqa=False)
                enh_rep = mgr.enhance(iq_path, operations=ops, save_outputs=True)
                enh_cache[enh_key] = enh_rep
                st.success("Enhanced copy created (original evidence untouched).")

    enh_rep = enh_cache.get(enh_key)
    if enh_rep is not None:
        if enh_rep.get("warnings"):
            for w in enh_rep["warnings"]:
                st.warning(w)
        cmp_l, cmp_r = st.columns(2, gap="medium")
        with cmp_l:
            st.image(
                cv2.cvtColor(load_image_bgr(enh_rep["original_image_path"]), cv2.COLOR_BGR2RGB),
                caption="ORIGINAL (Verified Evidence — Unmodified)",
                use_container_width=True,
            )
        with cmp_r:
            st.image(
                cv2.cvtColor(load_image_bgr(enh_rep["enhanced_image_path"]), cv2.COLOR_BGR2RGB),
                caption="ENHANCED PREVIEW (Derived — Not Original Evidence)",
                use_container_width=True,
            )
        bq = enh_rep["before_quality"]
        aq = enh_rep["after_quality"]
        st.caption(
            f"**Before → After:** Laplacian `{bq['sharpness']['laplacian_variance']} → {aq['sharpness']['laplacian_variance']}` · "
            f"Brightness `{bq['lighting']['mean_brightness']} → {aq['lighting']['mean_brightness']}` · "
            f"Noise σ `{bq['noise']['estimated_noise_sigma']} → {aq['noise']['estimated_noise_sigma']}`"
        )

        if iq_target == "Selected person crop":
            if st.button("Compare Florence-2: Original vs Enhanced", key=f"cmp_fl_{selected_pid}"):
                with st.spinner("Running Florence-2 comparison on original and enhanced crops..."):
                    analyzer = load_florence_analyzer(FLORENCE_CHECKPOINT)
                    orig_fl = attr_cache.get(attr_key) or analyzer.analyze_crop(
                        enh_rep["original_image_path"],
                        image_id=selected_image_path.name,
                        person_id=selected_pid,
                        save_raw=True,
                        save_report=False,
                    )
                    enh_fl = analyzer.analyze_crop(
                        enh_rep["enhanced_image_path"],
                        image_id=f"{selected_image_path.stem}_enhanced",
                        person_id=selected_pid,
                        save_raw=True,
                        save_report=False,
                    )
                    comp_rep = build_and_save_comparison(enh_rep, orig_fl, enh_fl)
                    st.session_state[f"comp_rep::{enh_key}"] = comp_rep

            comp_rep = st.session_state.get(f"comp_rep::{enh_key}")
            if comp_rep is not None:
                fc = comp_rep["florence_comparison"]
                st.warning(comp_rep["evidence_warning"])
                cc1, cc2 = st.columns(2)
                cc1.markdown(f"**Original description:** {fc.get('original_general_description')}")
                cc2.markdown(f"**Enhanced description:** {fc.get('enhanced_general_description')}")
                st.write("**Consistent across both:**", fc.get("consistent_attributes", {}))
                st.write("**Original only:**", fc.get("original_only_attributes", {}))
                st.write("**Changed:**", fc.get("changed_attributes", {}))
                st.write("**Enhanced only (potentially artificial):**", fc.get("enhanced_only_potentially_artificial", {}))
                st.caption(f"**Comparison report saved:** `{comp_rep['comparison_report_path']}`")

    # ==================== ADVANCED AI IMAGE UNDERSTANDING (QWEN2.5-VL 3B) ====================
    st.divider()
    st.subheader("Advanced AI Image Understanding")
    st.warning(HUMAN_VERIFICATION_WARNING)

    qwen_analyzer = QwenImageAnalyzer()
    q_ok, q_status_msg = qwen_analyzer.is_available()
    st.caption(f"**Qwen2.5-VL 3B Status:** `{q_status_msg}` · **Florence-2 Status:** `Ready ({FLORENCE_CHECKPOINT})`")

    adv_source_mode = st.radio(
        "Target photograph for Advanced AI Understanding:",
        options=["Use active selected crop", "Use full active photograph", "Upload a separate photograph"],
        horizontal=True,
        key=f"adv_src_mode_{selected_pid}",
    )

    adv_target_path: Path | None = None
    if adv_source_mode == "Use active selected crop":
        adv_target_path = Path(crop_info["crop_path"])
    elif adv_source_mode == "Use full active photograph":
        adv_target_path = selected_image_path
    else:
        adv_upload = st.file_uploader(
            "Upload photograph (JPG, JPEG, PNG, WEBP — analyzed locally only)",
            type=["jpg", "jpeg", "png", "webp"],
            key="adv_qwen_uploader",
        )
        if adv_upload is not None:
            adv_tmp = Path(tempfile.gettempdir()) / "setu_adv_uploads"
            adv_tmp.mkdir(parents=True, exist_ok=True)
            safe_name = Path(adv_upload.name).name
            dest_p = adv_tmp / safe_name
            dest_p.write_bytes(adv_upload.getbuffer())
            adv_target_path = dest_p

    if adv_target_path is not None and adv_target_path.is_file():
        prev_col, ctrl_col = st.columns([1, 2], gap="medium")
        with prev_col:
            st.image(
                cv2.cvtColor(load_image_bgr(adv_target_path), cv2.COLOR_BGR2RGB),
                caption=f"Preview: {adv_target_path.name} (Original untouched)",
                use_container_width=True,
            )

        adv_qwen_cache = st.session_state.setdefault("adv_qwen_cache", {})
        adv_fl_cache = st.session_state.setdefault("adv_fl_cache", {})
        adv_cmp_cache = st.session_state.setdefault("adv_cmp_cache", {})
        adv_key = str(adv_target_path.resolve())

        with ctrl_col:
            b1, b2, b3 = st.columns(3)
            run_q_btn = b1.button("Run Qwen2.5-VL 3B", key="adv_run_qwen", disabled=not q_ok)
            run_f_btn = b2.button("Run Florence-2", key="adv_run_florence")
            run_both_btn = b3.button("Run Both (Sequential)", key="adv_run_both", disabled=not q_ok)

            if run_q_btn:
                with st.spinner("Running Qwen2.5-VL 3B locally via Ollama..."):
                    try:
                        q_res = qwen_analyzer.analyze_image(adv_target_path, save_report=True, unload_after=True)
                        adv_qwen_cache[adv_key] = q_res
                    except QwenImageError as exc:
                        st.error(f"Qwen2.5-VL analysis failed: {exc}")

            if run_f_btn:
                with st.spinner("Running Florence-2 locally..."):
                    try:
                        t_f0 = time.perf_counter()
                        fl = load_florence_analyzer(FLORENCE_CHECKPOINT)
                        f_res = fl.analyze_crop(
                            adv_target_path,
                            image_id=adv_target_path.name,
                            person_id=selected_pid,
                            save_raw=True,
                            save_report=True,
                        )
                        f_res["_elapsed_sec"] = round(time.perf_counter() - t_f0, 3)
                        adv_fl_cache[adv_key] = f_res
                    except FlorenceAnalysisError as exc:
                        st.error(f"Florence-2 analysis failed: {exc}")

            if run_both_btn:
                with st.spinner("Running Quality Assessment → Qwen2.5-VL → Florence-2 sequentially..."):
                    try:
                        fl = load_florence_analyzer(FLORENCE_CHECKPOINT)
                        mgr = ModelComparisonManager(qwen_analyzer=qwen_analyzer, florence_analyzer=fl)
                        uni = mgr.run_unified_pipeline(adv_target_path, person_id=selected_pid, use_pyiqa=False)
                        adv_qwen_cache[adv_key] = uni["qwen_analysis"]
                        adv_fl_cache[adv_key] = uni["florence_analysis"]
                        adv_cmp_cache[adv_key] = uni
                    except Exception as exc:
                        st.error(f"Sequential pipeline failed: {exc}")

            q_res = adv_qwen_cache.get(adv_key)
            f_res = adv_fl_cache.get(adv_key)
            uni_res = adv_cmp_cache.get(adv_key)

            if q_res is not None:
                rt = q_res.get("runtime_metrics") or {}
                st.caption(
                    f"**Qwen2.5-VL 3B:** `{rt.get('processing_time_sec', 'N/A')}s` · "
                    f"Device: `{rt.get('execution_device', 'unknown')}` · "
                    f"VRAM: `{rt.get('vram_mb', 'N/A')} MB` · Status: `{q_res.get('analysis_status')}`"
                )
            if f_res is not None:
                st.caption(
                    f"**Florence-2:** `{f_res.get('_elapsed_sec', 'N/A')}s` · "
                    f"Device: `{f_res.get('device', 'N/A')}` · "
                    f"Peak VRAM: `{f_res.get('peak_vram_mb', 'N/A')} MB`"
                )

        if q_res is not None:
            with st.expander("Scene Description (Qwen2.5-VL 3B)", expanded=True):
                sc = q_res.get("scene") or {}
                st.markdown(f"**Environment:** `{sc.get('environment')}`")
                st.write(sc.get("description") or "No scene description extracted.")
                st.json(sc)

            with st.expander("Person Observations (Non-Biometric)", expanded=False):
                st.json(q_res.get("people") or [])

            with st.expander("Object Observations", expanded=False):
                st.json(q_res.get("objects") or [])

            vt_col, sp_col = st.columns(2)
            with vt_col:
                with st.expander("Visible Text", expanded=False):
                    st.json(q_res.get("visible_text") or [])
            with sp_col:
                with st.expander("Spatial Relationships", expanded=False):
                    st.json(q_res.get("spatial_relationships") or [])

            with st.expander("Uncertainty & Limitations", expanded=False):
                st.write("**Uncertainties:**", q_res.get("uncertainties") or [])
                st.write("**Image Limitations:**", q_res.get("limitations") or [])

            st.download_button(
                "Export Qwen2.5-VL JSON Report",
                data=json.dumps(q_res, indent=2, ensure_ascii=False),
                file_name=f"{adv_target_path.stem}_qwen25vl_report.json",
                mime="application/json",
                key="adv_dl_qwen_json",
            )

        if uni_res is not None or (q_res is not None and f_res is not None):
            cmp_obj = uni_res["model_comparison"] if uni_res is not None else ModelComparisonManager().compare_reports(
                adv_target_path, q_res, f_res, save_report=False
            )
            with st.expander("Side-by-Side Model Comparison (Qwen2.5-VL 3B vs Florence-2)", expanded=True):
                st.markdown(ModelComparisonManager.render_markdown_summary(cmp_obj))
                export_payload = uni_res if uni_res is not None else cmp_obj
                st.download_button(
                    "Export Unified / Comparison JSON Report",
                    data=json.dumps(export_payload, indent=2, ensure_ascii=False),
                    file_name=f"{adv_target_path.stem}_model_comparison.json",
                    mime="application/json",
                    key="adv_dl_cmp_json",
                )


if __name__ == "__main__":
    main()
