"""Error analysis exporter for all FN and FP cases (FR-EVAL-08)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import cv2

from labelcerdas.config import QualityConfig
from labelcerdas.data.schema import AnnotationRecord, find_image_path
from labelcerdas.eval.metrics import cer, normalize_ocr_text
from labelcerdas.io import estimate_quality, load_image
from labelcerdas.models import CategoryResult, MatchType, OcrResult, Tier
from labelcerdas.roi import segment_roi

CAUSE_LABELS = (
    "glare",
    "cropped_text",
    "ocr_error",
    "roi_miss",
    "oov_term",
    "ambiguous_term",
    "fuzzy_collision",
    "annotation_error",
)


@dataclass(frozen=True)
class ErrorCase:
    image_id: str
    product_id: str
    category: str
    error_type: str  # "FN" | "FP"
    mode: str  # "strict" | "inclusive"
    predicted_tier: str
    gt_presence: str
    cause: str
    cer: float
    roi_found: bool
    matched_terms: str
    roi_text_gt: str
    roi_text_ocr: str
    crop_path: str


def _infer_cause(
    *,
    error_type: str,
    record: AnnotationRecord,
    cat_res: CategoryResult,
    roi_found: bool,
    roi_cer: float,
    saturated_fraction: float,
    quality_cfg: QualityConfig,
) -> str:
    """Assign an initial heuristic cause label from the 8 PRD FR-EVAL-08 categories."""
    if error_type == "FP":
        ev_types = {e.match_type for e in cat_res.evidences if e.tier is not Tier.NOT_FOUND}
        if MatchType.AMBIGUOUS_TERM in ev_types:
            return "ambiguous_term"
        if MatchType.FUZZY in ev_types or MatchType.FUZZY_WEIGHTED in ev_types:
            return "fuzzy_collision"
        if roi_cer > 0.25:
            return "ocr_error"
        return "annotation_error"

    # False Negative heuristics
    if "cropped" in record.conditions:
        return "cropped_text"
    if "glare" in record.conditions or saturated_fraction > quality_cfg.saturated_max:
        return "glare"
    if not roi_found:
        return "roi_miss"
    if roi_cer > 0.20:
        return "ocr_error"
    return "oov_term"


def analyze_errors(
    records: Sequence[AnnotationRecord],
    ocr_results: dict[str, OcrResult],
    predictions: dict[str, list[CategoryResult]],
    images_dir: str | Path,
    *,
    crops_dir: str | Path | None = None,
    mode: str = "inclusive",
    quality_cfg: QualityConfig | None = None,
) -> tuple[list[ErrorCase], dict[str, int]]:
    """Collect all FN/FP cases, tag causes, count per cause, and save cropped thumbnails."""
    qcfg = quality_cfg or QualityConfig()
    crop_root = Path(crops_dir) if crops_dir else None
    if crop_root:
        crop_root.mkdir(parents=True, exist_ok=True)

    errors: list[ErrorCase] = []
    counts: dict[str, int] = {label: 0 for label in CAUSE_LABELS}

    for rec in records:
        ocr = ocr_results[rec.image_id]
        roi = segment_roi(ocr)
        hyp_text = " ".join(ln.text for ln in roi.lines)
        img_cer = cer(normalize_ocr_text(rec.roi_text_gt), normalize_ocr_text(hyp_text))
        pred_map = {c.category: c for c in predictions[rec.image_id]}

        img_path = find_image_path(rec, images_dir)
        sat_frac = 0.0
        img_arr = None
        if img_path is not None:
            img_arr = load_image(img_path)
            sat_frac = estimate_quality(img_arr, qcfg).saturated_fraction

        saved_crop = ""
        for cat, cat_res in pred_map.items():
            gt_pos = cat in rec.allergens_gt
            pred_pos = (
                cat_res.tier is Tier.DETECTED
                if mode == "strict"
                else cat_res.tier in (Tier.DETECTED, Tier.REVIEW)
            )
            if gt_pos == pred_pos:
                continue

            err_type = "FN" if gt_pos else "FP"
            cause = _infer_cause(
                error_type=err_type,
                record=rec,
                cat_res=cat_res,
                roi_found=roi.found,
                roi_cer=img_cer,
                saturated_fraction=sat_frac,
                quality_cfg=qcfg,
            )
            counts[cause] = counts.get(cause, 0) + 1

            if crop_root is not None and img_arr is not None and not saved_crop:
                crop_file = crop_root / f"{rec.image_id}_{err_type}_{cat}.jpg"
                # Crop around ROI bounding boxes if present, else save resized thumbnail.
                if roi.lines:
                    xs = [p[0] for ln in roi.lines for p in ln.box]
                    ys = [p[1] for ln in roi.lines for p in ln.box]
                    h, w = img_arr.shape[:2]
                    x0 = max(0, int(min(xs)) - 12)
                    y0 = max(0, int(min(ys)) - 12)
                    x1 = min(w, int(max(xs)) + 12)
                    y1 = min(h, int(max(ys)) + 12)
                    crop = img_arr[y0:y1, x0:x1] if (x1 > x0 and y1 > y0) else img_arr
                else:
                    crop = img_arr
                cv2.imwrite(str(crop_file), crop, [int(cv2.IMWRITE_JPEG_QUALITY), 85])
                saved_crop = str(crop_file)

            terms = "; ".join(
                f"{e.matched_text}->{e.lexicon_term}({e.match_type.value},{e.similarity:.2f})"
                for e in cat_res.evidences
            )
            errors.append(
                ErrorCase(
                    image_id=rec.image_id,
                    product_id=rec.product_id,
                    category=cat,
                    error_type=err_type,
                    mode=mode,
                    predicted_tier=cat_res.tier.value,
                    gt_presence=rec.allergens_gt.get(cat, "none"),
                    cause=cause,
                    cer=round(img_cer, 4),
                    roi_found=roi.found,
                    matched_terms=terms,
                    roi_text_gt=rec.roi_text_gt,
                    roi_text_ocr=hyp_text,
                    crop_path=saved_crop,
                )
            )

    return errors, counts
