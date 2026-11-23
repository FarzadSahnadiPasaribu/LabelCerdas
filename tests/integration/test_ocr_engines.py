"""OCR integration tests (FR-OCR AC). Auto-skipped if the OCR extra is not installed."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import cv2
import numpy as np
import pytest

from labelcerdas.ocr import EasyOcrEngine, OcrCache, PaddleOcrEngine, run_cached
from labelcerdas.preprocess import PreprocConfig


def _synthetic_label() -> np.ndarray:
    img = np.full((220, 720, 3), 245, np.uint8)
    cv2.putText(
        img,
        "KOMPOSISI: TEPUNG TERIGU, GULA, SUSU BUBUK",
        (20, 85),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        (15, 15, 15),
        2,
        cv2.LINE_AA,
    )
    cv2.putText(
        img,
        "Dapat mengandung kacang tanah",
        (20, 155),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        (15, 15, 15),
        2,
        cv2.LINE_AA,
    )
    return img


@pytest.mark.ocr
@pytest.mark.skipif(
    importlib.util.find_spec("paddleocr") is None, reason="paddle extra not installed"
)
def test_paddle_ocr_reads_synthetic_label(tmp_path: Path) -> None:
    engine = PaddleOcrEngine()
    img = _synthetic_label()
    cache = OcrCache(tmp_path)
    res = run_cached(engine, img, PreprocConfig(), cache)
    assert res.engine == "paddleocr"
    assert "latin_PP-OCRv5_mobile_rec" in res.model_name
    assert len(res.lines) >= 1
    joined = " ".join(ln.text.lower() for ln in res.lines)
    assert "terigu" in joined or "susu" in joined
    for ln in res.lines:
        assert len(ln.box) == 4
        assert 0.0 <= ln.conf <= 1.0
    # second call hits cache
    res2 = run_cached(engine, img, PreprocConfig(), cache)
    assert res2 == res


@pytest.mark.ocr
@pytest.mark.skipif(
    importlib.util.find_spec("easyocr") is None, reason="easyocr extra not installed"
)
def test_easyocr_reads_synthetic_label(tmp_path: Path) -> None:
    engine = EasyOcrEngine(languages=("id", "en"), gpu=False)
    img = _synthetic_label()
    cache = OcrCache(tmp_path)
    res = run_cached(engine, img, PreprocConfig(), cache)
    assert res.engine == "easyocr"
    assert len(res.lines) >= 1
    joined = " ".join(ln.text.lower() for ln in res.lines)
    assert "terigu" in joined or "susu" in joined
    for ln in res.lines:
        assert len(ln.box) == 4
        assert 0.0 <= ln.conf <= 1.0
    res2 = run_cached(engine, img, PreprocConfig(), cache)
    assert res2 == res
