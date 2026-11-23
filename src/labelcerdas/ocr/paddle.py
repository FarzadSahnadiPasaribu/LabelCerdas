"""PaddleOCR 3.x adapter using the Latin PP-OCRv5 recognition model (FR-OCR-01..04)."""

from __future__ import annotations

import importlib.metadata
import logging
import os
import time
from typing import Any

import numpy as np

from labelcerdas.models import OcrLine, OcrResult
from labelcerdas.ocr.base import OcrUnavailableError, quad_from_points

log = logging.getLogger(__name__)
DEFAULT_REC_MODEL = "latin_PP-OCRv5_mobile_rec"
_PIPELINES: dict[tuple[Any, ...], tuple[Any, str]] = {}


def _version() -> str:
    try:
        return importlib.metadata.version("paddleocr")
    except importlib.metadata.PackageNotFoundError:
        return "not-installed"


def _loaded_model_names(ocr: Any, fallback_rec: str) -> str:
    """Inspect the loaded PaddleX pipeline for actual det + rec model names (PRD A3)."""
    names: list[str] = []
    wrapper = getattr(ocr, "paddlex_pipeline", None)
    inner = getattr(wrapper, "_pipeline", wrapper)
    for attr in ("text_det_model", "text_rec_model"):
        model = getattr(inner, attr, None)
        mname = getattr(model, "model_name", None)
        if mname:
            names.append(str(mname))
    return "+".join(names) if names else fallback_rec


class PaddleOcrEngine:
    name = "paddleocr"

    def __init__(
        self,
        rec_model_name: str = DEFAULT_REC_MODEL,
        det_model_name: str | None = None,
        *,
        use_doc_orientation_classify: bool = False,
        use_doc_unwarping: bool = False,
        use_textline_orientation: bool = False,
        device: str = "cpu",
        enable_mkldnn: bool = False,
    ) -> None:
        self.rec_model_name = rec_model_name
        self.det_model_name = det_model_name
        self.use_doc_orientation_classify = use_doc_orientation_classify
        self.use_doc_unwarping = use_doc_unwarping
        self.use_textline_orientation = use_textline_orientation
        self.device = device
        self.enable_mkldnn = enable_mkldnn
        flags = [
            f
            for f, on in (
                ("doc_ori", use_doc_orientation_classify),
                ("unwarp", use_doc_unwarping),
                ("line_ori", use_textline_orientation),
            )
            if on
        ]
        parts = [det_model_name or "default_det", rec_model_name, *flags]
        self.model_name = "+".join(parts)
        self.lib_version = _version()

    def _cache_tuple(self) -> tuple[Any, ...]:
        return (
            self.rec_model_name,
            self.det_model_name,
            self.use_doc_orientation_classify,
            self.use_doc_unwarping,
            self.use_textline_orientation,
            self.device,
            self.enable_mkldnn,
        )

    def _pipeline(self) -> tuple[Any, str]:
        key = self._cache_tuple()
        if key not in _PIPELINES:
            os.environ.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")
            try:
                from paddleocr import PaddleOCR
            except ImportError as exc:
                raise OcrUnavailableError(
                    "PaddleOCR belum terpasang. Pasang dengan: uv sync --extra paddle"
                ) from exc
            kwargs: dict[str, Any] = {
                "text_recognition_model_name": self.rec_model_name,
                "use_doc_orientation_classify": self.use_doc_orientation_classify,
                "use_doc_unwarping": self.use_doc_unwarping,
                "use_textline_orientation": self.use_textline_orientation,
                "device": self.device,
                "enable_mkldnn": self.enable_mkldnn,
            }
            if self.det_model_name:
                kwargs["text_detection_model_name"] = self.det_model_name
            try:
                ocr = PaddleOCR(**kwargs)
            except Exception as exc:
                raise OcrUnavailableError(f"Model PaddleOCR gagal dimuat: {exc}") from exc
            loaded = _loaded_model_names(ocr, self.rec_model_name)
            log.info(
                "PaddleOCR loaded: models=%s device=%s version=%s mkldnn=%s",
                loaded,
                self.device,
                self.lib_version,
                self.enable_mkldnn,
            )
            _PIPELINES[key] = (ocr, loaded)
        return _PIPELINES[key]

    def run(self, image: np.ndarray) -> OcrResult:
        ocr, loaded_models = self._pipeline()
        t0 = time.perf_counter()
        raw = ocr.predict(image)
        elapsed = time.perf_counter() - t0
        lines: list[OcrLine] = []
        for page in raw or []:
            data = (
                page.json.get("res", page.json)
                if hasattr(page, "json") and not hasattr(page, "get")
                else page
            )
            texts = data.get("rec_texts", []) if hasattr(data, "get") else []
            scores = data.get("rec_scores", []) if hasattr(data, "get") else []
            polys = data.get("rec_polys", []) if hasattr(data, "get") else []
            for text, score, poly in zip(texts, scores, polys, strict=False):
                if not str(text).strip():
                    continue
                lines.append(
                    OcrLine(
                        text=str(text),
                        box=quad_from_points(poly),
                        conf=float(min(1.0, max(0.0, float(score)))),
                    )
                )
        return OcrResult(
            engine=self.name,
            model_name=loaded_models,
            lib_version=self.lib_version,
            lines=lines,
            elapsed_s=elapsed,
        )
