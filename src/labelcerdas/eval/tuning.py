"""Validation-only threshold grid search & Precision-Recall curve (PRD §9.3, FR-EVAL-07)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from labelcerdas.config import MatchConfig
from labelcerdas.data.schema import AnnotationRecord
from labelcerdas.eval.metrics import evaluate_predictions
from labelcerdas.lexicon import Lexicon
from labelcerdas.match.engine import _tier, aggregate, find_evidence
from labelcerdas.models import (
    CategoryResult,
    Evidence,
    MatchType,
    NormalizedText,
    OcrResult,
    Point,
    Statement,
    Tier,
)
from labelcerdas.normalize import Normalizer
from labelcerdas.roi import segment_roi


@dataclass(frozen=True)
class PrPoint:
    t: float
    t_high: float
    ocr_conf_low: float
    precision_inc: float
    recall_inc: float
    f1_inc: float
    f2_inc: float
    precision_strict: float
    recall_strict: float
    f1_strict: float
    review_image_rate: float


@dataclass
class TuningResult:
    best_config: MatchConfig
    best_point: PrPoint
    constraint_satisfied: bool
    recall_target: float
    pr_curve: list[PrPoint]  # best point per t for plotting the P-R curve
    all_points: list[PrPoint]


@dataclass
class _PreparedItem:
    record: AnnotationRecord
    nt: NormalizedText
    confs: list[float]
    boxes: list[list[Point]]
    roi_found: bool


def prepare_cached_items(
    records: Sequence[AnnotationRecord],
    ocr_results: dict[str, OcrResult],
    lexicon: Lexicon,
) -> list[_PreparedItem]:
    """Run ROI + Normalizer once per image so threshold grids never re-run OCR or normalization."""
    norm = Normalizer(lexicon)
    items: list[_PreparedItem] = []
    for rec in records:
        ocr = ocr_results[rec.image_id]
        roi = segment_roi(ocr)
        nt = norm.normalize_lines([ln.text for ln in roi.lines])
        items.append(
            _PreparedItem(
                record=rec,
                nt=nt,
                confs=[ln.conf for ln in roi.lines],
                boxes=[ln.box for ln in roi.lines],
                roi_found=roi.found,
            )
        )
    return items


def _retier_evidences(
    evidences: Sequence[Evidence], cfg: MatchConfig, roi_found: bool
) -> list[Evidence]:
    """Recompute tiers for new (t_high, ocr_conf_low) without re-running fuzzy DP."""
    out: list[Evidence] = []
    for ev in evidences:
        if ev.statement is Statement.FREE_FROM:
            tier = Tier.NOT_FOUND
        else:
            tier = _tier(
                ev.match_type,
                ev.similarity,
                ev.ocr_conf,
                cfg,
                ev.match_type is MatchType.AMBIGUOUS_TERM,
                roi_found,
            )
        out.append(ev.model_copy(update={"tier": tier}))
    return out


def tune_thresholds(
    val_records: Sequence[AnnotationRecord],
    ocr_results: dict[str, OcrResult],
    lexicon: Lexicon,
    base_config: MatchConfig,
    *,
    recall_target: float = 0.95,
    t_values: Sequence[float] | None = None,
    t_high_values: Sequence[float] | None = None,
    ocr_conf_values: Sequence[float] = (0.4, 0.5, 0.6, 0.7, 0.8),
) -> TuningResult:
    """Grid search on validation split ONLY (PRD §9.3). Never pass test records here."""
    if not val_records:
        raise ValueError("Set validasi kosong; tidak dapat melakukan penyetelan ambang.")
    if any(r.split == "test" for r in val_records):
        raise ValueError("PELANGGARAN FR-EVAL-07: record berlabel 'test' dilarang masuk tuning!")

    ts = list(t_values) if t_values is not None else [round(0.60 + 0.02 * i, 2) for i in range(21)]
    t_high_grid = (
        list(t_high_values)
        if t_high_values is not None
        else [round(0.60 + 0.05 * i, 2) for i in range(9)]
    )

    items = prepare_cached_items(val_records, ocr_results, lexicon)
    truths = [set(it.record.allergens_gt) for it in items]
    all_points: list[PrPoint] = []
    pr_by_t: dict[float, PrPoint] = {}

    for t in ts:
        # Run matching ONCE per `t`; sweeping (t_high, ocr_conf_low) only re-tiers evidence.
        cfg_t = base_config.model_copy(update={"t": t})
        base_evs: list[list[Evidence]] = [
            find_evidence(
                it.nt,
                lexicon,
                cfg_t,
                line_confs=it.confs,
                line_boxes=it.boxes,
                roi_found=it.roi_found,
            )
            for it in items
        ]

        high_cands = sorted({t, 1.0, *(h for h in t_high_grid if h >= t)})
        for t_high in high_cands:
            for conf_low in ocr_conf_values:
                cfg = cfg_t.model_copy(update={"t_high": t_high, "ocr_conf_low": conf_low})
                preds: list[list[CategoryResult]] = [
                    aggregate(_retier_evidences(evs, cfg, it.roi_found), lexicon)
                    for it, evs in zip(items, base_evs, strict=True)
                ]
                inc = evaluate_predictions(truths, preds, lexicon.order, mode="inclusive")
                st = evaluate_predictions(truths, preds, lexicon.order, mode="strict")
                pt = PrPoint(
                    t=t,
                    t_high=t_high,
                    ocr_conf_low=conf_low,
                    precision_inc=inc.micro.precision,
                    recall_inc=inc.micro.recall,
                    f1_inc=inc.micro.f1,
                    f2_inc=inc.micro.f2,
                    precision_strict=st.micro.precision,
                    recall_strict=st.micro.recall,
                    f1_strict=st.micro.f1,
                    review_image_rate=inc.review_image_rate,
                )
                all_points.append(pt)
                prev = pr_by_t.get(t)
                if prev is None or (pt.f2_inc, pt.precision_inc, -pt.review_image_rate) > (
                    prev.f2_inc,
                    prev.precision_inc,
                    -prev.review_image_rate,
                ):
                    pr_by_t[t] = pt

    feasible = [p for p in all_points if p.recall_inc >= recall_target - 1e-12]
    if feasible:
        # Maximize Precision subject to Recall (inclusive) >= target;
        # break ties by strict F1 and lower review burden.
        best_pt = max(
            feasible,
            key=lambda p: (p.precision_inc, p.f1_strict, -p.review_image_rate, p.recall_inc),
        )
        satisfied = True
    else:
        # Fallback: maximize F2 (PRD §9.3).
        best_pt = max(
            all_points,
            key=lambda p: (p.f2_inc, p.recall_inc, p.precision_inc, -p.review_image_rate),
        )
        satisfied = False

    best_cfg = base_config.model_copy(
        update={
            "t": best_pt.t,
            "t_high": best_pt.t_high,
            "ocr_conf_low": best_pt.ocr_conf_low,
        }
    )
    return TuningResult(
        best_config=best_cfg,
        best_point=best_pt,
        constraint_satisfied=satisfied,
        recall_target=recall_target,
        pr_curve=[pr_by_t[t] for t in sorted(pr_by_t)],
        all_points=all_points,
    )
