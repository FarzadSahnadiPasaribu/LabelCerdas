"""Accessible highlight rendering on label images (FR-OUT-02)."""

from __future__ import annotations

import cv2
import numpy as np

from labelcerdas.models import AnalysisResult, Evidence, Point, Statement, Tier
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

_TIER_RANK = {Tier.NOT_FOUND: 0, Tier.REVIEW: 1, Tier.DETECTED: 2}


def format_box_label(evidences: list[Evidence]) -> str:
    """Combine all allergens sharing one OCR box so none are hidden by overdraw."""
    groups: dict[tuple[Tier, Statement], list[str]] = {}
    for ev in evidences:
        key = (ev.tier, ev.statement)
        cats = groups.setdefault(key, [])
        if ev.category not in cats:
            cats.append(ev.category)
    ordered_keys = sorted(groups, key=lambda k: (-_TIER_RANK[k[0]], k[1].value))
    parts: list[str] = []
    for tier, stmt in ordered_keys:
        prefix = _TIER_PREFIX[tier]
        if stmt is Statement.MAY_CONTAIN:
            prefix = f"{prefix} (JEJAK)"
        parts.append(f"{prefix}: {', '.join(groups[(tier, stmt)])}")
    return " | ".join(parts)


def draw_highlights(image: np.ndarray, result: AnalysisResult) -> np.ndarray:
    """Return a copy of `image` with polygon highlights + icon/text labels + legend bar."""
    canvas = to_bgr(image).copy()
    overlay = canvas.copy()
    h, w = canvas.shape[:2]

    # Group active evidences by OCR box so multiple allergens on one line never occlude each other.
    by_box: dict[tuple[Point, ...], list[Evidence]] = {}
    for cat in result.categories:
        for ev in cat.evidences:
            if ev.tier not in (Tier.DETECTED, Tier.REVIEW):
                continue
            for box in ev.boxes:
                by_box.setdefault(tuple(box), []).append(ev)

    labels_to_draw: list[tuple[int, int, str, tuple[int, int, int]]] = []
    for box_key, evs in by_box.items():
        top_tier = max((e.tier for e in evs), key=lambda t: _TIER_RANK[t])
        color = _TIER_COLOR[top_tier]
        thickness = 3 if top_tier is Tier.DETECTED else 2
        pts = np.round(np.asarray(box_key, dtype=np.float32)).astype(np.int32).reshape(-1, 1, 2)
        cv2.fillPoly(overlay, [pts], color)
        cv2.polylines(canvas, [pts], True, color, thickness, cv2.LINE_AA)
        x0 = int(np.clip(pts[:, 0, 0].min(), 2, max(2, w - 10)))
        y0 = int(np.clip(pts[:, 0, 1].min(), 22, max(22, h - 4)))
        labels_to_draw.append((x0, y0, format_box_label(evs), color))

    if by_box:
        cv2.addWeighted(overlay, 0.18, canvas, 0.82, 0.0, canvas)

    font = cv2.FONT_HERSHEY_SIMPLEX
    scale = max(0.45, min(0.70, w / 1200.0))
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

    # Accessible footer legend bar (text + icon markers, no safety claims).
    bar_h = 34
    bar = np.full((bar_h, w, 3), 245, dtype=np.uint8)
    legend = "[!] TERDETEKSI   |   [?] PERLU DICEK   |   Penapis awal - wajib baca label asli"
    cv2.putText(bar, legend, (10, 22), font, 0.45, (25, 25, 25), 1, cv2.LINE_AA)
    return np.vstack([canvas, bar])
