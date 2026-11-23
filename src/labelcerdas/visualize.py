"""Accessible highlight rendering on label images (FR-OUT-02)."""

from __future__ import annotations

import cv2
import numpy as np

from labelcerdas.models import AnalysisResult, Statement, Tier
from labelcerdas.preprocess.pipeline import to_bgr

# High-contrast BGR colors paired with distinct text/icon prefixes (never color-only).
_TIER_COLOR: dict[Tier, tuple[int, int, int]] = {
    Tier.DETECTED: (20, 20, 200),  # strong crimson
    Tier.REVIEW: (0, 125, 215),  # deep amber
}

_TIER_PREFIX: dict[Tier, str] = {
    Tier.DETECTED: "[!] TERDETEKSI",
    Tier.REVIEW: "[?] PERLU DICEK",
}


def _box_label(category: str, tier: Tier, statement: Statement) -> str:
    prefix = _TIER_PREFIX[tier]
    if statement is Statement.MAY_CONTAIN:
        return f"{prefix} (JEJAK): {category}"
    return f"{prefix}: {category}"


def draw_highlights(image: np.ndarray, result: AnalysisResult) -> np.ndarray:
    """Return a copy of `image` with polygon highlights + icon/text labels + legend bar."""
    canvas = to_bgr(image).copy()
    overlay = canvas.copy()
    h, w = canvas.shape[:2]

    # Collect active evidences sorted so DETECTED renders on top of REVIEW.
    items = [
        ev
        for cat in result.categories
        for ev in cat.evidences
        if ev.tier in (Tier.DETECTED, Tier.REVIEW) and ev.boxes
    ]
    items.sort(key=lambda e: 0 if e.tier is Tier.REVIEW else 1)

    labels_to_draw: list[tuple[int, int, str, tuple[int, int, int]]] = []
    for ev in items:
        color = _TIER_COLOR[ev.tier]
        thickness = 3 if ev.tier is Tier.DETECTED else 2
        label = _box_label(ev.category, ev.tier, ev.statement)
        for box in ev.boxes:
            pts = np.round(np.asarray(box, dtype=np.float32)).astype(np.int32).reshape(-1, 1, 2)
            cv2.fillPoly(overlay, [pts], color)
            cv2.polylines(canvas, [pts], True, color, thickness, cv2.LINE_AA)
            x0 = int(np.clip(pts[:, 0, 0].min(), 2, max(2, w - 10)))
            y0 = int(np.clip(pts[:, 0, 1].min(), 22, max(22, h - 4)))
            labels_to_draw.append((x0, y0, label, color))

    if items:
        cv2.addWeighted(overlay, 0.18, canvas, 0.82, 0.0, canvas)

    font = cv2.FONT_HERSHEY_SIMPLEX
    scale = max(0.45, min(0.75, w / 1100.0))
    for x0, y0, text, color in labels_to_draw:
        (tw, th), baseline = cv2.getTextSize(text, font, scale, 1)
        pad = 3
        rx0 = min(x0, max(0, w - tw - 2 * pad - 1))
        ry1 = max(th + baseline + 2 * pad, y0 - 2)
        ry0 = max(0, ry1 - th - baseline - 2 * pad)
        cv2.rectangle(canvas, (rx0, ry0), (min(w - 1, rx0 + tw + 2 * pad), ry1), color, -1)
        cv2.putText(
            canvas,
            text,
            (rx0 + pad, ry1 - baseline - pad),
            font,
            scale,
            (255, 255, 255),
            1,
            cv2.LINE_AA,
        )

    # Accessible footer legend bar (text + color chips, no safety claims).
    bar_h = 34
    bar = np.full((bar_h, w, 3), 245, dtype=np.uint8)
    legend = "[!] TERDETEKSI   |   [?] PERLU DICEK   |   Penapis awal - wajib baca label asli"
    cv2.putText(bar, legend, (10, 22), font, 0.45, (25, 25, 25), 1, cv2.LINE_AA)
    return np.vstack([canvas, bar])
