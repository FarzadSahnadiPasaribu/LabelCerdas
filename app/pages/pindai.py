"""Allergen label scanner page (`/pindai`) — behavior preserved from single-page app."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import streamlit as st

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from app.ui.components import (  # noqa: E402
    render_evidence_list,
    render_footer_disclaimer,
    render_highlighted_image_panel,
    render_masthead,
    render_photo_tips,
    render_quality_banner,
    render_scanning_banner,
    render_status_ribbon,
    render_technical_and_export,
    render_top_disclaimer_strip,
)
from app.ui.theme import build_css  # noqa: E402
from labelcerdas.config import AppConfig, load_app_config  # noqa: E402
from labelcerdas.lexicon import Lexicon  # noqa: E402
from labelcerdas.models import AnalysisResult  # noqa: E402
from labelcerdas.ocr import OcrEngine, OcrUnavailableError  # noqa: E402
from labelcerdas.ui_helpers import (  # noqa: E402
    DEMO_SAMPLES,
    PREPROC_OPTIONS,
    build_engine,
    render_demo_sample_png,
    run_ui_analysis,
)

SOURCE_OPTIONS: tuple[str, ...] = (
    "Unggah Gambar",
    "Ambil Foto (Kamera)",
    "Contoh Demo Bawaan",
)


@st.cache_resource
def _cached_lexicon() -> Lexicon:
    return Lexicon.load()


@st.cache_resource
def _cached_engine(engine_name: str) -> OcrEngine:
    return build_engine(engine_name)


def _render_sidebar(cfg: AppConfig) -> tuple[str, str, float, str]:
    with st.sidebar:
        st.subheader("Pengaturan Pemeriksaan")
        st.caption("Konfigurasi eksperimen OCR dan pencocokan kata.")
        engine_choice = st.selectbox(
            "Mesin OCR",
            options=["paddle", "easyocr"],
            index=0 if cfg.engine in ("paddle", "paddleocr") else 1,
        )
        default_pre_idx = (
            PREPROC_OPTIONS.index(cfg.preproc) if cfg.preproc in PREPROC_OPTIONS else 3
        )
        preproc_choice = st.selectbox(
            "Pra-pengolahan Citra",
            options=list(PREPROC_OPTIONS),
            index=default_pre_idx,
        )
        threshold_t = st.slider(
            "Ambang Kemiripan Fuzzy (t)",
            min_value=0.60,
            max_value=1.00,
            value=float(cfg.match.t),
            step=0.02,
        )
        distance_mode = st.radio(
            "Mode Jarak Karakter",
            options=["weighted", "plain"],
            format_func=lambda m: (
                "Berbobot kebingungan OCR" if m == "weighted" else "Levenshtein polos"
            ),
            index=0 if cfg.match.distance == "weighted" else 1,
        )
    return engine_choice, preproc_choice, threshold_t, distance_mode


def _render_results_layout(
    result: AnalysisResult, vis_bgr: np.ndarray | None, profile: list[str]
) -> None:
    render_quality_banner(result)
    with st.container(key="lc_results_split"):
        col_img, col_res = st.columns([0.95, 1.25], gap="large")
        with col_img:
            render_highlighted_image_panel(result, vis_bgr)
        with col_res:
            render_status_ribbon(result, profile)
            render_evidence_list(result)
            render_technical_and_export(result)


def run_scanner_page() -> None:
    st.html(build_css())
    app_cfg = load_app_config()
    lex = _cached_lexicon()

    st.html(
        '<nav class="lc-back-nav" style="padding-top:2.75rem" aria-label="Navigasi kembali">'
        '<a class="lc-back-home" href="/">Kembali ke beranda</a>'
        "</nav>"
    )

    render_top_disclaimer_strip()
    render_masthead()

    engine_choice, preproc_choice, threshold_t, distance_mode = _render_sidebar(app_cfg)

    with st.container(border=True, key="lc_input_panel"):
        if "allergen_profile" not in st.session_state:
            st.session_state["allergen_profile"] = []

        selected_profile: list[str] = st.multiselect(
            "Profil Alergen Anda (opsional — menaruh pilihan Anda di urutan teratas sesi ini)",
            options=lex.order,
            format_func=lambda c: lex.display[c],
            placeholder="Pilih alergen yang perlu dipantau...",
            key="allergen_profile",
        )

        input_mode = st.radio(
            "Pilih Sumber Gambar Label",
            options=list(SOURCE_OPTIONS),
            horizontal=True,
        )

        render_photo_tips()

        image_bytes: bytes | None = None
        if input_mode == "Unggah Gambar":
            uploaded = st.file_uploader(
                "Unggah foto bagian komposisi & keterangan alergen (JPG, PNG, WebP — maks. 15 MB)",
                type=["jpg", "jpeg", "png", "webp"],
            )
            if uploaded is not None:
                image_bytes = uploaded.getvalue()
        elif input_mode == "Ambil Foto (Kamera)":
            cam = st.camera_input("Arahkan kamera tegak lurus ke daftar komposisi pada kemasan")
            if cam is not None:
                image_bytes = cam.getvalue()
        else:
            sample_name = st.selectbox("Pilih contoh label bawaan", options=list(DEMO_SAMPLES))
            image_bytes = render_demo_sample_png(sample_name)
            st.image(
                image_bytes,
                caption="Pratinjau contoh label bawaan",
                width="stretch",
            )

        run_clicked = st.button("Pindai Label Sekarang", type="primary", width="stretch")

    scan_slot = st.empty()
    if run_clicked:
        if not image_bytes:
            st.warning(
                "Silakan unggah foto kemasan, ambil gambar lewat kamera, "
                "atau pilih contoh bawaan terlebih dahulu."
            )
        else:
            with scan_slot.container():
                render_scanning_banner()
            try:
                engine = _cached_engine(engine_choice)
            except (OcrUnavailableError, ValueError) as exc:
                scan_slot.empty()
                st.error(str(exc))
            except Exception:
                scan_slot.empty()
                st.error(
                    "Mesin OCR belum dapat dimuat. Pastikan paket OCR sudah terpasang "
                    "atau pilih mesin lain pada panel pengaturan di sebelah kiri."
                )
            else:
                outcome = run_ui_analysis(
                    image_bytes,
                    engine=engine,
                    preproc_name=preproc_choice,
                    threshold_t=threshold_t,
                    distance_mode=distance_mode,
                    lexicon=lex,
                )
                scan_slot.empty()
                if outcome.error_message:
                    st.error(outcome.error_message)
                elif outcome.result is not None:
                    st.session_state["last_result"] = outcome.result
                    st.session_state["last_vis_bgr"] = outcome.vis_bgr

    last_result = st.session_state.get("last_result")
    if isinstance(last_result, AnalysisResult):
        vis_arr = st.session_state.get("last_vis_bgr")
        _render_results_layout(
            last_result,
            vis_arr if isinstance(vis_arr, np.ndarray) else None,
            selected_profile,
        )

    render_footer_disclaimer()


run_scanner_page()
