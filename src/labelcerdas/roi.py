"""Reading-order reconstruction and keyword-based ROI segmentation (FR-ROI-01..04)."""

from __future__ import annotations

import re
import statistics
from collections.abc import Sequence
from dataclasses import dataclass

from labelcerdas.models import OcrLine, OcrResult, Roi

_START_RE = re.compile(
    r"\b(?:komposisi|daftar\s+bahan|bahan(?:\s*-\s*bahan)?|ingredients?)\b",
    re.IGNORECASE,
)

_STOP_RE = re.compile(
    r"\b(?:informasi\s+nilai\s+gizi|nutrition\s+(?:facts|information)|"
    r"diproduksi\s+oleh|produced\s+by|didistribusikan(?:\s+oleh)?|"
    r"net(?:to)?|exp(?:ired|iry)?|kedaluwarsa|baik\s+digunakan|"
    r"simpan|storage|bpom|md\s*\d+|ml\s*\d+)\b",
    re.IGNORECASE,
)

_ALLERGEN_RE = re.compile(
    r"\b(?:dapat\s+mengandung|mungkin\s+mengandung|bisa\s+mengandung|"
    r"mengandung|may\s+contain|contains|alergen|allergen)\b",
    re.IGNORECASE,
)

_ALLERGEN_HEADER_RE = re.compile(
    r"^\s*(?:informasi\s+alergen|peringatan\s+alerg[ie]n?|alergen|allergen(?:\s+information)?)\s*:?\s*$",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class _BoxInfo:
    line: OcrLine
    x0: float
    y0: float
    x1: float
    y1: float

    @property
    def cy(self) -> float:
        return 0.5 * (self.y0 + self.y1)

    @property
    def h(self) -> float:
        return max(1.0, self.y1 - self.y0)


def _box_info(line: OcrLine) -> _BoxInfo:
    xs = [p[0] for p in line.box]
    ys = [p[1] for p in line.box]
    return _BoxInfo(line, min(xs), min(ys), max(xs), max(ys))


def _group_rows(boxes: Sequence[_BoxInfo]) -> list[list[_BoxInfo]]:
    if not boxes:
        return []
    med_h = statistics.median(b.h for b in boxes)
    ordered = sorted(boxes, key=lambda b: (b.cy, b.x0))
    rows: list[list[_BoxInfo]] = []
    row_cys: list[float] = []
    for b in ordered:
        tol = max(0.5 * med_h, 0.55 * b.h)
        if rows and abs(b.cy - row_cys[-1]) <= tol:
            rows[-1].append(b)
            row_cys[-1] = sum(x.cy for x in rows[-1]) / len(rows[-1])
        else:
            rows.append([b])
            row_cys.append(b.cy)
    for row in rows:
        row.sort(key=lambda b: b.x0)
    return rows


def _find_two_column_split(boxes: Sequence[_BoxInfo]) -> float | None:
    """Detect a clean vertical gutter separating two stacked text columns."""
    if len(boxes) < 4:
        return None
    min_x = min(b.x0 for b in boxes)
    max_x = max(b.x1 for b in boxes)
    span = max_x - min_x
    if span <= 0:
        return None
    med_h = statistics.median(b.h for b in boxes)
    # Candidate gutters are gaps between consecutive right-edges and left-edges in the middle band.
    x_edges = sorted({b.x1 for b in boxes} | {b.x0 for b in boxes})
    best_split: float | None = None
    best_gap = 0.0
    for i in range(len(x_edges) - 1):
        mid = 0.5 * (x_edges[i] + x_edges[i + 1])
        rel = (mid - min_x) / span
        if not (0.25 <= rel <= 0.75):
            continue
        left = [b for b in boxes if b.x1 <= mid]
        right = [b for b in boxes if b.x0 >= mid]
        if len(left) < 2 or len(right) < 2:
            continue
        # Require at least 2 distinct rows on each side and vertical overlap between the columns.
        left_rows = _group_rows(left)
        right_rows = _group_rows(right)
        if len(left_rows) < 2 or len(right_rows) < 2:
            continue
        ly0, ly1 = min(b.y0 for b in left), max(b.y1 for b in left)
        ry0, ry1 = min(b.y0 for b in right), max(b.y1 for b in right)
        overlap = min(ly1, ry1) - max(ly0, ry0)
        if overlap < med_h:
            continue
        # Reject gutters that slice through a box inside the columns' vertical band.
        band_y0, band_y1 = min(ly0, ry0), max(ly1, ry1)
        if any(b.x0 < mid < b.x1 and b.y1 > band_y0 and b.y0 < band_y1 for b in boxes):
            continue
        gap = min(b.x0 for b in right) - max(b.x1 for b in left)
        if gap >= 1.2 * med_h and gap > best_gap:
            best_gap = gap
            best_split = mid
    return best_split


def order_reading(lines: Sequence[OcrLine]) -> list[OcrLine]:
    """Reconstruct natural reading order: left->right, top->bottom, handling simple 2-column."""
    if len(lines) <= 1:
        return list(lines)
    boxes = [_box_info(ln) for ln in lines]
    split = _find_two_column_split(boxes)
    if split is None:
        return [b.line for row in _group_rows(boxes) for b in row]

    left = [b for b in boxes if b.x1 <= split]
    right = [b for b in boxes if b.x0 >= split]
    crossing = [b for b in boxes if b.x0 < split < b.x1]
    col_y0 = min(min(b.y0 for b in left), min(b.y0 for b in right))
    headers = [b for b in crossing if b.cy < col_y0]
    footers = [b for b in crossing if b.cy >= col_y0]

    ordered: list[_BoxInfo] = []
    for section in (headers, left, right, footers):
        for row in _group_rows(section):
            ordered.extend(row)
    return [b.line for b in ordered]


def segment_roi(ocr: OcrResult | Sequence[OcrLine]) -> Roi:
    """Extract ingredient + allergen-statement lines from ordered OCR output (FR-ROI-02..04)."""
    raw_lines = ocr.lines if isinstance(ocr, OcrResult) else list(ocr)
    ordered = order_reading(raw_lines)
    if not ordered:
        return Roi(lines=[], found=False, anchors_hit=[], stop_hit=None)

    selected: set[int] = set()
    anchors_hit: list[str] = []
    stop_hit: str | None = None
    in_roi = False

    def _record_anchor(text: str) -> None:
        low = text.lower()
        if low not in anchors_hit:
            anchors_hit.append(low)

    for idx, ln in enumerate(ordered):
        txt = ln.text.strip()
        start_m = _START_RE.search(txt)
        stop_m = _STOP_RE.search(txt)
        allergen_m = _ALLERGEN_RE.search(txt)

        if start_m:
            in_roi = True
            _record_anchor(start_m.group(0))
            selected.add(idx)
            # If the same line also has a stop cue after the ingredients, close for next line.
            if stop_m and stop_m.start() > start_m.end():
                in_roi = False
                stop_hit = stop_hit or stop_m.group(0).lower()
            continue

        if allergen_m:
            _record_anchor(allergen_m.group(0))
            selected.add(idx)
            # Standalone allergen header ("Informasi Alergen:") pulls the next non-stop line.
            if _ALLERGEN_HEADER_RE.match(txt) and idx + 1 < len(ordered):
                nxt = ordered[idx + 1].text.strip()
                if not _STOP_RE.search(nxt):
                    selected.add(idx + 1)
            continue

        if stop_m:
            if in_roi:
                in_roi = False
                stop_hit = stop_hit or stop_m.group(0).lower()
            continue

        if in_roi:
            selected.add(idx)

    if not selected:
        # FR-ROI-04: fallback to all lines (favour Recall over Precision).
        return Roi(lines=ordered, found=False, anchors_hit=[], stop_hit=stop_hit)

    roi_lines = [ordered[i] for i in sorted(selected)]
    return Roi(lines=roi_lines, found=True, anchors_hit=anchors_hit, stop_hit=stop_hit)
