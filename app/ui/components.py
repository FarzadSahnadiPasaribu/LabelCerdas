"""Editorial UI components for LabelCerdas (zero domain logic, accessible SVG status shapes)."""

from __future__ import annotations

import html

import cv2
import numpy as np
import streamlit as st

from app.ui.theme import LIGHT_TOKENS
from labelcerdas.constants import DISCLAIMER_TEXT, NO_ALLERGEN_MESSAGE, STATEMENT_LABELS
from labelcerdas.models import AnalysisResult, CategoryResult, MatchType, Statement, Tier
from labelcerdas.ui_helpers import sort_categories_for_profile
from labelcerdas.visualize import draw_highlights

# Distinct geometric shapes (never relying on color alone; NEVER green or checkmarks).
# 1) DETECTED: Filled octagon with exclamation mark (!)
SVG_DETECTED = (
    f'<svg width="20" height="20" viewBox="0 0 20 20" fill="none" '
    f'xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
    f'<polygon points="6.2,1.5 13.8,1.5 18.5,6.2 18.5,13.8 13.8,18.5 6.2,18.5 1.5,13.8 1.5,6.2" '
    f'fill="{LIGHT_TOKENS["detected_fg"]}"/>'
    f'<rect x="9.1" y="5" width="1.8" height="6.2" rx="0.9" fill="{LIGHT_TOKENS["bg_surface"]}"/>'
    f'<circle cx="10" cy="14" r="1.1" fill="{LIGHT_TOKENS["bg_surface"]}"/>'
    f"</svg>"
)

# 2) REVIEW: Stroked diamond with question mark (?) in dark ochre (#7D5006 >= 6.3:1 contrast)
SVG_REVIEW = (
    f'<svg width="20" height="20" viewBox="0 0 20 20" fill="none" '
    f'xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
    f'<polygon points="10,1.6 18.4,10 10,18.4 1.6,10" '
    f'fill="{LIGHT_TOKENS["review_wash"]}" '
    f'stroke="{LIGHT_TOKENS["review_fg"]}" stroke-width="1.8"/>'
    f'<text x="10" y="13.6" text-anchor="middle" font-family="sans-serif" '
    f'font-size="10.5" font-weight="800" fill="{LIGHT_TOKENS["review_fg"]}">?</text>'
    f"</svg>"
)

# 3) NOT_FOUND: Outlined neutral circle with lowercase "i" (stone gray #545B68, never green)
SVG_NOT_FOUND = (
    f'<svg width="20" height="20" viewBox="0 0 20 20" fill="none" '
    f'xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
    f'<circle cx="10" cy="10" r="7.6" stroke="{LIGHT_TOKENS["not_found_fg"]}" stroke-width="1.6"/>'
    f'<circle cx="10" cy="6.6" r="1.0" fill="{LIGHT_TOKENS["not_found_fg"]}"/>'
    f'<rect x="9.2" y="9.0" width="1.6" height="5.2" rx="0.8" '
    f'fill="{LIGHT_TOKENS["not_found_fg"]}"/>'
    f"</svg>"
)

SVG_WARN = (
    f'<svg width="18" height="18" viewBox="0 0 20 20" fill="none" '
    f'xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
    f'<polygon points="10,2 18.8,17.5 1.2,17.5" fill="{LIGHT_TOKENS["review_pill_bg"]}" '
    f'stroke="{LIGHT_TOKENS["warn_border"]}" stroke-width="1.6"/>'
    f'<rect x="9.2" y="7.2" width="1.6" height="5.2" rx="0.8" '
    f'fill="{LIGHT_TOKENS["ink_primary"]}"/>'
    f'<circle cx="10" cy="14.7" r="1.0" fill="{LIGHT_TOKENS["ink_primary"]}"/>'
    f"</svg>"
)

_MATCH_METHOD_LABELS: dict[MatchType, str] = {
    MatchType.EXACT: "Cocok persis",
    MatchType.FUZZY: "Mirip ejaan",
    MatchType.FUZZY_WEIGHTED: "Mirip karakter OCR",
    MatchType.AMBIGUOUS_TERM: "Istilah umum",
}

_TIER_TEXT: dict[Tier, str] = {
    Tier.DETECTED: "Terdeteksi",
    Tier.REVIEW: "Perlu dicek",
    Tier.NOT_FOUND: "Tidak ditemukan",
}


def render_top_disclaimer_strip() -> None:
    """Permanent 1-line top strip (non-dismissible); carries full disclaimer in title."""
    escaped_full = html.escape(DISCLAIMER_TEXT)
    st.markdown(
        f'<div class="lc-top-strip" role="note" title="{escaped_full}">'
        f"<strong> Alat Bantu Penapis Awal:</strong> "
        f"<span>Hasil pemindaian dapat keliru dan tidak menjamin ketiadaan alergen — "
        f"wajib periksa teks asli pada kemasan.</span>"
        f'<span style="display:none">{escaped_full}</span>'
        f"</div>",
        unsafe_allow_html=True,
    )


def render_masthead() -> None:
    st.markdown(
        '<header class="lc-masthead">'
        '<div class="lc-kicker">Instrumen Penapis Komposisi Pangan · BPOM 9 Kategori</div>'
        '<h1 class="lc-title">LabelCerdas</h1>'
        '<p class="lc-subtitle">'
        "Foto bagian komposisi dan keterangan alergen, usahakan tanpa pantulan cahaya."
        "</p>"
        "</header>",
        unsafe_allow_html=True,
    )


def render_photo_tips() -> None:
    st.markdown(
        '<div class="lc-tips" aria-label="Petunjuk pemotretan">'
        "<span>Cahaya merata tanpa bayangan jari</span>"
        "<span>Jarak 10–15 cm tegak lurus teks</span>"
        "<span>Miringkan sedikit bila plastik berkilap</span>"
        "</div>",
        unsafe_allow_html=True,
    )


def render_scanning_banner() -> None:
    st.markdown(
        '<div class="lc-scan-wrap" role="status" aria-live="polite">'
        '<div class="lc-scan-beam"></div>'
        "<strong>Membaca komposisi &amp; menapis kamus alergen...</strong><br>"
        '<span style="font-size:0.9rem;color:var(--lc-ink-muted)">'
        "Seluruh pemrosesan dilakukan di perangkat lokal tanpa menyimpan foto Anda."
        "</span>"
        "</div>",
        unsafe_allow_html=True,
    )


def render_quality_banner(result: AnalysisResult) -> None:
    """Render quality/ROI warnings BEFORE results so poor photos are noticed immediately (S4)."""
    if not result.warnings:
        return
    items = "".join(f"<li>{html.escape(w)}</li>" for w in result.warnings)
    st.markdown(
        f'<div class="lc-quality-banner" role="alert">'
        f'<div class="lc-quality-title">{SVG_WARN} '
        f"<span>Periksa Kualitas Foto &amp; Catatan Pembacaan</span></div>"
        f'<ul class="lc-quality-list">{items}</ul>'
        f"</div>",
        unsafe_allow_html=True,
    )


def _category_reason_html(cat: CategoryResult) -> str:
    terms = sorted(
        {ev.matched_text for ev in cat.evidences if ev.statement is not Statement.FREE_FROM}
    )
    code_spans = ", ".join(f'<code class="lc-code">{html.escape(t)}</code>' for t in terms)

    if cat.tier is Tier.DETECTED:
        if cat.statement is Statement.MAY_CONTAIN:
            base = "Tertulis pada keterangan jejak atau fasilitas bersama"
        else:
            base = "Tertulis di label"
        return f"{base}: {code_spans}." if code_spans else f"{base}."

    if cat.tier is Tier.REVIEW:
        base = "Mirip, mohon cek sendiri pada label asli"
        if cat.statement is Statement.MAY_CONTAIN:
            base = "Keterangan jejak mirip atau belum spesifik, mohon cek sendiri"
        return f"{base} ({code_spans})." if code_spans else f"{base}."

    if cat.statement is Statement.FREE_FROM:
        free_terms = sorted({ev.matched_text for ev in cat.evidences})
        ft = ", ".join(f'<code class="lc-code">{html.escape(t)}</code>' for t in free_terms)
        extra = f" ({ft})" if ft else ""
        return (
            f"Label mencantumkan keterangan bebas/tanpa{extra} — tetap verifikasi komposisi asli."
        )

    return "Tidak ada istilah ini pada teks yang terbaca. Ini bukan jaminan."


def _render_single_row_html(cat: CategoryResult, is_priority: bool, delay_ms: int) -> str:
    icon = {
        Tier.DETECTED: SVG_DETECTED,
        Tier.REVIEW: SVG_REVIEW,
        Tier.NOT_FOUND: SVG_NOT_FOUND,
    }[cat.tier]
    badge_cls = {
        Tier.DETECTED: "lc-badge lc-badge-detected",
        Tier.REVIEW: "lc-badge lc-badge-review",
        Tier.NOT_FOUND: "lc-badge lc-badge-notfound",
    }[cat.tier]
    badge_txt = _TIER_TEXT[cat.tier]
    prio = '<span class="lc-prio-chip">Profil Anda</span>' if is_priority else ""
    reason = _category_reason_html(cat)
    return (
        f'<div class="lc-row" style="animation-delay:{delay_ms}ms">'
        f'<div class="lc-row-icon">{icon}</div>'
        f'<div class="lc-row-name">{prio}{html.escape(cat.display)}</div>'
        f'<div><span class="{badge_cls}">{html.escape(badge_txt)}</span></div>'
        f'<div class="lc-row-reason">{reason}</div>'
        f"</div>"
    )


def render_status_ribbon(result: AnalysisResult, profile: list[str]) -> None:
    st.markdown('<h2 class="lc-section-head">Status Penapisan Alergen</h2>', unsafe_allow_html=True)

    flagged = [c for c in result.categories if c.tier in (Tier.DETECTED, Tier.REVIEW)]
    if not flagged:
        st.markdown(
            f'<div class="lc-neutral-notice" role="status">'
            f"<div>{SVG_NOT_FOUND}</div>"
            f"<div>{html.escape(NO_ALLERGEN_MESSAGE)}</div>"
            f"</div>",
            unsafe_allow_html=True,
        )

    ordered = sort_categories_for_profile(result.categories, profile)
    prio_rows = [item for item in ordered if item[1]]
    other_rows = [item for item in ordered if not item[1]]

    if prio_rows:
        st.markdown(
            '<div class="lc-subkicker">Alergen pada Profil Anda</div>', unsafe_allow_html=True
        )
        rows_html = "".join(
            _render_single_row_html(cat, True, i * 25) for i, (cat, _) in enumerate(prio_rows)
        )
        st.markdown(f'<div class="lc-ribbon">{rows_html}</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="lc-subkicker">Kategori Alergen Lainnya</div>', unsafe_allow_html=True
        )
        rest_html = "".join(
            _render_single_row_html(cat, False, (len(prio_rows) + i) * 20)
            for i, (cat, _) in enumerate(other_rows)
        )
        st.markdown(f'<div class="lc-ribbon">{rest_html}</div>', unsafe_allow_html=True)
    else:
        all_html = "".join(
            _render_single_row_html(cat, False, i * 20) for i, (cat, _) in enumerate(ordered)
        )
        st.markdown(f'<div class="lc-ribbon">{all_html}</div>', unsafe_allow_html=True)


@st.dialog("Sorotan Penuh pada Label Kemasan", width="large")
def _zoom_image_dialog(rgb_img: np.ndarray) -> None:
    st.image(
        rgb_img,
        caption="Tampilan diperbesar — periksa langsung cetakan asli pada kemasan.",
        width="stretch",
    )


def render_highlighted_image_panel(result: AnalysisResult, vis_bgr: np.ndarray | None) -> None:
    st.markdown('<h2 class="lc-section-head">Sorotan pada Citra Label</h2>', unsafe_allow_html=True)
    st.markdown(
        f'<div class="lc-legend" aria-label="Legenda simbol status">'
        f'<span class="lc-legend-item">{SVG_DETECTED} Terdeteksi</span>'
        f'<span class="lc-legend-item">{SVG_REVIEW} Perlu dicek manual</span>'
        f'<span class="lc-legend-item">{SVG_NOT_FOUND} Tidak ditemukan</span>'
        f"</div>",
        unsafe_allow_html=True,
    )
    if vis_bgr is None:
        st.caption("Citra pratinjau tidak tersedia.")
        return

    highlighted = draw_highlights(vis_bgr, result)
    rgb = cv2.cvtColor(highlighted, cv2.COLOR_BGR2RGB)
    st.image(
        rgb,
        alt="Citra label kemasan dengan kotak penanda lokasi istilah alergen",
        width="stretch",
    )
    if st.button("Perbesar Sorotan Label", key="lc_zoom_btn", width="stretch"):
        _zoom_image_dialog(rgb)


def render_evidence_list(result: AnalysisResult) -> None:
    st.markdown('<h2 class="lc-section-head">Rincian Bukti Pencocokan</h2>', unsafe_allow_html=True)
    items_html: list[str] = []
    for cat in result.categories:
        for ev in cat.evidences:
            stmt_label = STATEMENT_LABELS.get(ev.statement.value, ev.statement.value)
            method_label = _MATCH_METHOD_LABELS.get(ev.match_type, ev.match_type.value)
            tier_txt = _TIER_TEXT[ev.tier]
            sim_pct = f"{ev.similarity * 100:.0f}%"
            conf_pct = f"{ev.ocr_conf * 100:.0f}%"
            head_txt = f"{html.escape(cat.display)} · {html.escape(tier_txt)}"
            items_html.append(
                f'<div class="lc-ev-item">'
                f'<div class="lc-ev-top">'
                f'<span class="lc-ev-cat">{head_txt}</span>'
                f'<span class="lc-ev-score">{html.escape(method_label)} · '
                f"Kemiripan {sim_pct} · OCR {conf_pct}</span>"
                f"</div>"
                f'<div class="lc-ev-match">'
                f'Teks label <code class="lc-code">{html.escape(ev.matched_text)}</code> '
                f'→ kamus <code class="lc-code">{html.escape(ev.lexicon_term)}</code> '
                f"({html.escape(stmt_label)})"
                f"</div>"
                f"</div>"
            )

    if items_html:
        st.markdown(f'<div class="lc-ev-list">{"".join(items_html)}</div>', unsafe_allow_html=True)
    else:
        st.caption("Tidak ada potongan istilah pada teks terbaca yang cocok dengan kamus.")


def render_technical_and_export(result: AnalysisResult) -> None:
    with st.expander("Teks terbaca OCR & rincian teknis", expanded=False):
        roi_status = (
            "Terdeteksi melalui kata kunci komposisi"
            if result.roi.found
            else "Kata kunci komposisi tidak terdeteksi — seluruh baris diproses"
        )
        st.caption(f"Cakupan teks (ROI): {roi_status}")
        if result.roi.lines:
            st.markdown("**Baris komposisi/alergen yang diproses:**")
            st.code("\n".join(ln.text for ln in result.roi.lines), language="text")
        if result.text_lines:
            st.markdown("**Seluruh baris yang terbaca OCR:**")
            st.code("\n".join(result.text_lines), language="text")
        else:
            st.caption("Tidak ada baris teks yang berhasil dikenali OCR.")
        st.caption(
            f"Diagnostik teknis — skor fokus: {result.quality.blur_score:.1f} · "
            f"rerata kecerahan: {result.quality.brightness:.1f} · "
            f"fraksi piksel jenuh: {result.quality.saturated_fraction:.1%} · "
            f"mesin: {result.meta.get('engine', '-')} ({result.elapsed_s:.2f} dtk)"
        )

    st.download_button(
        label="Unduh Laporan Hasil (JSON)",
        data=result.model_dump_json(indent=2),
        file_name="hasil_labelcerdas.json",
        mime="application/json",
        width="stretch",
    )


def render_footer_disclaimer() -> None:
    st.markdown(
        f'<footer class="lc-footer">'
        f"<strong>Pernyataan Batasan &amp; Keselamatan:</strong> "
        f"{html.escape(DISCLAIMER_TEXT)}"
        f"</footer>",
        unsafe_allow_html=True,
    )
