"""EasyOCR adapter (languages id + en). Models load lazily and are cached per process."""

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
_READERS: dict[tuple[tuple[str, ...], bool, str | None], Any] = {}


def _version() -> str:
    try:
        return importlib.metadata.version("easyocr")
    except importlib.metadata.PackageNotFoundError:
        return "not-installed"


class EasyOcrEngine:
    name = "easyocr"

    def __init__(
        self,
        languages: tuple[str, ...] = ("id", "en"),
        gpu: bool = False,
        model_storage_directory: str | None = None,
    ) -> None:
        self.languages = languages
        self.gpu = gpu
        self.model_storage_directory = model_storage_directory or os.environ.get(
            "EASYOCR_MODULE_PATH"
        )
        # EasyOCR picks the shared Latin recognition model for id+en ("latin_g2" in v1.7.x).
        self.model_name = "easyocr:" + "+".join(languages)
        self.lib_version = _version()

    def _reader(self) -> Any:
        key = (self.languages, self.gpu, self.model_storage_directory)
        if key not in _READERS:
            try:
                import easyocr
            except ImportError as exc:
                raise OcrUnavailableError(
                    "EasyOCR belum terpasang. Pasang dengan: uv sync --extra easyocr"
                ) from exc
            kwargs: dict[str, Any] = {"gpu": self.gpu, "verbose": False}
            if self.model_storage_directory:
                kwargs["model_storage_directory"] = self.model_storage_directory
            try:
                reader = easyocr.Reader(list(self.languages), **kwargs)
            except Exception as exc:  # model download/load failure
                raise OcrUnavailableError(f"Model EasyOCR gagal dimuat: {exc}") from exc
            _READERS[key] = reader
            rec_net = getattr(reader, "model_lang", self.model_name)
            log.info(
                "EasyOCR loaded: langs=%s model=%s device=%s version=%s",
                self.languages,
                rec_net,
                "gpu" if self.gpu else "cpu",
                self.lib_version,
            )
        return _READERS[key]

    def run(self, image: np.ndarray) -> OcrResult:
        reader = self._reader()
        t0 = time.perf_counter()
        raw = reader.readtext(image)
        elapsed = time.perf_counter() - t0
        lines = [
            OcrLine(text=str(text), box=quad_from_points(box), conf=float(min(1.0, max(0.0, conf))))
            for box, text, conf in raw
        ]
        return OcrResult(
            engine=self.name,
            model_name=self.model_name,
            lib_version=self.lib_version,
            lines=lines,
            elapsed_s=elapsed,
        )
