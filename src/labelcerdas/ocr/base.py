"""OCR engine protocol (FR-OCR-01, 03)."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

import numpy as np

from labelcerdas.models import OcrResult, Point


class OcrUnavailableError(Exception):
    """The OCR extra is not installed or the model failed to load. Message is user-facing."""


@runtime_checkable
class OcrEngine(Protocol):
    name: str  # "paddleocr" | "easyocr"
    model_name: str  # configured/recognized model, known without loading
    lib_version: str

    def run(self, image: np.ndarray) -> OcrResult: ...


def quad_from_points(points: object) -> list[Point]:
    """Reduce any polygon (N x 2) to a 4-point box (axis-aligned bounds if N != 4)."""
    arr = np.asarray(points, dtype=float).reshape(-1, 2)
    if len(arr) == 4:
        return [(float(x), float(y)) for x, y in arr]
    x0, y0 = arr.min(axis=0)
    x1, y1 = arr.max(axis=0)
    return [
        (float(x0), float(y0)),
        (float(x1), float(y0)),
        (float(x1), float(y1)),
        (float(x0), float(y1)),
    ]
