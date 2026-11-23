"""UI unit tests and Streamlit AppTest suite (PRD FR-APP-01..07 AC)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from labelcerdas.constants import DISCLAIMER_TEXT, find_forbidden_claims
from labelcerdas.models import CategoryResult, OcrLine, OcrResult, Tier
from labelcerdas.ocr import OcrUnavailableError
from labelcerdas.ui_helpers import (
    DEMO_SAMPLES,
    evidence_table_rows,
    render_demo_sample_png,
    run_ui_analysis,
    sort_categories_for_profile,
)

APP_PATH = Path(__file__).resolve().parents[2] / "app" / "main.py"


class _StubEngine:
    name = "stub"
    model_name = "stub-latin"
    lib_version = "0.1"

    def __init__(self, lines: list[str]) -> None:
        self._lines = lines

    def run(self, image: np.ndarray) -> OcrResult:
        ocr_lines = [
            OcrLine(
                text=txt,
                box=[
                    (20.0, 20.0 + i * 40),
                    (700.0, 20.0 + i * 40),
                    (700.0, 50.0 + i * 40),
                    (20.0, 50.0 + i * 40),
                ],
                conf=0.95,
            )
            for i, txt in enumerate(self._lines)
        ]
        return OcrResult(
            engine=self.name,
            model_name=self.model_name,
            lib_version=self.lib_version,
            lines=ocr_lines,
            elapsed_s=0.01,
        )


def test_demo_samples_render_valid_png_in_memory() -> None:
    for name in DEMO_SAMPLES:
        raw = render_demo_sample_png(name)
        assert raw.startswith(b"\x89PNG\r\n\x1a\n")
    with pytest.raises(ValueError, match="tidak dikenal"):
        render_demo_sample_png("tidak ada")


def test_sort_categories_for_profile_prioritizes_selected() -> None:
    cats = [
        CategoryResult(category="susu", display="Susu", tier=Tier.NOT_FOUND),
        CategoryResult(category="gluten", display="Gluten", tier=Tier.DETECTED),
        CategoryResult(category="telur", display="Telur", tier=Tier.REVIEW),
    ]
    ordered = sort_categories_for_profile(cats, ["susu"])
    assert ordered[0][0].category == "susu" and ordered[0][1] is True
    assert [c.category for c, _ in ordered[1:]] == ["gluten", "telur"]
    assert all(not p for _, p in ordered[1:])


def test_run_ui_analysis_maps_errors_to_friendly_indonesian() -> None:
    eng = _StubEngine(["Komposisi: susu"])
    bad = run_ui_analysis(
        b"corrupt", engine=eng, preproc_name="A_none", threshold_t=0.80, distance_mode="weighted"
    )
    assert bad.result is None and bad.error_message and "gambar" in bad.error_message.lower()

    class _Boom:
        name = "boom"
        model_name = "boom"
        lib_version = "0"

        def run(self, image: np.ndarray) -> OcrResult:
            raise OcrUnavailableError("Model tidak tersedia secara offline.")

    sample = render_demo_sample_png(next(iter(DEMO_SAMPLES)))
    err = run_ui_analysis(
        sample, engine=_Boom(), preproc_name="A_none", threshold_t=0.80, distance_mode="weighted"
    )
    assert err.result is None and err.error_message == "Model tidak tersedia secara offline."


def test_evidence_table_rows_populated() -> None:
    sample = render_demo_sample_png(next(iter(DEMO_SAMPLES)))
    first_lines = next(iter(DEMO_SAMPLES.values()))
    outcome = run_ui_analysis(
        sample,
        engine=_StubEngine(first_lines),
        preproc_name="A_none",
        threshold_t=0.80,
        distance_mode="weighted",
    )
    assert outcome.error_message is None and outcome.result is not None
    rows = evidence_table_rows(outcome.result)
    assert len(rows) >= 3
    assert {"Kategori", "Tingkat", "Pernyataan", "Kemiripan"} <= set(rows[0])


def test_streamlit_apptest_demo_flow_and_disclaimer(monkeypatch: pytest.MonkeyPatch) -> None:
    """PRD FR-APP AC: load app, process sample image, verify disclaimer & safety strings."""
    st.cache_resource.clear()
    first_lines = next(iter(DEMO_SAMPLES.values()))
    monkeypatch.setattr(
        "labelcerdas.ui_helpers.build_engine", lambda _name: _StubEngine(first_lines)
    )

    at = AppTest.from_file(str(APP_PATH), default_timeout=20)
    at.run()
    assert not at.exception

    # Disclaimer appears twice (top + bottom)
    md_texts = [m.value for m in at.markdown]
    assert sum(DISCLAIMER_TEXT in t for t in md_texts) >= 2

    # Pick user allergen profile (session_state only)
    at.multiselect[0].select("susu").run()
    assert not at.exception

    # Switch to built-in demo sample and run analysis
    source_radio = next(r for r in at.radio if "Sumber Gambar" in r.label)
    source_radio.set_value("Contoh Demo Bawaan").run()
    at.button[0].click().run()
    assert not at.exception

    rendered_md = "\n".join(m.value for m in at.markdown)
    assert "PROFIL ANDA" in rendered_md
    assert "[!] TERDETEKSI" in rendered_md
    assert "[?] PERLU DICEK" in rendered_md
    assert len(at.dataframe) >= 1
    assert DISCLAIMER_TEXT in rendered_md

    # FR-OUT-04: scan all rendered text blocks for forbidden safety claims
    all_rendered = [
        *(m.value for m in at.markdown),
        *(i.value for i in at.info),
        *(w.value for w in at.warning),
        *(e.value for e in at.error),
    ]
    for txt in all_rendered:
        assert not find_forbidden_claims(txt), f"Forbidden safety claim in UI: {txt!r}"


def test_streamlit_apptest_friendly_error_without_traceback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    st.cache_resource.clear()

    def _fail(_name: str) -> object:
        raise OcrUnavailableError("Mesin OCR uji tidak tersedia.")

    monkeypatch.setattr("labelcerdas.ui_helpers.build_engine", _fail)

    at = AppTest.from_file(str(APP_PATH), default_timeout=20)
    at.run()
    source_radio = next(r for r in at.radio if "Sumber Gambar" in r.label)
    source_radio.set_value("Contoh Demo Bawaan").run()
    at.button[0].click().run()

    assert not at.exception
    assert any("tidak tersedia" in e.value for e in at.error)
