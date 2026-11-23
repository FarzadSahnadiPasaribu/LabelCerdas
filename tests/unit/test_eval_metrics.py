"""Hand-calculated unit tests for CER/WER (cross-checked vs jiwer), P/R/F1, and bootstrap."""

from __future__ import annotations

import jiwer
import pytest

from labelcerdas.eval.bootstrap import product_bootstrap_ci, wilcoxon_signed_rank
from labelcerdas.eval.metrics import cer, evaluate_predictions, prf_from_counts, wer
from labelcerdas.models import CategoryResult, Tier


@pytest.mark.parametrize(
    ("ref", "hyp"),
    [
        ("komposisi tepung terigu gula susu bubuk", "komposisi tepung terigu gula susu bubuk"),
        ("susu bubuk", "sosu bubuk"),
        ("tepung terigu, gula, garam", "tepung terigi gula garam"),
        ("dapat mengandung kacang tanah", "dapat mengandung kacang"),
        ("wheat flour sugar milk powder", "wheat flour sugar"),
        ("natrium metabisulfit ins 223", "natrium metabisulflt ins 228"),
        ("a b c d", "x y"),
    ],
)
def test_cer_and_wer_match_jiwer_exactly(ref: str, hyp: str) -> None:
    """PRD FR-EVAL-01: cross-verify our rapidfuzz CER/WER implementation against jiwer."""
    assert cer(ref, hyp) == pytest.approx(jiwer.cer(ref, hyp), abs=1e-9)
    assert wer(ref, hyp) == pytest.approx(jiwer.wer(ref, hyp), abs=1e-9)


def test_cer_and_wer_hand_values_and_empty_edges() -> None:
    assert cer("abcd", "abxd") == pytest.approx(0.25)  # 1 sub / 4 chars
    assert wer("satu dua tiga empat", "satu dua lima") == pytest.approx(0.5)  # 1 sub + 1 del / 4
    assert cer("", "") == 0.0
    assert cer("", "abc") == 1.0
    assert wer("", "") == 0.0
    assert wer("", "abc") == 1.0


def test_prf_hand_calculated() -> None:
    # TP=3, FP=1, FN=2 -> P=0.75, R=0.60, F1=2*0.75*0.6/1.35 = 2/3, F2=5*0.45/(3+0.6)=2.25/3.6=0.625
    m = prf_from_counts(tp=3, fp=1, fn=2, tn=4)
    assert m.n_pos == 5
    assert m.precision == pytest.approx(0.75)
    assert m.recall == pytest.approx(0.60)
    assert m.f1 == pytest.approx(2.0 / 3.0)
    assert m.f2 == pytest.approx(0.625)


def _cat(name: str, tier: Tier) -> CategoryResult:
    return CategoryResult(category=name, display=name, tier=tier)


def test_strict_vs_inclusive_and_review_burden() -> None:
    cats = ["susu", "gluten", "telur"]
    truths = [{"susu", "gluten"}, {"telur"}]
    preds = [
        # img 1: susu=DETECTED (TP), gluten=REVIEW (FN strict, TP inclusive), telur=NOT_FOUND (TN)
        [_cat("susu", Tier.DETECTED), _cat("gluten", Tier.REVIEW), _cat("telur", Tier.NOT_FOUND)],
        # img 2: susu=REVIEW (TN strict, FP inclusive), gluten=NOT_FOUND (TN), telur=DETECTED (TP)
        [_cat("susu", Tier.REVIEW), _cat("gluten", Tier.NOT_FOUND), _cat("telur", Tier.DETECTED)],
    ]
    strict = evaluate_predictions(truths, preds, cats, mode="strict")
    inc = evaluate_predictions(truths, preds, cats, mode="inclusive")

    # Strict: TP=2 (susu@1, telur@2), FP=0, FN=1 (gluten@1) -> P=1.0, R=2/3
    assert strict.micro.tp == 2 and strict.micro.fp == 0 and strict.micro.fn == 1
    assert strict.micro.precision == pytest.approx(1.0)
    assert strict.micro.recall == pytest.approx(2.0 / 3.0)

    # Inclusive: TP=3, FP=1 (susu@2), FN=0 -> P=3/4, R=1.0
    assert inc.micro.tp == 3 and inc.micro.fp == 1 and inc.micro.fn == 0
    assert inc.micro.precision == pytest.approx(0.75)
    assert inc.micro.recall == pytest.approx(1.0)

    # Review burden: both images have 1 REVIEW item -> rate=1.0, mean=1.0
    assert inc.review_image_rate == pytest.approx(1.0)
    assert inc.mean_review_per_image == pytest.approx(1.0)


def test_product_bootstrap_ci_deterministic_and_bounded() -> None:
    vals = [0.0, 0.0, 0.2, 0.2, 0.4, 0.4, 0.1, 0.3, 0.5, 0.1]
    pids = ["p1", "p1", "p2", "p2", "p3", "p3", "p4", "p5", "p6", "p7"]
    ci1 = product_bootstrap_ci(vals, pids, lambda xs: sum(xs) / len(xs), n_resamples=300, seed=42)
    ci2 = product_bootstrap_ci(vals, pids, lambda xs: sum(xs) / len(xs), n_resamples=300, seed=42)
    assert ci1 == ci2
    assert ci1.n_products == 7
    assert ci1.ci_low <= ci1.estimate <= ci1.ci_high


def test_wilcoxon_signed_rank() -> None:
    same = wilcoxon_signed_rank([0.1, 0.2, 0.3], [0.1, 0.2, 0.3])
    assert same.p_value == 1.0 and same.n_nonzero == 0
    a = [0.30, 0.35, 0.28, 0.40, 0.32, 0.36, 0.29, 0.33, 0.38, 0.31]
    b = [0.05, 0.08, 0.04, 0.10, 0.06, 0.09, 0.05, 0.07, 0.08, 0.06]
    diff = wilcoxon_signed_rank(a, b)
    assert diff.n_nonzero == 10
    assert diff.p_value < 0.01
    assert diff.median_diff > 0.2
