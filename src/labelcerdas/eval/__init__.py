"""Evaluation metrics, bootstrap CIs, OCR grid, threshold tuning, ablations, and reporting."""

from labelcerdas.eval.allergen_eval import AllergenEvalResult, evaluate_allergens, run_ablations
from labelcerdas.eval.bootstrap import (
    BootstrapCI,
    WilcoxonResult,
    product_bootstrap_ci,
    wilcoxon_signed_rank,
)
from labelcerdas.eval.error_analysis import CAUSE_LABELS, ErrorCase, analyze_errors
from labelcerdas.eval.metrics import (
    BinaryMetrics,
    EvalSummary,
    cer,
    evaluate_predictions,
    normalize_ocr_text,
    prf_from_counts,
    wer,
)
from labelcerdas.eval.ocr_eval import (
    OcrCellResult,
    OcrGridResult,
    evaluate_ocr_cell,
    evaluate_ocr_grid,
)
from labelcerdas.eval.report import SYNTHETIC_BANNER, run_experiments, write_experiment_report
from labelcerdas.eval.tuning import PrPoint, TuningResult, tune_thresholds

__all__ = [
    "AllergenEvalResult",
    "BinaryMetrics",
    "BootstrapCI",
    "CAUSE_LABELS",
    "ErrorCase",
    "EvalSummary",
    "OcrCellResult",
    "OcrGridResult",
    "PrPoint",
    "SYNTHETIC_BANNER",
    "TuningResult",
    "WilcoxonResult",
    "analyze_errors",
    "cer",
    "evaluate_allergens",
    "evaluate_ocr_cell",
    "evaluate_ocr_grid",
    "evaluate_predictions",
    "normalize_ocr_text",
    "prf_from_counts",
    "product_bootstrap_ci",
    "run_ablations",
    "run_experiments",
    "tune_thresholds",
    "wer",
    "wilcoxon_signed_rank",
    "write_experiment_report",
]
