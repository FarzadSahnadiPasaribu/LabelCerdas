"""UI unit tests and Streamlit AppTest suite for /pindai scanner & theme tokens."""

from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

import numpy as np
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from app.ui.components import SVG_NOT_FOUND  # noqa: E402
from app.ui.theme import (  # noqa: E402
    DARK_TOKENS,
    LIGHT_TOKENS,
    audited_contrast_pairs,
    build_css,
    contrast_ratio,
    is_green_hue,
)

from labelcerdas.constants import (  # noqa: E402
    DISCLAIMER_TEXT,
    NO_ALLERGEN_MESSAGE,
    find_forbidden_claims,
)
from labelcerdas.models import CategoryResult, OcrLine, OcrResult, Tier  # noqa: E402
from labelcerdas.ocr import OcrUnavailableError  # noqa: E402
from labelcerdas.ui_helpers import (  # noqa: E402
    DEMO_SAMPLES,
    evidence_table_rows,
    render_demo_sample_png,
    run_ui_analysis,
    sort_categories_for_profile,
)

APP_DIR = REPO_ROOT / "app"
APP_PATH = APP_DIR / "main.py"
CONFIG_TOML_PATH = REPO_ROOT / ".streamlit" / "config.toml"

# Word-boundary regex per Prompt §0.3: forbids 'aman', 'keamanan', 'bebas alergen',
# and 'tidak mengandung alergen' while allowing normal words such as 'halaman'.
_FORBIDDEN_WORD_RE = re.compile(
    r"\b(?:aman|keamanan)\b|\bbebas\s+alergen\b|\btidak\s+mengandung\s+alergen\b",
    re.IGNORECASE,
)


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


def _scrub_approved_disclaimers(text: str) -> str:
    low = text.lower()
    low = low.replace(DISCLAIMER_TEXT.lower(), " ")
    low = low.replace(NO_ALLERGEN_MESSAGE.lower(), " ")
    low = low.replace("bukan jaminan produk bebas alergen", " ")
    return low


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


def test_ui_strings_contain_no_forbidden_words() -> None:
    """Word-boundary check across all Python string literals in app/."""
    for py_file in APP_DIR.rglob("*.py"):
        tree = ast.parse(py_file.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                scrubbed = _scrub_approved_disclaimers(node.value)
                hits = _FORBIDDEN_WORD_RE.findall(scrubbed)
                assert not hits, (
                    f"{py_file.name}:{node.lineno} contains forbidden word {hits} in {node.value!r}"
                )


def test_not_found_status_never_uses_green_or_checkmarks() -> None:
    for token_name in ("not_found_fg", "not_found_wash"):
        assert not is_green_hue(LIGHT_TOKENS[token_name]), f"{token_name} must not be green"
    assert not is_green_hue(DARK_TOKENS["not_found_fg"])
    for check_sym in ("✓", "✔", "☑", "✅", "polyline"):
        assert check_sym not in SVG_NOT_FOUND.lower()


def test_all_wcag_contrast_pairs_meet_thresholds() -> None:
    for desc, fg, bg, req in audited_contrast_pairs():
        ratio = contrast_ratio(fg, bg)
        assert ratio >= req, f"Contrast fail ({ratio:.2f}:1 < {req}:1) for {desc}: {fg} on {bg}"


def test_fonts_are_self_hosted_with_zero_external_cdn() -> None:
    cfg_txt = CONFIG_TOML_PATH.read_text(encoding="utf-8")
    css_txt = build_css()
    for banned_cdn in ("googleapis", "gstatic", "jsdelivr", "unpkg", "cloudflare"):
        assert banned_cdn not in cfg_txt.lower()
        assert banned_cdn not in css_txt.lower()
    for rel_url in re.findall(r'url\s*=\s*"app/static/([^"]+)"', cfg_txt):
        assert (APP_DIR / "static" / rel_url).is_file(), f"Missing self-hosted font: {rel_url}"


def test_streamlit_apptest_demo_flow_and_disclaimer(monkeypatch: pytest.MonkeyPatch) -> None:
    """Load /pindai scanner via multipage router, process sample image, verify disclaimer."""
    st.cache_resource.clear()
    first_lines = next(iter(DEMO_SAMPLES.values()))
    monkeypatch.setattr(
        "labelcerdas.ui_helpers.build_engine", lambda _name: _StubEngine(first_lines)
    )

    at = AppTest.from_file(str(APP_PATH), default_timeout=20)
    at.run()
    at.switch_page("pages/pindai.py").run()
    assert not at.exception

    # Disclaimer appears twice (top strip + footer)
    md_texts = [m.value for m in at.markdown]
    assert sum(DISCLAIMER_TEXT in t for t in md_texts) >= 2

    # Pick user allergen profile (session_state only)
    at.multiselect[0].select("susu").run()
    assert not at.exception

    # Switch to built-in demo sample and run analysis
    source_radio = next(r for r in at.radio if "Sumber Gambar" in r.label)
    source_radio.set_value("Contoh Demo Bawaan").run()
    scan_btn = next(b for b in at.button if "Pindai Label" in b.label)
    scan_btn.click().run()
    assert not at.exception

    rendered_md = "\n".join(m.value for m in at.markdown)
    assert "Profil Anda" in rendered_md
    assert "Terdeteksi" in rendered_md
    assert "Perlu dicek" in rendered_md
    assert "Rincian Bukti Pencocokan" in rendered_md
    assert len(at.download_button) == 1
    assert DISCLAIMER_TEXT in rendered_md

    all_rendered = [
        *(m.value for m in at.markdown),
        *(i.value for i in at.info),
        *(w.value for w in at.warning),
        *(e.value for e in at.error),
    ]
    for txt in all_rendered:
        assert not find_forbidden_claims(txt), f"Forbidden safety claim in UI: {txt!r}"
        scrubbed = _scrub_approved_disclaimers(txt)
        assert not _FORBIDDEN_WORD_RE.search(scrubbed), f"Forbidden word in UI: {txt!r}"


def test_streamlit_apptest_friendly_error_without_traceback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    st.cache_resource.clear()

    def _fail(_name: str) -> object:
        raise OcrUnavailableError("Mesin OCR uji tidak tersedia.")

    monkeypatch.setattr("labelcerdas.ui_helpers.build_engine", _fail)

    at = AppTest.from_file(str(APP_PATH), default_timeout=20)
    at.run()
    at.switch_page("pages/pindai.py").run()
    source_radio = next(r for r in at.radio if "Sumber Gambar" in r.label)
    source_radio.set_value("Contoh Demo Bawaan").run()
    scan_btn = next(b for b in at.button if "Pindai Label" in b.label)
    scan_btn.click().run()

    assert not at.exception
    assert any("tidak tersedia" in e.value for e in at.error)
