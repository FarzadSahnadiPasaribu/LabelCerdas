"""Core OCR (CER/WER) and allergen classification metrics (FR-EVAL-01, 03, 04)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from rapidfuzz.distance import Levenshtein

from labelcerdas.models import CategoryResult, Tier


def normalize_ocr_text(text: str) -> str:
    """Collapse whitespace and lowercase for consistent ROI CER/WER comparison."""
    return " ".join(text.lower().split())


def cer(reference: str, hypothesis: str) -> float:
    """Character Error Rate = (S + D + I) / N using Levenshtein distance (FR-EVAL-01)."""
    if not reference:
        return 0.0 if not hypothesis else 1.0
    return float(Levenshtein.distance(reference, hypothesis)) / len(reference)


def wer(reference: str, hypothesis: str) -> float:
    """Word Error Rate = (S + D + I) / N on whitespace tokens (FR-EVAL-01)."""
    ref_w = reference.split()
    hyp_w = hypothesis.split()
    if not ref_w:
        return 0.0 if not hyp_w else 1.0
    return float(Levenshtein.distance(ref_w, hyp_w)) / len(ref_w)


@dataclass(frozen=True)
class BinaryMetrics:
    tp: int
    fp: int
    fn: int
    tn: int
    n_pos: int
    precision: float
    recall: float
    f1: float
    f2: float


@dataclass(frozen=True)
class EvalSummary:
    mode: str  # "strict" | "inclusive"
    micro: BinaryMetrics
    macro_precision: float
    macro_recall: float
    macro_f1: float
    macro_f2: float
    per_category: dict[str, BinaryMetrics]
    review_image_rate: float
    mean_review_per_image: float
    n_images: int


def prf_from_counts(tp: int, fp: int, fn: int, tn: int = 0) -> BinaryMetrics:
    prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2.0 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
    f2 = (5.0 * prec * rec / (4.0 * prec + rec)) if (4.0 * prec + rec) > 0 else 0.0
    return BinaryMetrics(
        tp=tp,
        fp=fp,
        fn=fn,
        tn=tn,
        n_pos=tp + fn,
        precision=prec,
        recall=rec,
        f1=f1,
        f2=f2,
    )


def _is_positive(tier: Tier, mode: str) -> bool:
    if mode == "strict":
        return tier is Tier.DETECTED
    if mode == "inclusive":
        return tier in (Tier.DETECTED, Tier.REVIEW)
    raise ValueError(f"Mode evaluasi tidak dikenal: {mode}")


def evaluate_predictions(
    truths: Sequence[set[str]],
    predictions: Sequence[Sequence[CategoryResult]],
    categories: Sequence[str],
    *,
    mode: str = "inclusive",
) -> EvalSummary:
    """Compute micro, macro, per-category P/R/F1/F2 and review burden (FR-EVAL-03, 04)."""
    if len(truths) != len(predictions):
        raise ValueError("Jumlah ground truth dan prediksi tidak sama.")

    per_cat_counts: dict[str, list[int]] = {c: [0, 0, 0, 0] for c in categories}
    images_with_review = 0
    total_review_items = 0

    for gt_set, pred_cats in zip(truths, predictions, strict=True):
        by_cat = {c.category: c.tier for c in pred_cats}
        rev_count = sum(1 for c in categories if by_cat.get(c, Tier.NOT_FOUND) is Tier.REVIEW)
        if rev_count > 0:
            images_with_review += 1
        total_review_items += rev_count

        for cat in categories:
            gt_pos = cat in gt_set
            pred_pos = _is_positive(by_cat.get(cat, Tier.NOT_FOUND), mode)
            cnt = per_cat_counts[cat]
            if gt_pos and pred_pos:
                cnt[0] += 1  # tp
            elif not gt_pos and pred_pos:
                cnt[1] += 1  # fp
            elif gt_pos and not pred_pos:
                cnt[2] += 1  # fn
            else:
                cnt[3] += 1  # tn

    per_category = {c: prf_from_counts(*per_cat_counts[c]) for c in categories}
    tot_tp = sum(m.tp for m in per_category.values())
    tot_fp = sum(m.fp for m in per_category.values())
    tot_fn = sum(m.fn for m in per_category.values())
    tot_tn = sum(m.tn for m in per_category.values())
    micro = prf_from_counts(tot_tp, tot_fp, tot_fn, tot_tn)

    active = [m for m in per_category.values() if m.n_pos > 0]
    if active:
        macro_p = sum(m.precision for m in active) / len(active)
        macro_r = sum(m.recall for m in active) / len(active)
        macro_f1 = sum(m.f1 for m in active) / len(active)
        macro_f2 = sum(m.f2 for m in active) / len(active)
    else:
        macro_p = macro_r = macro_f1 = macro_f2 = 0.0

    n_imgs = len(truths)
    return EvalSummary(
        mode=mode,
        micro=micro,
        macro_precision=macro_p,
        macro_recall=macro_r,
        macro_f1=macro_f1,
        macro_f2=macro_f2,
        per_category=per_category,
        review_image_rate=(images_with_review / n_imgs) if n_imgs else 0.0,
        mean_review_per_image=(total_review_items / n_imgs) if n_imgs else 0.0,
        n_images=n_imgs,
    )
