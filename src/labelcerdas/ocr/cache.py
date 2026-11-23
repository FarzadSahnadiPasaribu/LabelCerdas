"""OCR result cache keyed by image hash + preprocessing + engine + model version (FR-EVAL-06)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

from labelcerdas.models import OcrResult
from labelcerdas.ocr.base import OcrEngine
from labelcerdas.preprocess.pipeline import PreprocConfig, preprocess, to_bgr


def cache_key(image: np.ndarray, preproc: PreprocConfig, engine: OcrEngine) -> str:
    h = hashlib.sha256()
    h.update(str(image.shape).encode())
    h.update(np.ascontiguousarray(image).tobytes())
    h.update(preproc.model_dump_json().encode())
    h.update(f"|{engine.name}|{engine.model_name}|{engine.lib_version}".encode())
    return h.hexdigest()


class OcrCache:
    def __init__(self, directory: str | Path) -> None:
        self.dir = Path(directory)

    def _path(self, key: str) -> Path:
        return self.dir / f"{key}.json"

    def get(self, key: str) -> OcrResult | None:
        p = self._path(key)
        if not p.exists():
            return None
        try:
            return OcrResult.model_validate(json.loads(p.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            return None  # corrupt entry: treat as a miss

    def put(self, key: str, result: OcrResult) -> None:
        self.dir.mkdir(parents=True, exist_ok=True)
        tmp = self._path(key).with_suffix(".tmp")
        tmp.write_text(result.model_dump_json(), encoding="utf-8")
        tmp.replace(self._path(key))


def run_cached(
    engine: OcrEngine, image: np.ndarray, preproc: PreprocConfig, cache: OcrCache | None
) -> OcrResult:
    """Preprocess `image`, run OCR, using the cache when available."""
    key = cache_key(image, preproc, engine)
    if cache is not None:
        hit = cache.get(key)
        if hit is not None:
            return hit
    result = engine.run(to_bgr(preprocess(image, preproc).image))
    if cache is not None:
        cache.put(key, result)
    return result
