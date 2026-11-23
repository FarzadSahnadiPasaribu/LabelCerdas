"""Automated safety string scanner (PRD §3.2 S1-S3, FR-OUT-03, FR-OUT-04)."""

from __future__ import annotations

import ast
from pathlib import Path

import numpy as np
import pytest

from labelcerdas.analyze import Analyzer
from labelcerdas.constants import (
    DISCLAIMER_TEXT,
    EMPTY_TEXT_WARNING,
    LOW_OCR_CONF_WARNING,
    NO_ALLERGEN_MESSAGE,
    ROI_NOT_FOUND_WARNING,
    STATEMENT_LABELS,
    TIER_LABELS,
    find_forbidden_claims,
)
from labelcerdas.lexicon import Lexicon
from labelcerdas.models import OcrLine, OcrResult
from labelcerdas.preprocess import PreprocConfig

SRC_DIR = Path(__file__).resolve().parents[2] / "src" / "labelcerdas"
APP_DIR = Path(__file__).resolve().parents[2] / "app"

EXPECTED_VERBATIM_DISCLAIMER = (
    "LabelCerdas hanyalah alat bantu penapis awal, bukan jaminan produk bebas alergen. "
    "Sistem dapat keliru akibat derau visual, teks terpotong, kesalahan baca OCR, atau "
    "istilah yang belum ada di kamus, dan tidak dapat mendeteksi risiko kontaminasi silang "
    "yang tidak tertulis di label. Pengguna dengan alergi serius wajib membaca label asli "
    "dan berkonsultasi dengan tenaga medis."
)


def test_disclaimer_is_verbatim_prd_fr_out_03() -> None:
    assert DISCLAIMER_TEXT == EXPECTED_VERBATIM_DISCLAIMER


@pytest.mark.parametrize(
    "bad_text",
    [
        "Produk ini aman dikonsumsi.",
        "Hasil pemindaian: bebas alergen.",
        "Produk tidak mengandung alergen.",
    ],
)
def test_scanner_catches_forbidden_claims(bad_text: str) -> None:
    assert find_forbidden_claims(bad_text), f"should flag: {bad_text!r}"


def test_approved_disclaimers_and_constants_pass_scanner() -> None:
    all_constants = [
        DISCLAIMER_TEXT,
        NO_ALLERGEN_MESSAGE,
        EMPTY_TEXT_WARNING,
        ROI_NOT_FOUND_WARNING,
        LOW_OCR_CONF_WARNING,
        *TIER_LABELS.values(),
        *STATEMENT_LABELS.values(),
    ]
    for s in all_constants:
        assert not find_forbidden_claims(s), f"forbidden phrase in constant: {s!r}"


def test_all_source_string_literals_free_of_safety_claims() -> None:
    """Scan Python string literals in src/labelcerdas and app/ (FR-OUT-04)."""
    skip_files = {
        "constants.py"
    }  # constants.py itself holds the regex patterns and is tested above
    for root in (SRC_DIR, APP_DIR):
        for py_file in root.rglob("*.py"):
            if py_file.name in skip_files:
                continue
            tree = ast.parse(py_file.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Constant) and isinstance(node.value, str):
                    hits = find_forbidden_claims(node.value)
                    assert not hits, (
                        f"{py_file.name}:{node.lineno} has forbidden {hits}: {node.value!r}"
                    )


def test_analyzer_outputs_never_contain_forbidden_claims(lex: Lexicon) -> None:
    class Fake:
        name = "fake"
        model_name = "fake"
        lib_version = "0.1"

        def __init__(self, texts: list[str]) -> None:
            self._texts = texts

        def run(self, image: np.ndarray) -> OcrResult:
            box = [(0.0, 0.0), (100.0, 0.0), (100.0, 20.0), (0.0, 20.0)]
            return OcrResult(
                engine=self.name,
                model_name=self.model_name,
                lib_version=self.lib_version,
                lines=[OcrLine(text=t, box=box, conf=0.9) for t in self._texts],
                elapsed_s=0.001,
            )

    img = np.full((100, 200, 3), 120, dtype=np.uint8)
    for sample in [[], ["Komposisi: air, gula"], ["Komposisi: susu bubuk, ins 223"]]:
        res = Analyzer(
            Fake(sample), lexicon=lex, preproc_config=PreprocConfig(name="A_none")
        ).analyze(img)
        assert res.disclaimer == DISCLAIMER_TEXT
        for text in [*res.warnings, res.disclaimer, *(c.display for c in res.categories)]:
            assert not find_forbidden_claims(text), f"forbidden in output: {text!r}"
