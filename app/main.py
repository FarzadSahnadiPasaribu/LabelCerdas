"""LabelCerdas Streamlit Demo App — mobile-first, accessible, Indonesian UI (PRD §7.10)."""

from __future__ import annotations

import html

import cv2
import streamlit as st

from labelcerdas.config import load_app_config
from labelcerdas.constants import (
    DISCLAIMER_TEXT,
    NO_ALLERGEN_MESSAGE,
    STATEMENT_LABELS,
    TIER_LABELS,
)
from labelcerdas.lexicon import Lexicon
from labelcerdas.models import AnalysisResult, CategoryResult, Statement, Tier
from labelcerdas.ocr import OcrEngine, OcrUnavailableError
from labelcerdas.ui_helpers import (
    DEMO_SAMPLES,
    PREPROC_OPTIONS,
    build_engine,
    evidence_table_rows,
    render_demo_sample_png,
    run_ui_analysis,
    sort_categories_for_profile,
)
from labelcerdas.visualize import draw_highlights

st.set_page_config(
    page_title="LabelCerdas — Penapis Awal Alergen",
    page_icon="🔍",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# FR-APP-06: base font >= 16px, WCAG AA contrast, touch target buttons >= 44px.
_ACCESSIBLE_CSS = """
<style>
html, body, [class*="st-"] { font-size: 16px; }
.stButton > button, .stDownloadButton > button {
    min-height: 48px;
    font-size: 16px;
    font-weight: 600;
}
.lc-disclaimer {
    background-color: #FFFBEB;
    color: #78350F;
    border-left: 5px solid #D97706;
    padding: 12px 14px;
    border-radius: 6px;
    font-size: 15px;
    line-height: 1.45;
    margin: 8px 0 14px 0;
}
.lc-card {
    padding: 12px 14px;
    border-radius: 8px;
    margin-bottom: 10px;
    line-height: 1.4;
}
.lc-detected {
    background-color: #FEE2E2;
    color: #7F1D1D;
    border-left: 6px solid #B91C1C;
}
.lc-review {
    background-color: #FEF3C7;
    color: #78350F;
    border-left: 6px solid #B45309;
}
.lc-notfound {
    background-color: #F3F4F6;
    color: #1F2937;
    border-left: 6px solid #6B7280;
}
.lc-priority-tag {
    display: inline-block;
    background-color: #111827;
    color: #FFFFFF;
    padding: 2px 8px;
    border-radius: 4px;
    font-size: 13px;
    font-weight: 700;
    margin-right: 6px;
}
</style>
"""


@st.cache_resource
def _cached_lexicon() -> Lexicon:
    return Lexicon.load()


@st.cache_resource
def _cached_engine(engine_name: str) -> OcrEngine:
    return build_engine(engine_name)


def _render_disclaimer() -> None:
    st.markdown(
        f'<div class="lc-disclaimer"><strong>Perhatian:</strong> '
        f"{html.escape(DISCLAIMER_TEXT)}</div>",
        unsafe_allow_html=True,
    )


def _render_category_card(cat: CategoryResult, is_priority: bool) -> None:
    css_cls = {
        Tier.DETECTED: "lc-detected",
        Tier.REVIEW: "lc-review",
        Tier.NOT_FOUND: "lc-notfound",
    }[cat.tier]
    badge = TIER_LABELS[cat.tier.value]
    stmt_txt = ""
    if cat.statement is not None:
        stmt_txt = f" — {STATEMENT_LABELS.get(cat.statement.value, cat.statement.value)}"
    prio_html = '<span class="lc-priority-tag">PROFIL ANDA</span>' if is_priority else ""
    terms = sorted({ev.matched_text for ev in cat.evidences})
    detail = f"<br><small>Istilah terkait: {html.escape(', '.join(terms))}</small>" if terms else ""
    st.markdown(
        f'<div class="lc-card {css_cls}">{prio_html}<strong>{html.escape(badge)}</strong> | '
        f"<strong>{html.escape(cat.display)}</strong>{html.escape(stmt_txt)}{detail}</div>",
        unsafe_allow_html=True,
    )


def _render_results(result: AnalysisResult, vis_bgr: object, profile: list[str]) -> None:
    # (1) Ringkasan status per kategori
    st.subheader("1. Ringkasan Status Alergen")
    flagged = [c for c in result.categories if c.tier in (Tier.DETECTED, Tier.REVIEW)]
    if not flagged:
        st.info(NO_ALLERGEN_MESSAGE)

    ordered = sort_categories_for_profile(result.categories, profile)
    priority_items = [item for item in ordered if item[1]]
    other_items = [item for item in ordered if not item[1]]

    if priority_items:
        st.markdown("**Alergen Pilihan Anda (Prioritas)**")
        for cat, _ in priority_items:
            _render_category_card(cat, True)
        st.markdown("**Kategori Alergen Lainnya**")
        for cat, _ in other_items:
            _render_category_card(cat, False)
    else:
        for cat, _ in ordered:
            _render_category_card(cat, False)

    free_notes = [c for c in result.categories if c.statement is Statement.FREE_FROM]
    for cat in free_notes:
        st.info(f"{cat.display}: {STATEMENT_LABELS['FREE_FROM']}")

    # (2) Citra tersorot
    st.subheader("2. Sorotan pada Label")
    if vis_bgr is not None:
        highlighted = draw_highlights(vis_bgr, result)  # type: ignore[arg-type]
        rgb = cv2.cvtColor(highlighted, cv2.COLOR_BGR2RGB)
        st.image(
            rgb,
            caption="Sorotan lokasi istilah alergen (ikon + teks + warna)",
            use_container_width=True,
        )

    # (3) Teks terbaca (dapat dibuka)
    st.subheader("3. Teks Terbaca OCR")
    with st.expander("Lihat teks yang berhasil dibaca OCR", expanded=False):
        roi_status = "Ditemukan" if result.roi.found else "Tidak ditemukan (seluruh teks diproses)"
        st.caption(f"Status bagian komposisi (ROI): {roi_status}")
        if result.roi.lines:
            st.markdown("**Baris dalam ROI:**")
            st.code("\n".join(ln.text for ln in result.roi.lines), language="text")
        if result.text_lines:
            st.markdown("**Seluruh baris terbaca:**")
            st.code("\n".join(result.text_lines), language="text")
        else:
            st.write("Tidak ada baris teks yang terbaca.")

    # (4) Tabel bukti
    st.subheader("4. Tabel Bukti Pencocokan")
    rows = evidence_table_rows(result)
    if rows:
        st.dataframe(rows, use_container_width=True, hide_index=True)
    else:
        st.write("Tidak ada bukti pencocokan istilah alergen.")

    # (5) Peringatan kualitas & sistem
    st.subheader("5. Peringatan Kualitas & Sistem")
    if result.warnings:
        for w in result.warnings:
            st.warning(w)
    else:
        st.caption("Tidak ada peringatan kualitas citra atau ROI.")
    st.caption(
        f"Kualitas citra — skor ketajaman: {result.quality.blur_score:.1f} | "
        f"kecerahan: {result.quality.brightness:.1f} | "
        f"piksel jenuh (glare): {result.quality.saturated_fraction:.1%} | "
        f"waktu proses: {result.elapsed_s:.2f} dtk"
    )

    # FR-APP-05: Unduh JSON
    st.download_button(
        label="Unduh Hasil Analisis (JSON)",
        data=result.model_dump_json(indent=2),
        file_name="hasil_labelcerdas.json",
        mime="application/json",
        use_container_width=True,
    )


def main() -> None:
    st.markdown(_ACCESSIBLE_CSS, unsafe_allow_html=True)
    app_cfg = load_app_config()
    lex = _cached_lexicon()

    st.title("LabelCerdas")
    st.caption("Alat bantu penapis awal informasi alergen pada kemasan makanan.")

    # Disclaimer permanen bagian ATAS (FR-APP-03, FR-OUT-03)
    _render_disclaimer()

    # Sidebar pengaturan tersembunyi secara default (FR-APP-02)
    with st.sidebar:
        st.header("Pengaturan Lanjutan")
        engine_choice = st.selectbox(
            "Mesin OCR",
            options=["paddle", "easyocr"],
            index=0 if app_cfg.engine in ("paddle", "paddleocr") else 1,
        )
        default_pre_idx = (
            PREPROC_OPTIONS.index(app_cfg.preproc) if app_cfg.preproc in PREPROC_OPTIONS else 3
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
            value=float(app_cfg.match.t),
            step=0.02,
        )
        distance_mode = st.radio(
            "Mode Jarak Levenshtein",
            options=["weighted", "plain"],
            format_func=lambda m: (
                "Berbobot kebingungan OCR" if m == "weighted" else "Levenshtein polos"
            ),
            index=0 if app_cfg.match.distance == "weighted" else 1,
        )

    # FR-APP-04: Profil alergen hanya di session_state (tidak disimpan ke disk)
    if "allergen_profile" not in st.session_state:
        st.session_state["allergen_profile"] = []

    selected_profile: list[str] = st.multiselect(
        "Profil Alergen Anda (opsional — hanya aktif selama sesi ini)",
        options=lex.order,
        format_func=lambda c: lex.display[c],
        key="allergen_profile",
    )

    # FR-APP-01: Kamera, unggah berkas, atau contoh bawaan (diproses di memori, S6)
    input_mode = st.radio(
        "Pilih Sumber Gambar Label",
        options=["Unggah Gambar", "Ambil Foto (Kamera)", "Contoh Demo Bawaan"],
        horizontal=True,
    )

    image_bytes: bytes | None = None
    if input_mode == "Unggah Gambar":
        uploaded = st.file_uploader(
            "Unggah foto bagian komposisi/alergen (JPG, PNG, WebP, maks. 15 MB)",
            type=["jpg", "jpeg", "png", "webp"],
        )
        if uploaded is not None:
            image_bytes = uploaded.getvalue()
    elif input_mode == "Ambil Foto (Kamera)":
        cam = st.camera_input("Arahkan kamera ke bagian komposisi dan informasi alergen")
        if cam is not None:
            image_bytes = cam.getvalue()
    else:
        sample_name = st.selectbox("Pilih contoh label bawaan", options=list(DEMO_SAMPLES))
        image_bytes = render_demo_sample_png(sample_name)
        st.image(image_bytes, caption="Pratinjau contoh label bawaan", use_container_width=True)

    run_clicked = st.button("Pindai Label Sekarang", type="primary", use_container_width=True)

    if run_clicked:
        if not image_bytes:
            st.warning(
                "Silakan ambil foto, unggah gambar, atau pilih contoh bawaan terlebih dahulu."
            )
        else:
            with st.spinner("Sedang membaca teks dan menapis istilah alergen secara lokal..."):
                try:
                    engine = _cached_engine(engine_choice)
                except (OcrUnavailableError, ValueError) as exc:
                    st.error(str(exc))
                except Exception:
                    st.error(
                        "Mesin OCR gagal dimuat. Pastikan dependensi OCR sudah terpasang "
                        "atau coba pilih mesin OCR lain di panel pengaturan."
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
                    if outcome.error_message:
                        st.error(outcome.error_message)
                    elif outcome.result is not None:
                        st.session_state["last_result"] = outcome.result
                        st.session_state["last_vis_bgr"] = outcome.vis_bgr

    last_result = st.session_state.get("last_result")
    if isinstance(last_result, AnalysisResult):
        _render_results(last_result, st.session_state.get("last_vis_bgr"), selected_profile)

    # Disclaimer permanen bagian BAWAH (FR-APP-03, FR-OUT-03)
    st.divider()
    _render_disclaimer()


main()
