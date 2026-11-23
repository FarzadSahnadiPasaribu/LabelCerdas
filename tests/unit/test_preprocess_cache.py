from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
import pytest

from labelcerdas.models import OcrLine, OcrResult
from labelcerdas.ocr.cache import OcrCache, cache_key, run_cached
from labelcerdas.preprocess.pipeline import (
    PreprocConfig,
    PreprocError,
    load_preproc_config,
    preprocess,
    to_bgr,
)

ROOT = Path(__file__).resolve().parents[2]
PRE = ROOT / "configs" / "preproc"


def text_image(angle: float = 0.0) -> np.ndarray:
    img = np.full((240, 480, 3), 235, np.uint8)
    for i, word in enumerate(["KOMPOSISI TEPUNG TERIGU", "GULA SUSU BUBUK", "GARAM AIR MINYAK"]):
        cv2.putText(img, word, (20, 60 + i * 60), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (20, 20, 20), 2)
    if angle:
        h, w = img.shape[:2]
        m = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
        img = cv2.warpAffine(img, m, (w, h), borderValue=(235, 235, 235))
    return img


@pytest.mark.parametrize(
    "name", ["A_none", "B_gray_otsu", "C_gray_adaptive", "D_clahe_deglare_deskew", "E_best"]
)
def test_all_standard_configs_run_and_are_deterministic(name: str) -> None:
    cfg = load_preproc_config(PRE / f"{name}.yaml")
    img = text_image()
    before = img.copy()
    a = preprocess(img, cfg)
    b = preprocess(img, cfg)
    assert np.array_equal(a.image, b.image)
    assert np.array_equal(img, before)  # input untouched
    assert a.image.dtype == np.uint8
    assert a.image.shape[:2] == img.shape[:2]


def test_config_a_is_identity() -> None:
    img = text_image()
    res = preprocess(img, load_preproc_config(PRE / "A_none.yaml"))
    assert np.array_equal(res.image, img) and res.steps_applied == []


@pytest.mark.parametrize("method", ["otsu", "adaptive", "sauvola"])
def test_binarize_outputs_two_levels(method: str) -> None:
    res = preprocess(text_image(), PreprocConfig(steps=[{"name": "grayscale"}], binarize=method))  # type: ignore[arg-type]
    assert res.image.ndim == 2
    assert set(np.unique(res.image)) <= {0, 255}
    assert to_bgr(res.image).shape[2] == 3


def test_grayscale_shape() -> None:
    res = preprocess(text_image(), PreprocConfig(steps=[{"name": "grayscale"}]))
    assert res.image.ndim == 2


@pytest.mark.parametrize("method", ["clahe_L", "inpaint"])
def test_glare_reduction_keeps_shape_dtype(method: str) -> None:
    img = text_image()
    img[10:40, 10:60] = 255
    res = preprocess(img, PreprocConfig(steps=[{"name": "glare_reduction", "method": method}]))
    assert res.image.shape == img.shape and res.image.dtype == np.uint8


def test_inpaint_removes_saturated_blob() -> None:
    img = np.full((100, 100, 3), 120, np.uint8)
    img[40:50, 40:50] = 255
    out = preprocess(
        img, PreprocConfig(steps=[{"name": "glare_reduction", "method": "inpaint"}])
    ).image
    assert out[45, 45].mean() < 200


@pytest.mark.parametrize("method", ["gaussian", "median", "nlm", "none"])
def test_denoise(method: str) -> None:
    img = text_image()
    res = preprocess(img, PreprocConfig(steps=[{"name": "denoise", "method": method}]))
    assert res.image.shape == img.shape


def _skew_estimate(img: np.ndarray) -> float:
    from labelcerdas.preprocess.pipeline import _estimate_skew, to_gray

    return _estimate_skew(to_gray(img), "min_area_rect")


@pytest.mark.parametrize("angle", [-8.0, 5.0, 12.0])
def test_deskew_reduces_skew(angle: float) -> None:
    skewed = text_image(angle)
    fixed = preprocess(
        skewed, PreprocConfig(steps=[{"name": "deskew", "method": "min_area_rect"}])
    ).image
    assert abs(_skew_estimate(fixed)) < abs(_skew_estimate(skewed))


def test_deskew_skips_beyond_max_angle() -> None:
    skewed = text_image(30.0)
    out = preprocess(
        skewed,
        PreprocConfig(steps=[{"name": "deskew", "method": "min_area_rect", "max_angle": 20}]),
    ).image
    assert np.array_equal(out, skewed)


def test_resize_step_and_debug_images() -> None:
    cfg = PreprocConfig(steps=[{"name": "resize", "max_side": 100}, {"name": "grayscale"}])
    res = preprocess(text_image(), cfg, debug=True)
    assert max(res.image.shape[:2]) == 100
    assert len(res.debug_images) == 2


def test_deskew_hough_and_perspective_roi() -> None:
    img = text_image(6.0)
    res = preprocess(img, PreprocConfig(steps=[{"name": "deskew", "method": "hough"}]))
    assert res.image.shape == img.shape
    # perspective_roi with a bright card on a dark background
    card = np.zeros((200, 300, 3), np.uint8)
    cv2.rectangle(card, (30, 30), (270, 170), (240, 240, 240), -1)
    warped = preprocess(card, PreprocConfig(steps=[{"name": "perspective_roi"}])).image
    assert warped.ndim == 3 and warped.shape[0] > 50 and warped.shape[1] > 50
    # flat image with no quad falls back safely
    flat = np.full((80, 80, 3), 120, np.uint8)
    assert np.array_equal(
        preprocess(flat, PreprocConfig(steps=[{"name": "perspective_roi"}])).image, flat
    )


def test_quad_from_points_and_factory() -> None:
    from labelcerdas.ocr import EasyOcrEngine, PaddleOcrEngine, create_engine
    from labelcerdas.ocr.base import quad_from_points

    q4 = quad_from_points([[0, 0], [10, 0], [10, 5], [0, 5]])
    assert len(q4) == 4 and q4[1] == (10.0, 0.0)
    q6 = quad_from_points([[1, 2], [5, 2], [9, 3], [9, 7], [5, 8], [1, 7]])
    assert q6 == [(1.0, 2.0), (9.0, 2.0), (9.0, 8.0), (1.0, 8.0)]
    assert isinstance(create_engine("paddle"), PaddleOcrEngine)
    assert isinstance(create_engine("easyocr"), EasyOcrEngine)
    with pytest.raises(ValueError, match="tidak dikenal"):
        create_engine("tesseract")


def test_unknown_step_errors() -> None:
    with pytest.raises(PreprocError):
        preprocess(text_image(), PreprocConfig(steps=[{"name": "nope"}]))
    with pytest.raises(PreprocError):
        preprocess(text_image(), PreprocConfig(steps=[{"name": "deskew", "method": "bad"}]))


# ---- cache ----
class FakeEngine:
    name = "fake"
    model_name = "fake-model"
    lib_version = "1.0"

    def __init__(self) -> None:
        self.calls = 0

    def run(self, image: np.ndarray) -> OcrResult:
        self.calls += 1
        box = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
        return OcrResult(
            engine=self.name,
            model_name=self.model_name,
            lib_version=self.lib_version,
            lines=[OcrLine(text="susu", box=box, conf=0.9)],
            elapsed_s=0.01,
        )


def test_cache_hit_avoids_second_ocr_call(tmp_path: Path) -> None:
    eng = FakeEngine()
    cache = OcrCache(tmp_path)
    cfg = PreprocConfig(steps=[{"name": "grayscale"}])
    img = text_image()
    r1 = run_cached(eng, img, cfg, cache)
    r2 = run_cached(eng, img, cfg, cache)
    assert eng.calls == 1 and r1 == r2


def test_cache_key_depends_on_inputs() -> None:
    eng = FakeEngine()
    img = text_image()
    a = cache_key(img, PreprocConfig(), eng)
    assert a == cache_key(img.copy(), PreprocConfig(), eng)
    assert a != cache_key(img, PreprocConfig(binarize="otsu"), eng)
    assert a != cache_key(img[:, :-1], PreprocConfig(), eng)
    eng2 = FakeEngine()
    eng2.lib_version = "2.0"
    assert a != cache_key(img, PreprocConfig(), eng2)


def test_corrupt_cache_entry_is_a_miss(tmp_path: Path) -> None:
    cache = OcrCache(tmp_path)
    (tmp_path / "abc.json").write_text("{not json", encoding="utf-8")
    assert cache.get("abc") is None
    assert cache.get("missing") is None


def test_no_cache_always_runs() -> None:
    eng = FakeEngine()
    run_cached(eng, text_image(), PreprocConfig(), None)
    run_cached(eng, text_image(), PreprocConfig(), None)
    assert eng.calls == 2
