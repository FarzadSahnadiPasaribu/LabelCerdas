"""Interactive allergen label scanner page (`/pindai` — Step I3: A1-A8, A10, A11).

Zero modifications to `src/labelcerdas/*`; zero user image or OCR persistence to disk.
"""

from __future__ import annotations

import sys
from pathlib import Path

import cv2
import numpy as np
import streamlit as st

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from app.ui.components import (  # noqa: E402
    render_copy_summary_strip,
    render_evidence_and_technical,
    render_footer_disclaimer,
    render_masthead,
    render_photo_guide_expander,
    render_precheck_meters,
    render_quality_banner,
    render_scanning_skeleton,
    render_shared_header,
    render_stepper,
    render_top_disclaimer_strip,
)
from app.ui.landing.build_data import CATEGORY_SHORT_LABELS  # noqa: E402
from app.ui.pipeline_runner import (  # noqa: E402
    CAUTION_MODES,
    StageTimings,
    build_caution_match_config,
    run_instant_precheck,
    run_timed_analysis,
    sanitize_profile_param,
)
from app.ui.samples import GALLERY_SAMPLES, render_gallery_sample_png  # noqa: E402
from app.ui.theme import build_css  # noqa: E402
from app.ui.viewer import render_interactive_results_viewer  # noqa: E402
from labelcerdas.config import AppConfig, load_app_config  # noqa: E402
from labelcerdas.lexicon import Lexicon  # noqa: E402
from labelcerdas.models import AnalysisResult, OcrResult, Tier  # noqa: E402
from labelcerdas.ocr import OcrEngine, OcrUnavailableError  # noqa: E402
from labelcerdas.ui_helpers import PREPROC_OPTIONS, build_engine  # noqa: E402

SOURCE_OPTIONS: tuple[str, ...] = (
    "Unggah Gambar",
    "Ambil Foto (Kamera)",
)


@st.cache_resource
def _cached_lexicon() -> Lexicon:
    return Lexicon.load()


@st.cache_resource
def _cached_engine(engine_name: str) -> OcrEngine:
    return build_engine(engine_name)


def _init_session_and_query_params(lex: Lexicon) -> None:
    if "ocr_mem_cache" not in st.session_state:
        st.session_state["ocr_mem_cache"] = {}
    if "step" not in st.session_state:
        st.session_state["step"] = "foto"
    if "caution_mode" not in st.session_state:
        st.session_state["caution_mode"] = "standar"

    if "query_initialized" not in st.session_state:
        st.session_state["query_initialized"] = True
        raw_alergen = st.query_params.get("alergen", "")
        parsed_prof = sanitize_profile_param(str(raw_alergen), lex.order)
        st.session_state["allergen_profile"] = parsed_prof

        raw_contoh = str(st.query_params.get("contoh", "")).strip()
        if raw_contoh in {"1", "2", "3", "4"}:
            spec = next((s for s in GALLERY_SAMPLES if s.id == raw_contoh), GALLERY_SAMPLES[0])
            st.session_state["raw_image_bytes"] = render_gallery_sample_png(spec.id)
            st.session_state["raw_image_label"] = f"{spec.title} (contoh fiktif)"
            st.session_state["step"] = "periksa"
    elif "allergen_profile" not in st.session_state:
        st.session_state["allergen_profile"] = []


def _reset_to_step_foto(*, show_toast: bool = False) -> None:
    for key in (
        "raw_image_bytes",
        "raw_image_sig",
        "raw_image_label",
        "last_result",
        "std_result",
        "last_vis_bgr",
        "last_timings",
        "pending_scan",
    ):
        st.session_state.pop(key, None)
    st.session_state["ocr_mem_cache"] = {}
    st.session_state["uploader_nonce"] = int(st.session_state.get("uploader_nonce", 0)) + 1
    st.session_state["step"] = "foto"
    if show_toast:
        st.toast("Siap memindai label baru.")


def _render_researcher_expander(cfg: AppConfig) -> tuple[bool, str, str, float, str]:
    with st.expander("Mode peneliti (konfigurasi eksperimen — khusus pengujian)", expanded=False):
        st.markdown(
            '<div class="lc-researcher-warn" role="note">'
            "<strong>Peringatan Mode Peneliti:</strong> Menaikkan ambang kemiripan di atas "
            "nilai standar (0,80) dapat menyebabkan istilah alergen terlewat. Pengaturan ini "
            "hanya disediakan untuk eksperimen akademis, bukan penggunaan harian."
            "</div>",
            unsafe_allow_html=True,
        )
        enabled = st.checkbox(
            "Aktifkan konfigurasi peneliti kustom",
            value=False,
            key="researcher_enabled",
        )
        col_a, col_b = st.columns(2)
        with col_a:
            engine_choice = st.selectbox(
                "Mesin OCR",
                options=["paddle", "easyocr"],
                index=0 if cfg.engine in ("paddle", "paddleocr") else 1,
                disabled=not enabled,
            )
            default_pre = (
                PREPROC_OPTIONS.index(cfg.preproc) if cfg.preproc in PREPROC_OPTIONS else 3
            )
            preproc_choice = st.selectbox(
                "Pra-pengolahan Citra",
                options=list(PREPROC_OPTIONS),
                index=default_pre,
                disabled=not enabled,
            )
        with col_b:
            threshold_t = st.slider(
                "Ambang Kemiripan Fuzzy (t)",
                min_value=0.60,
                max_value=1.00,
                value=float(cfg.match.t),
                step=0.02,
                disabled=not enabled,
            )
            distance_mode = st.radio(
                "Mode Jarak Karakter",
                options=["weighted", "plain"],
                format_func=lambda m: (
                    "Berbobot kebingungan OCR" if m == "weighted" else "Levenshtein polos"
                ),
                index=0 if cfg.match.distance == "weighted" else 1,
                disabled=not enabled,
                horizontal=True,
            )
    if not enabled:
        default_eng = "paddle" if cfg.engine in ("paddle", "paddleocr") else "easyocr"
        default_pre_name = (
            cfg.preproc if cfg.preproc in PREPROC_OPTIONS else "D_clahe_deglare_deskew"
        )
        return False, default_eng, default_pre_name, float(cfg.match.t), cfg.match.distance
    return True, engine_choice, preproc_choice, float(threshold_t), distance_mode


def _render_step_foto() -> None:
    with st.container(border=True, key="lc_input_panel"):
        input_mode = st.radio(
            "Pilih Sumber Gambar Label",
            options=list(SOURCE_OPTIONS),
            horizontal=True,
        )
        render_photo_guide_expander()

        nonce = int(st.session_state.get("uploader_nonce", 0))
        chosen_bytes: bytes | None = None
        chosen_label = "Foto kemasan Anda"

        if input_mode == "Unggah Gambar":
            uploaded = st.file_uploader(
                "Unggah foto bagian komposisi & keterangan alergen (JPG, PNG, WebP — maks. 15 MB)",
                type=["jpg", "jpeg", "png", "webp"],
                key=f"lc_uploader_{nonce}",
            )
            if uploaded is not None:
                chosen_bytes = uploaded.getvalue()
                chosen_label = uploaded.name
        else:
            cam = st.camera_input(
                "Arahkan kamera tegak lurus ke daftar komposisi pada kemasan",
                key=f"lc_camera_{nonce}",
            )
            if cam is not None:
                chosen_bytes = cam.getvalue()
                chosen_label = "Foto kamera"

        if chosen_bytes is not None:
            sig = (len(chosen_bytes), chosen_bytes[:32])
            if st.session_state.get("raw_image_sig") != sig:
                st.session_state["raw_image_sig"] = sig
                st.session_state["raw_image_bytes"] = chosen_bytes
                st.session_state["raw_image_label"] = chosen_label
                st.session_state["step"] = "periksa"
                st.rerun()

    st.markdown(
        '<h2 class="lc-disp" style="font-size:1.5rem;margin:1.5rem 0 0.35rem 0">'
        "Belum punya kemasan di tangan? Coba galeri contoh</h2>"
        '<p style="margin:0 0 0.9rem 0;color:var(--lc-ink-muted);font-size:0.95rem">'
        "Keempat label sintetis di bawah dibuat untuk memperagakan kondisi pemotretan nyata. "
        "Satu klik langsung menjalankan pemindaian.</p>",
        unsafe_allow_html=True,
    )

    cols = st.columns(2, gap="medium")
    for idx, spec in enumerate(GALLERY_SAMPLES):
        with cols[idx % 2]:
            with st.container(border=True, key=f"lc_gal_card_{spec.id}"):
                png_bytes = render_gallery_sample_png(spec.id)
                st.markdown(
                    f'<span class="lc-sample-badge">{spec.badge} · Contoh fiktif</span>'
                    f'<p class="lc-sample-title">{spec.title}</p>'
                    f'<p class="lc-sample-desc">{spec.demonstrates}</p>',
                    unsafe_allow_html=True,
                )
                st.image(
                    png_bytes,
                    alt=f"Pratinjau contoh fiktif {spec.title}",
                    width="stretch",
                )
                if st.button(
                    f"Pindai contoh: {spec.title}",
                    key=f"lc_gal_btn_{spec.id}",
                    type="secondary",
                    width="stretch",
                ):
                    st.session_state["raw_image_bytes"] = png_bytes
                    st.session_state["raw_image_label"] = f"{spec.title} (contoh fiktif)"
                    st.session_state["pending_scan"] = True
                    st.session_state["step"] = "hasil"
                    st.rerun()


@st.fragment
def _render_step_periksa_fragment() -> None:
    raw_bytes = st.session_state.get("raw_image_bytes")
    if not isinstance(raw_bytes, bytes):
        _reset_to_step_foto()
        st.rerun()
        return

    report = run_instant_precheck(raw_bytes)
    if report.error_message:
        st.error(f"{report.error_message} Silakan pilih berkas gambar lain (JPG, PNG, atau WebP).")
        if st.button("Pilih gambar lain", type="secondary"):
            _reset_to_step_foto()
            st.rerun()
        return

    col_img, col_chk = st.columns([0.95, 1.05], gap="large")
    with col_img:
        if report.preview_bgr is not None:
            rgb = cv2.cvtColor(report.preview_bgr, cv2.COLOR_BGR2RGB)
            label_caption = str(st.session_state.get("raw_image_label", "Pratinjau foto"))
            st.image(rgb, caption=label_caption, width="stretch")
    with col_chk:
        render_precheck_meters(report)
        has_warn = not (report.sharpness_ok and report.light_ok and report.glare_ok)
        cta_label = "Pindai tetap" if has_warn else "Pindai label sekarang"

        btn_col1, btn_col2 = st.columns(2)
        with btn_col1:
            if st.button(cta_label, key="lc_confirm_scan", type="primary", width="stretch"):
                st.session_state["pending_scan"] = True
                st.session_state["step"] = "hasil"
                st.rerun()
        with btn_col2:
            if st.button(
                "Foto ulang / Ganti", key="lc_retake_btn", type="secondary", width="stretch"
            ):
                _reset_to_step_foto()
                st.rerun()


def _execute_visible_scan(
    image_bytes: bytes,
    *,
    lex: Lexicon,
    engine_choice: str,
    preproc_choice: str,
    researcher_enabled: bool,
    researcher_t: float,
    researcher_distance: str,
) -> None:
    skeleton_slot = st.empty()
    with skeleton_slot.container():
        render_scanning_skeleton(image_bytes)

    with st.status("Menyiapkan pemeriksaan label…", expanded=True) as status_box:
        status_box.write("1. Merapikan citra & memeriksa ketajaman…")
        try:
            engine = _cached_engine(engine_choice)
        except (OcrUnavailableError, ValueError) as exc:
            skeleton_slot.empty()
            status_box.update(label="Pemeriksaan terhenti", state="error", expanded=True)
            st.error(
                f"{exc} Langkah berikutnya: pastikan model OCR lokal sudah terpasang atau "
                f"periksa pengaturan lingkungan."
            )
            return
        except Exception:
            skeleton_slot.empty()
            status_box.update(label="Pemeriksaan terhenti", state="error", expanded=True)
            st.error(
                "Mesin OCR belum dapat dimuat di perangkat ini. Pastikan dependensi OCR "
                "sudah terpasang lalu coba pindai ulang."
            )
            return

        mem_store: dict[str, OcrResult] = st.session_state.setdefault("ocr_mem_cache", {})
        caution_mode = str(st.session_state.get("caution_mode", "standar"))
        std_cfg = build_caution_match_config(
            "standar",
            researcher_enabled=researcher_enabled,
            researcher_t=researcher_t,
            researcher_distance=researcher_distance,
        )
        active_cfg = build_caution_match_config(
            caution_mode,
            researcher_enabled=researcher_enabled,
            researcher_t=researcher_t,
            researcher_distance=researcher_distance,
        )

        def _before_ocr() -> None:
            status_box.update(label="Membaca teks pada label…", state="running")
            status_box.write("2. Membaca teks pada label…")

        def _after_ocr() -> None:
            status_box.update(label="Mencocokkan dengan kamus…", state="running")
            status_box.write("3. Mencari bagian komposisi & mencocokkan dengan kamus…")

        outcome = run_timed_analysis(
            image_bytes,
            engine=engine,
            preproc_name=preproc_choice,
            match_cfg=active_cfg,
            lexicon=lex,
            mem_cache_store=mem_store,
            on_before_ocr=_before_ocr,
            on_after_ocr=_after_ocr,
        )
        skeleton_slot.empty()

        if outcome.error_message or outcome.result is None:
            status_box.update(label="Gagal memproses citra", state="error", expanded=True)
            st.error(
                f"{outcome.error_message or 'Gambar tidak dapat diproses.'} "
                f"Langkah berikutnya: unggah foto JPG/PNG/WebP yang jelas "
                f"atau pilih salah satu contoh di galeri."
            )
            return

        # Also compute baseline 'standar' result from RAM cache (0 ms OCR) for caution delta
        std_outcome = run_timed_analysis(
            image_bytes,
            engine=engine,
            preproc_name=preproc_choice,
            match_cfg=std_cfg,
            lexicon=lex,
            mem_cache_store=mem_store,
        )

        t = outcome.timings
        status_box.write(
            f"Durasi tahap — merapikan citra: {t.preproc_s:.2f} dtk · "
            f"membaca teks OCR: {t.ocr_s:.2f} dtk · "
            f"komposisi & kamus: {t.match_s:.2f} dtk."
        )
        status_box.update(
            label=f"Pemindaian selesai dalam {outcome.result.elapsed_s:.2f} dtk",
            state="complete",
            expanded=False,
        )

        st.session_state["last_result"] = outcome.result
        st.session_state["std_result"] = std_outcome.result or outcome.result
        st.session_state["last_vis_bgr"] = outcome.vis_bgr
        st.session_state["last_timings"] = outcome.timings


@st.fragment
def _render_results_fragment(
    *,
    lex: Lexicon,
    profile: list[str],
    engine_choice: str,
    preproc_choice: str,
    researcher_enabled: bool,
    researcher_t: float,
    researcher_distance: str,
) -> None:
    raw_bytes = st.session_state.get("raw_image_bytes")
    base_result = st.session_state.get("last_result")
    std_result = st.session_state.get("std_result")
    vis_bgr = st.session_state.get("last_vis_bgr")
    timings = st.session_state.get("last_timings")

    if not isinstance(base_result, AnalysisResult):
        return

    ctrl_col, delta_col = st.columns([1.05, 0.95], gap="medium")
    with ctrl_col:
        chosen_mode = st.segmented_control(
            "Tingkat kehati-hatian pencocokan",
            options=list(CAUTION_MODES.keys()),
            default=str(st.session_state.get("caution_mode", "standar")),
            format_func=lambda k: CAUTION_MODES.get(k, k),
            disabled=researcher_enabled,
            key="lc_caution_seg",
        )
    effective_mode = chosen_mode or "standar"

    active_result = base_result
    if (
        not researcher_enabled
        and effective_mode != st.session_state.get("caution_mode")
        and isinstance(raw_bytes, bytes)
    ):
        st.session_state["caution_mode"] = effective_mode
        mem_store: dict[str, OcrResult] = st.session_state.setdefault("ocr_mem_cache", {})
        try:
            eng = _cached_engine(engine_choice)
            rematch = run_timed_analysis(
                raw_bytes,
                engine=eng,
                preproc_name=preproc_choice,
                match_cfg=build_caution_match_config(effective_mode),
                lexicon=lex,
                mem_cache_store=mem_store,
            )
            if rematch.result is not None:
                active_result = rematch.result
                st.session_state["last_result"] = active_result
        except Exception:
            pass

    with delta_col:
        if researcher_enabled:
            st.caption(f"Mode peneliti aktif (t = {researcher_t:.2f}, mode {researcher_distance}).")
        elif effective_mode == "hati_hati" and isinstance(std_result, AnalysisResult):
            std_flagged = sum(
                1 for c in std_result.categories if c.tier in (Tier.DETECTED, Tier.REVIEW)
            )
            cur_flagged = sum(
                1 for c in active_result.categories if c.tier in (Tier.DETECTED, Tier.REVIEW)
            )
            diff = max(0, cur_flagged - std_flagged)
            if diff > 0:
                st.info(f"Mode Lebih hati-hati: {diff} kelompok tambahan ditandai Perlu dicek.")
            else:
                st.caption(
                    "Mode Lebih hati-hati aktif (ambang dilonggarkan 0,05): "
                    "tidak ada kelompok tambahan pada teks ini."
                )

    render_quality_banner(active_result)
    render_interactive_results_viewer(
        active_result,
        vis_bgr if isinstance(vis_bgr, np.ndarray) else None,
        profile,
    )

    act_c1, act_c2, act_c3 = st.columns([1.15, 1.0, 0.95], gap="small")
    with act_c1:
        render_copy_summary_strip(active_result)
    with act_c2:
        st.download_button(
            label="Unduh Laporan Hasil (JSON)",
            data=active_result.model_dump_json(indent=2),
            file_name="hasil_labelcerdas.json",
            mime="application/json",
            width="stretch",
        )
    with act_c3:
        if st.button(
            "Pindai label lain",
            key="lc_scan_another",
            type="secondary",
            width="stretch",
        ):
            _reset_to_step_foto(show_toast=True)
            st.rerun()

    render_evidence_and_technical(
        active_result, timings if isinstance(timings, StageTimings) else None
    )


def run_scanner_page() -> None:
    st.html(build_css())
    app_cfg = load_app_config()
    lex = _cached_lexicon()
    _init_session_and_query_params(lex)

    has_res = isinstance(st.session_state.get("last_result"), AnalysisResult)
    render_top_disclaimer_strip()
    render_shared_header(has_result=has_res)
    render_masthead()

    cur_step = str(st.session_state.get("step", "foto"))
    render_stepper(cur_step)

    selected_profile_raw = st.pills(
        "Alergen saya (opsional — menempatkan pilihan Anda di urutan paling atas pada sesi ini)",
        options=lex.order,
        selection_mode="multi",
        default=list(st.session_state.get("allergen_profile", [])),
        format_func=lambda c: CATEGORY_SHORT_LABELS.get(c, lex.display[c]),
        key="lc_profile_pills",
    )
    selected_profile: list[str] = list(selected_profile_raw) if selected_profile_raw else []
    st.session_state["allergen_profile"] = selected_profile

    res_on, eng_name, pre_name, res_t, res_dist = _render_researcher_expander(app_cfg)

    if cur_step == "foto":
        _render_step_foto()
    elif cur_step == "periksa":
        _render_step_periksa_fragment()
    else:
        if st.session_state.pop("pending_scan", False):
            raw_bytes = st.session_state.get("raw_image_bytes")
            if isinstance(raw_bytes, bytes):
                _execute_visible_scan(
                    raw_bytes,
                    lex=lex,
                    engine_choice=eng_name,
                    preproc_choice=pre_name,
                    researcher_enabled=res_on,
                    researcher_t=res_t,
                    researcher_distance=res_dist,
                )
        if isinstance(st.session_state.get("last_result"), AnalysisResult):
            _render_results_fragment(
                lex=lex,
                profile=selected_profile,
                engine_choice=eng_name,
                preproc_choice=pre_name,
                researcher_enabled=res_on,
                researcher_t=res_t,
                researcher_distance=res_dist,
            )
        else:
            if st.button("Kembali ke pemilihan foto", type="secondary"):
                _reset_to_step_foto()
                st.rerun()

    render_footer_disclaimer()


run_scanner_page()
