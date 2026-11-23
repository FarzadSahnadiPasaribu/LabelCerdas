"""Configurable preprocessing pipeline (FR-PRE). Steps are composed from YAML."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

import cv2
import numpy as np
import yaml
from pydantic import BaseModel

from labelcerdas.io import resize_max_side


class PreprocError(Exception):
    pass


class PreprocConfig(BaseModel):
    name: str = ""
    steps: list[dict[str, Any]] = []
    binarize: Literal["none", "otsu", "adaptive", "sauvola"] = "none"
    max_side: int | None = None


@dataclass
class PreprocResult:
    image: np.ndarray
    debug_images: dict[str, np.ndarray] = field(default_factory=dict)
    steps_applied: list[str] = field(default_factory=list)


def load_preproc_config(path: str | Path) -> PreprocConfig:
    p = Path(path)
    with open(p, encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    data.setdefault("name", p.stem)
    return PreprocConfig.model_validate(data)


def to_gray(img: np.ndarray) -> np.ndarray:
    if img.ndim == 2:
        return img
    out: np.ndarray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    return out


def to_bgr(img: np.ndarray) -> np.ndarray:
    """OCR engines expect 3 channels; grayscale/binary images are replicated."""
    if img.ndim == 3:
        return img
    out: np.ndarray = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    return out


# ---- steps --------------------------------------------------------------
def _grayscale(img: np.ndarray, **_: Any) -> np.ndarray:
    return to_gray(img)


def _resize(img: np.ndarray, max_side: int = 2000, **_: Any) -> np.ndarray:
    return resize_max_side(img, int(max_side))


def _glare_reduction(
    img: np.ndarray,
    method: str = "clahe_L",
    clip_limit: float = 2.0,
    tile: tuple[int, int] | list[int] = (8, 8),
    saturated_thresh: int = 245,
    **_: Any,
) -> np.ndarray:
    gray_input = img.ndim == 2
    if method == "clahe_L":
        clahe = cv2.createCLAHE(
            clipLimit=float(clip_limit), tileGridSize=(int(tile[0]), int(tile[1]))
        )
        if gray_input:
            out: np.ndarray = clahe.apply(img)
            return out
        lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
        lab[:, :, 0] = clahe.apply(lab[:, :, 0])
        res: np.ndarray = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
        return res
    if method == "inpaint":
        gray = to_gray(img)
        raw_mask = (gray >= int(saturated_thresh)).astype(np.uint8) * 255
        mask = cv2.dilate(raw_mask, np.ones((5, 5), np.uint8))
        out2: np.ndarray = cv2.inpaint(img, mask, 3, cv2.INPAINT_TELEA)
        return out2
    raise PreprocError(f"Metode glare_reduction tidak dikenal: {method}")


def _estimate_skew(gray: np.ndarray, method: str) -> float:
    """Skew angle in degrees (positive = text rotated counter-clockwise)."""
    if method == "hough":
        edges = cv2.Canny(gray, 50, 150)
        lines = cv2.HoughLinesP(
            edges, 1, np.pi / 180, 80, minLineLength=max(30, gray.shape[1] // 8), maxLineGap=10
        )
        if lines is None:
            return 0.0
        angles = [
            float(np.degrees(np.arctan2(-(y2 - y1), x2 - x1)))
            for x1, y1, x2, y2 in lines[:, 0]
            if abs(np.degrees(np.arctan2(y2 - y1, x2 - x1))) < 45
        ]
        return float(np.median(angles)) if angles else 0.0
    if method == "min_area_rect":
        _, bw = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        pts = cv2.findNonZero(bw)
        if pts is None or len(pts) < 50:
            return 0.0
        angle = float(cv2.minAreaRect(pts)[-1])
        # normalise OpenCV's convention to (-45, 45]
        if angle > 45:
            angle -= 90
        elif angle < -45:
            angle += 90
        return angle
    raise PreprocError(f"Metode deskew tidak dikenal: {method}")


def _deskew(
    img: np.ndarray, method: str = "min_area_rect", max_angle: float = 20, **_: Any
) -> np.ndarray:
    angle = _estimate_skew(to_gray(img), method)
    if abs(angle) < 0.3 or abs(angle) > float(max_angle):
        return img
    h, w = img.shape[:2]
    mat = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
    out: np.ndarray = cv2.warpAffine(
        img, mat, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE
    )
    return out


def _denoise(img: np.ndarray, method: str = "none", **_: Any) -> np.ndarray:
    if method == "none":
        return img
    if method == "gaussian":
        out: np.ndarray = cv2.GaussianBlur(img, (3, 3), 0)
        return out
    if method == "median":
        out = cv2.medianBlur(img, 3)
        return out
    if method == "nlm":
        if img.ndim == 2:
            out = cv2.fastNlMeansDenoising(img, None, 10, 7, 21)
        else:
            out = cv2.fastNlMeansDenoisingColored(img, None, 10, 10, 7, 21)
        return out
    raise PreprocError(f"Metode denoise tidak dikenal: {method}")


def _order_quad(pts: np.ndarray) -> np.ndarray:
    """Order 4 points as top-left, top-right, bottom-right, bottom-left."""
    s = pts.sum(axis=1)
    diff = np.diff(pts, axis=1).ravel()
    return np.array(
        [pts[np.argmin(s)], pts[np.argmin(diff)], pts[np.argmax(s)], pts[np.argmax(diff)]],
        dtype=np.float32,
    )


def _perspective_roi(img: np.ndarray, min_area_ratio: float = 0.2, **_kwargs: Any) -> np.ndarray:
    """Optional 4-point perspective warp of the largest quadrilateral contour (FR-PRE-01)."""
    gray = to_gray(img)
    edges = cv2.Canny(cv2.GaussianBlur(gray, (5, 5), 0), 50, 150)
    contours, _hier = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    min_area = float(min_area_ratio) * img.shape[0] * img.shape[1]
    best: np.ndarray | None = None
    best_area = min_area
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < best_area:
            continue
        approx = cv2.approxPolyDP(cnt, 0.02 * cv2.arcLength(cnt, True), True)
        if len(approx) == 4:
            best = approx.reshape(4, 2).astype(np.float32)
            best_area = area
    if best is None:
        return img
    src = _order_quad(best)
    w = int(max(np.linalg.norm(src[1] - src[0]), np.linalg.norm(src[2] - src[3])))
    h = int(max(np.linalg.norm(src[3] - src[0]), np.linalg.norm(src[2] - src[1])))
    if w < 10 or h < 10:
        return img
    dst = np.array([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]], dtype=np.float32)
    mat = cv2.getPerspectiveTransform(src, dst)
    out: np.ndarray = cv2.warpPerspective(img, mat, (w, h))
    return out


_STEPS = {
    "resize": _resize,
    "grayscale": _grayscale,
    "glare_reduction": _glare_reduction,
    "deskew": _deskew,
    "perspective_roi": _perspective_roi,
    "denoise": _denoise,
}


# ---- binarization ---------------------------------------------------------
def _sauvola(gray: np.ndarray, window: int = 25, k: float = 0.2, r: float = 128.0) -> np.ndarray:
    g = gray.astype(np.float64)
    mean = cv2.boxFilter(g, -1, (window, window), borderType=cv2.BORDER_REPLICATE)
    sq = cv2.boxFilter(g * g, -1, (window, window), borderType=cv2.BORDER_REPLICATE)
    std = np.sqrt(np.maximum(sq - mean * mean, 0.0))
    thresh = mean * (1.0 + k * (std / r - 1.0))
    return np.where(g > thresh, 255, 0).astype(np.uint8)


def binarize(img: np.ndarray, method: str) -> np.ndarray:
    if method == "none":
        return img
    gray = to_gray(img)
    if method == "otsu":
        _, out = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        return np.asarray(out, dtype=np.uint8)
    if method == "adaptive":
        out2: np.ndarray = cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 10
        )
        return out2
    if method == "sauvola":
        return _sauvola(gray)
    raise PreprocError(f"Metode binarisasi tidak dikenal: {method}")


def preprocess(img: np.ndarray, cfg: PreprocConfig, debug: bool = False) -> PreprocResult:
    """Apply configured steps then binarization. Deterministic; never mutates the input."""
    cur = img.copy()
    result = PreprocResult(image=cur)
    if cfg.max_side:
        cur = resize_max_side(cur, cfg.max_side)
        result.steps_applied.append("resize")
    for spec in cfg.steps:
        params = dict(spec)
        name = params.pop("name", None)
        fn = _STEPS.get(str(name))
        if fn is None:
            raise PreprocError(f"Langkah pra-pengolahan tidak dikenal: {name}")
        cur = fn(cur, **params)
        label = f"{name}:{params.get('method', '')}".rstrip(":")
        result.steps_applied.append(label)
        if debug:
            result.debug_images[f"{len(result.steps_applied):02d}_{label}"] = cur.copy()
    if cfg.binarize != "none":
        cur = binarize(cur, cfg.binarize)
        result.steps_applied.append(f"binarize:{cfg.binarize}")
        if debug:
            result.debug_images[f"{len(result.steps_applied):02d}_binarize"] = cur.copy()
    result.image = cur
    return result
