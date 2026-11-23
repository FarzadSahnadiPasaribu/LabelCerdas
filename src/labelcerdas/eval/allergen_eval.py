"""Allergen evaluation (strict & inclusive + product bootstrap CIs) and 5 ablations (FR-EVAL)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from labelcerdas.config import MatchConfig
from labelcerdas.data.schema import AnnotationRecord
from labelcerdas.eval.bootstrap import BootstrapCI, product_bootstrap_ci
from labelcerdas.eval.metrics import EvalSummary, evaluate_predictions
from labelcerdas.lexicon import Lexicon
from labelcerdas.match.engine import aggregate, find_evidence
from labelcerdas.models import CategoryResult, OcrResult
from labelcerdas.normalize import Normalizer
from labelcerdas.roi import segment_roi


@dataclass
class AllergenEvalResult:
    label: str
    strict: EvalSummary
    inclusive: EvalSummary
    strict_p_ci: BootstrapCI
    strict_r_ci: BootstrapCI
    strict_f1_ci: BootstrapCI
    inclusive_p_ci: BootstrapCI
    inclusive_r_ci: BootstrapCI
    inclusive_f1_ci: BootstrapCI
    predictions: dict[str, list[CategoryResult]]


def predict_from_ocr(
    records: Sequence[AnnotationRecord],
    ocr_results: dict[str, OcrResult],
    lexicon: Lexicon,
    match_config: MatchConfig,
) -> dict[str, list[CategoryResult]]:
    norm = Normalizer(lexicon)
    preds: dict[str, list[CategoryResult]] = {}
    for rec in records:
        roi = segment_roi(ocr_results[rec.image_id])
        nt = norm.normalize_lines([ln.text for ln in roi.lines])
        evs = find_evidence(
            nt,
            lexicon,
            match_config,
            line_confs=[ln.conf for ln in roi.lines],
            line_boxes=[ln.box for ln in roi.lines],
            roi_found=roi.found,
        )
        preds[rec.image_id] = aggregate(evs, lexicon)
    return preds


def evaluate_allergens(
    records: Sequence[AnnotationRecord],
    ocr_results: dict[str, OcrResult],
    lexicon: Lexicon,
    match_config: MatchConfig,
    *,
    label: str = "full",
    bootstrap_n: int = 1000,
    seed: int = 42,
) -> AllergenEvalResult:
    """Evaluate frozen `match_config` on cached OCR outputs with product-level bootstrap CIs."""
    preds_map = predict_from_ocr(records, ocr_results, lexicon, match_config)
    pairs = [(set(r.allergens_gt), preds_map[r.image_id]) for r in records]
    pids = [r.product_id for r in records]

    truths = [p[0] for p in pairs]
    preds = [p[1] for p in pairs]
    strict = evaluate_predictions(truths, preds, lexicon.order, mode="strict")
    inclusive = evaluate_predictions(truths, preds, lexicon.order, mode="inclusive")

    def _boot(mode: str, field: str) -> BootstrapCI:
        def fn(sample: Sequence[tuple[set[str], list[CategoryResult]]]) -> float:
            s = evaluate_predictions(
                [x[0] for x in sample], [x[1] for x in sample], lexicon.order, mode=mode
            )
            return float(getattr(s.micro, field))

        return product_bootstrap_ci(pairs, pids, fn, n_resamples=bootstrap_n, seed=seed)

    return AllergenEvalResult(
        label=label,
        strict=strict,
        inclusive=inclusive,
        strict_p_ci=_boot("strict", "precision"),
        strict_r_ci=_boot("strict", "recall"),
        strict_f1_ci=_boot("strict", "f1"),
        inclusive_p_ci=_boot("inclusive", "precision"),
        inclusive_r_ci=_boot("inclusive", "recall"),
        inclusive_f1_ci=_boot("inclusive", "f1"),
        predictions=preds_map,
    )


def run_ablations(
    records: Sequence[AnnotationRecord],
    best_ocr: dict[str, OcrResult],
    raw_a_ocr: dict[str, OcrResult] | None,
    lexicon: Lexicon,
    base_config: MatchConfig,
    *,
    bootstrap_n: int = 500,
    seed: int = 42,
) -> list[AllergenEvalResult]:
    """Run all 5 ablations required by FR-EVAL-05."""
    variants: list[tuple[str, dict[str, OcrResult], MatchConfig]] = [
        ("full_system", best_ocr, base_config),
        ("a_exact_only", best_ocr, base_config.model_copy(update={"fuzzy": False})),
        ("b_plain_levenshtein", best_ocr, base_config.model_copy(update={"distance": "plain"})),
        ("c_no_statement", best_ocr, base_config.model_copy(update={"use_statement": False})),
        ("d_no_exclusions", best_ocr, base_config.model_copy(update={"use_exclusions": False})),
    ]
    if raw_a_ocr is not None:
        variants.append(("e_no_preproc_A", raw_a_ocr, base_config))

    return [
        evaluate_allergens(
            records, ocr_map, lexicon, cfg, label=name, bootstrap_n=bootstrap_n, seed=seed
        )
        for name, ocr_map, cfg in variants
    ]
