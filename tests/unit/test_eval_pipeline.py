"""End-to-end tests for OCR grid, validation tuning, ablations, error analysis, and reporting."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from labelcerdas.config import MatchConfig
from labelcerdas.constants import DISCLAIMER_TEXT, find_forbidden_claims
from labelcerdas.data.schema import AnnotationRecord
from labelcerdas.data.synth import generate_synthetic_dataset
from labelcerdas.eval.report import SYNTHETIC_BANNER, run_experiments
from labelcerdas.eval.tuning import tune_thresholds
from labelcerdas.lexicon import Lexicon
from labelcerdas.models import OcrLine, OcrResult
from labelcerdas.ocr.cache import OcrCache
from labelcerdas.preprocess import PreprocConfig


class DeterministicFakeOcr:
    """Fake OCR engine keyed by image dimensions/hash so tests run in milliseconds without GPU."""

    def __init__(self, name: str, records: list[AnnotationRecord], noisy: bool = False) -> None:
        self.name = name
        self.model_name = f"{name}-stub"
        self.lib_version = "0.1"
        self._noisy = noisy
        # Index by record order; we cycle deterministically using pixel checksum in run()
        self._by_idx = records
        self._call = 0

    def run(self, image: np.ndarray) -> OcrResult:
        rec = self._by_idx[self._call % len(self._by_idx)]
        self._call += 1
        txt = rec.roi_text_gt
        if self._noisy:
            # Introduce small visual typo + occasional miss so ablations & error analysis trigger
            txt = txt.replace("susu", "sosu").replace("terigu", "terigi")
            if self._call % 4 == 0:
                txt = "Komposisi: gula, garam"
        box = [(10.0, 20.0), (400.0, 20.0), (400.0, 50.0), (10.0, 50.0)]
        return OcrResult(
            engine=self.name,
            model_name=self.model_name,
            lib_version=self.lib_version,
            lines=[OcrLine(text=txt, box=box, conf=0.88 if not self._noisy else 0.72)],
            elapsed_s=0.01,
        )


def test_tuning_rejects_test_split_records(lex: Lexicon, cfg_weighted: MatchConfig) -> None:
    """PRD FR-EVAL-07: threshold tuning MUST only ever see validation records."""
    rec = AnnotationRecord(
        image_id="t1",
        product_id="p1",
        source="synthetic",
        license="synthetic",
        packaging="flexible",
        language=["id"],
        roi_text_gt="Komposisi: susu bubuk",
        allergens_gt={"susu": "contains"},
        split="test",
        annotator="a",
    )
    ocr = {
        "t1": OcrResult(
            engine="stub",
            model_name="stub",
            lib_version="0.1",
            lines=[
                OcrLine(
                    text="Komposisi: susu bubuk", box=[(0, 0), (10, 0), (10, 10), (0, 10)], conf=0.9
                )
            ],
            elapsed_s=0.01,
        )
    }
    with pytest.raises(ValueError, match="FR-EVAL-07"):
        tune_thresholds([rec], ocr, lex, cfg_weighted)


def test_full_experiments_pipeline_on_synthetic_data(tmp_path: Path, lex: Lexicon) -> None:
    syn_dir = tmp_path / "syn"
    recs = generate_synthetic_dataset(syn_dir, n=14, seed=42, val_ratio=0.4)
    val_recs = [r for r in recs if r.split == "val"]
    test_recs = [r for r in recs if r.split == "test"]
    ordered = [*val_recs, *test_recs]

    eng_clean = DeterministicFakeOcr("paddleocr", ordered, noisy=False)
    eng_noisy = DeterministicFakeOcr("easyocr", ordered, noisy=True)

    out_root = tmp_path / "reports"
    cache = OcrCache(tmp_path / "ocr_cache")
    preprocs = [PreprocConfig(name="A_none"), PreprocConfig(name="D_clahe_deglare_deskew")]

    md_path = run_experiments(
        recs,
        syn_dir / "images",
        [eng_clean, eng_noisy],
        preprocs,
        out_root,
        cache=cache,
        lexicon=lex,
        seed=42,
        bootstrap_n=50,
    )

    # Synthetic data MUST be isolated into reports/synthetic/ (FR-SYN-03)
    assert md_path.parent.name == "synthetic"
    md_text = md_path.read_text(encoding="utf-8")
    assert SYNTHETIC_BANNER in md_text
    assert DISCLAIMER_TEXT in md_text
    assert not find_forbidden_claims(md_text)

    for fname in (
        "ocr_grid.csv",
        "ocr_grid.png",
        "tuning_pr_curve.csv",
        "pr_curve.png",
        "tuned_match_config.yaml",
        "allergen_metrics.csv",
        "per_category_metrics.csv",
        "ablations.csv",
        "error_analysis.csv",
        "error_summary.csv",
    ):
        assert (md_path.parent / fname).exists(), f"missing artifact: {fname}"

    abl_df = pd.read_csv(md_path.parent / "ablations.csv")
    assert len(abl_df) == 6  # full + 5 ablations (a..e)
    cat_df = pd.read_csv(md_path.parent / "per_category_metrics.csv")
    assert len(cat_df) == 9
