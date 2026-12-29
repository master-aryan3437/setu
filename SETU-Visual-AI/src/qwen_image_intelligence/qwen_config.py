"""Configuration and privacy defaults for SETU Qwen2.5-VL 3B Image Intelligence."""

from __future__ import annotations

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DEFAULT_QWEN_MODEL = "qwen2.5vl:3b"
DEFAULT_OLLAMA_HOST = "http://127.0.0.1:11434"
DEFAULT_REQUEST_TIMEOUT_SEC = 180.0
DEFAULT_MAX_IMAGE_EDGE = 768

SUPPORTED_IMAGE_EXTENSIONS: frozenset[str] = frozenset({".jpg", ".jpeg", ".png", ".webp"})

QWEN_REPORTS_DIR = PROJECT_ROOT / "outputs" / "qwen_reports"
MODEL_COMPARISON_REPORTS_DIR = PROJECT_ROOT / "outputs" / "model_comparison_reports"
UNIFIED_INTELLIGENCE_REPORTS_DIR = PROJECT_ROOT / "outputs" / "unified_intelligence_reports"

HUMAN_VERIFICATION_WARNING = (
    "AI-generated visual descriptions (Qwen2.5-VL 3B / Florence-2) are assistive "
    "observations only and REQUIRE human verification before any investigative use. "
    "No identity, ethnicity, religion, or biometric matching is performed."
)

PRIVACY_NOTICE = (
    "Processed locally via 127.0.0.1 Ollama endpoint. No external uploads, no raw "
    "personal image logging, and original evidence files remain unmodified."
)
