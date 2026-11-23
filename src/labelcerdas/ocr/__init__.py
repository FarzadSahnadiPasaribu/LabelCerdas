"""OCR engine adapters and result caching."""

from __future__ import annotations

from typing import Any

from labelcerdas.ocr.base import OcrEngine, OcrUnavailableError
from labelcerdas.ocr.cache import OcrCache, cache_key, run_cached
from labelcerdas.ocr.easyocr import EasyOcrEngine
from labelcerdas.ocr.paddle import PaddleOcrEngine


def create_engine(name: str, **kwargs: Any) -> OcrEngine:
    key = name.strip().lower()
    if key in ("paddle", "paddleocr"):
        return PaddleOcrEngine(**kwargs)
    if key == "easyocr":
        return EasyOcrEngine(**kwargs)
    raise ValueError(f"Engine OCR tidak dikenal: {name}")


__all__ = [
    "EasyOcrEngine",
    "OcrCache",
    "OcrEngine",
    "OcrUnavailableError",
    "PaddleOcrEngine",
    "cache_key",
    "create_engine",
    "run_cached",
]
