"""Cohesive UI components for LabelCerdas `/pindai` (Steps U1-U3 & I3: A1-A4, A8, A10, A11).

Zero domain logic; preserves all safety invariants (FR-OUT-03/04, S1-S6).
"""

from __future__ import annotations

import base64
import html

import streamlit as st

from app.ui.assets import inline_static_assets
from app.ui.pipeline_runner import PrecheckReport, StageTimings, format_copyable_summary
from app.ui.theme import LIGHT_TOKENS
from labelcerdas.constants import (
    DISCLAIMER_TEXT,
    EMPTY_TEXT_WARNING,
    ROI_NOT_FOUND_WARNING,
    STATEMENT_LABELS,
)
from labelcerdas.models import AnalysisResult, MatchType, Tier

# Preserved SVG constants for unit test verification (never green, never checkmarks).
SVG_DETECTED = (
    f'<svg width="20" height="20" viewBox="0 0 20 20" fill="none" '
    f'xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
    f'<rect x="2" y="2" width="16" height="16" rx="2" fill="{LIGHT_TOKENS["detected_fg"]}"/>'
    f'<rect x="9.1" y="5" width="1.8" height="6.2" rx="0.9" fill="{LIGHT_TOKENS["bg_surface"]}"/>'
    f'<circle cx="10" cy="14" r="1.1" fill="{LIGHT_TOKENS["bg_surface"]}"/>'
    f"</svg>"
)

SVG_REVIEW = (
    f'<svg width="20" height="20" viewBox="0 0 20 20" fill="none" '
    f'xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
    f'<polygon points="10,1.6 18.4,10 10,18.4 1.6,10" '
    f'fill="{LIGHT_TOKENS["review_pill_bg"]}" '
    f'stroke="{LIGHT_TOKENS["review_fg"]}" stroke-width="1.8"/>'
    f'<text x="10" y="13.6" text-anchor="middle" font-family="sans-serif" '
    f'font-size="10.5" font-weight="800" fill="{LIGHT_TOKENS["ink_primary"]}">?</text>'
    f"</svg>"
)

SVG_NOT_FOUND = (
    f'<svg width="20" height="20" viewBox="0 0 20 20" fill="none" '
    f'xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
    f'<circle cx="10" cy="10" r="7.6" stroke="{LIGHT_TOKENS["not_found_fg"]}" stroke-width="1.6"/>'
    f'<circle cx="10" cy="6.6" r="1.0" fill="{LIGHT_TOKENS["not_found_fg"]}"/>'
    f'<rect x="9.2" y="9.0" width="1.6" height="5.2" rx="0.8" '
    f'fill="{LIGHT_TOKENS["not_found_fg"]}"/>'
    f"</svg>"
)

_MATCH_METHOD_LABELS: dict[MatchType, str] = {
    MatchType.EXACT: "Cocok persis",
    MatchType.FUZZY: "Mirip ejaan",
    MatchType.FUZZY_WEIGHTED: "Mirip karakter OCR",
    MatchType.AMBIGUOUS_TERM: "Istilah ambigu di kamus",
}

_TIER_TEXT: dict[Tier, str] = {
    Tier.DETECTED: "Terdeteksi",
    Tier.REVIEW: "Perlu dicek",
    Tier.NOT_FOUND: "Tidak ditemukan",
}


def render_top_disclaimer_strip() -> None:
    """Permanent 1-line top strip (non-dismissible); carries full disclaimer in hidden text."""
    escaped_full = html.escape(DISCLAIMER_TEXT)
    st.markdown(
        f'<div class="lc-top-strip" role="note" title="{escaped_full}">'
        f"<strong>Alat bantu penapis awal, bukan jaminan:</strong> "
        f"<span>Baca selalu cetakan asli pada kemasan sebelum mengonsumsi produk.</span>"
        f'<span style="display:none">{escaped_full}</span>'
        f"</div>",
        unsafe_allow_html=True,
    )


def render_shared_header(*, has_result: bool = False) -> None:
    """Cohesive top navigation matching the Landing Page (`A11`)."""
    how_attrs = 'target="_blank" rel="noopener noreferrer"' if has_result else ""
    st.html(
        inline_static_assets(
            f'<header class="lc-shared-header">'
        f'<a class="lc-brand-link" href="/">'
        f'<img src="/app/static/icons/brand-mark.svg" width="26" height="26" alt="">'
        f'<span class="lc-disp lc-brand-word">LabelCerdas</span>'
        f"</a>"
        f'<nav class="lc-header-links" aria-label="Navigasi halaman pemindai">'
        f'<a class="lc-nav-link" href="/">Kembali ke beranda</a>'
        f'<a class="lc-nav-link" href="/#cara-kerja" {how_attrs}>Cara kerja</a>'
            f"</nav>"
            f"</header>"
        )
    )


def render_masthead(subtitle: str | None = None) -> None:
    lead = subtitle or (
        "Foto bagian komposisi dan keterangan alergen. "
        "Belum punya kemasan? Coba salah satu contoh di bawah."
    )
    st.markdown(
        f'<div class="lc-masthead">'
        f'<h1 class="lc-disp lc-title">Pemindai Label Komposisi</h1>'
        f'<p class="lc-subtitle">{html.escape(lead)}</p>'
        f"</div>",
        unsafe_allow_html=True,
    )


def render_stepper(active_step: str) -> None:
    """Render 3-step guided indicator: Foto -> Periksa -> Hasil (`A2`)."""
    steps = [
        ("foto", "1", "Foto"),
        ("periksa", "2", "Periksa kualitas"),
        ("hasil", "3", "Hasil penapisan"),
    ]
    order_idx = {k: i for i, (k, _, _) in enumerate(steps)}
    cur_idx = order_idx.get(active_step, 0)

    items: list[str] = []
    for i, (_key, num, label) in enumerate(steps):
        if i == cur_idx:
            attrs = 'class="lc-step-pill" aria-current="step"'
        elif i < cur_idx:
            attrs = 'class="lc-step-pill is-done"'
        else:
            attrs = 'class="lc-step-pill"'
        items.append(
            f'<li {attrs}><span class="lc-step-num">{num}</span>'
            f"<span>{html.escape(label)}</span></li>"
        )

    st.html(
        f'<nav aria-label="Tahapan pemindaian"><ol class="lc-stepper">{"".join(items)}</ol></nav>'
    )


def render_photo_guide_expander() -> None:
    """Foldable photo guide with bespoke SVG Do/Avoid diagram (`A1`)."""
    with st.expander("Panduan memotret kemasan (Lakukan / Hindari)", expanded=False):
        st.html(
            inline_static_assets(
                '<div style="padding:4px 0">'
            '<img src="/app/static/icons/photo-guide.svg" '
            'alt="Diagram panduan memotret: lakukan foto tegak lurus dan cahaya merata; '
            'hindari pantulan lampu di tengah teks dan kemiringan tajam" '
            'style="max-width:100%;height:auto;display:block;margin-bottom:8px">'
            '<p style="margin:0;font-size:0.92rem;color:var(--lc-ink-muted)">'
            "Arahkan kamera 10–15 cm tegak lurus ke daftar komposisi. Bila plastik berkilap, "
            "miringkan sedikit agar pantulan lampu bergeser dari huruf."
                "</p></div>"
            )
        )


def render_precheck_meters(report: PrecheckReport) -> None:
    """Render instant quality meters (`Ketajaman`, `Cahaya`, `Pantulan`) + advice (`A3`)."""
    if report.quality is None:
        return
    q = report.quality
    s_cls = "" if report.sharpness_ok else " is-warn"
    l_cls = "" if report.light_ok else " is-warn"
    g_cls = "" if report.glare_ok else " is-warn"

    s_txt = (
        f"Memadai ({q.blur_score:.0f})"
        if report.sharpness_ok
        else f"Agak buram ({q.blur_score:.0f})"
    )
    l_txt = (
        f"Cukup terang ({q.brightness:.0f})"
        if report.light_ok
        else f"Agak gelap ({q.brightness:.0f})"
    )
    g_txt = (
        f"Rendah ({q.saturated_fraction:.1%})"
        if report.glare_ok
        else f"Tinggi ({q.saturated_fraction:.1%})"
    )
    adv_cls = "" if (report.sharpness_ok and report.light_ok and report.glare_ok) else " is-warn"

    st.html(
        f'<div class="lc-precheck-card" role="region" aria-label="Hasil pra-periksa kualitas foto">'
        f'<div class="lc-disp" style="font-size:1.25rem;margin-bottom:4px">'
        f"Pra-periksa kualitas citra</div>"
        f'<div class="lc-meter-grid">'
        f'<div class="lc-meter-item{s_cls}">'
        f'<div class="lc-meter-label">Ketajaman huruf</div>'
        f'<div class="lc-meter-val">{html.escape(s_txt)}</div></div>'
        f'<div class="lc-meter-item{l_cls}">'
        f'<div class="lc-meter-label">Pencahayaan</div>'
        f'<div class="lc-meter-val">{html.escape(l_txt)}</div></div>'
        f'<div class="lc-meter-item{g_cls}">'
        f'<div class="lc-meter-label">Pantulan kilap</div>'
        f'<div class="lc-meter-val">{html.escape(g_txt)}</div></div>'
        f"</div>"
        f'<p class="lc-precheck-advice{adv_cls}">{html.escape(report.advice)}</p>'
        f"</div>"
    )


def render_scanning_skeleton(image_bytes: bytes) -> None:
    """Render moving scanline over user photo + reserved-height result skeleton (`A4`, CLS=0)."""
    mime = (
        "image/jpeg"
        if image_bytes.startswith(b"\xff\xd8")
        else ("image/webp" if image_bytes.startswith(b"RIFF") else "image/png")
    )
    b64 = base64.b64encode(image_bytes).decode("ascii")
    st.html(
        f'<div class="lc-v-grid" role="status" aria-live="polite">'
        f'<div class="lc-scan-photo-wrap">'
        f'<img src="data:{mime};base64,{b64}" alt="Memindai foto label kemasan">'
        f'<div class="lc-scan-beam" aria-hidden="true"></div>'
        f"</div>"
        f'<div class="lc-skeleton-box" aria-hidden="true">'
        f'<div class="lc-skel-bar" style="width:55%;height:24px"></div>'
        f'<div class="lc-skel-bar" style="width:92%"></div>'
        f'<div class="lc-skel-bar" style="width:84%"></div>'
        f'<div class="lc-skel-bar" style="width:88%"></div>'
        f'<div class="lc-skel-bar" style="width:76%"></div>'
        f'<div class="lc-skel-bar" style="width:70%"></div>'
        f"</div>"
        f"</div>"
    )


def render_quality_banner(result: AnalysisResult) -> None:
    """Render quality/ROI/empty-text warnings BEFORE results with concrete next steps (`A10`)."""
    if not result.warnings:
        return
    extra_steps: list[str] = []
    if any(EMPTY_TEXT_WARNING in w for w in result.warnings):
        extra_steps.append(
            "Langkah berikutnya: foto ulang lebih dekat pada daftar komposisi dengan cahaya merata."
        )
    elif any(ROI_NOT_FOUND_WARNING in w for w in result.warnings):
        extra_steps.append(
            "Langkah berikutnya: pastikan kata 'Komposisi' atau 'Ingredients' "
            "masuk ke dalam bingkai foto."
        )

    all_msgs = [*result.warnings, *extra_steps]
    items = "".join(f"<li>{html.escape(w)}</li>" for w in all_msgs)
    st.markdown(
        f'<div class="lc-quality-banner" role="alert">'
        f'<div class="lc-quality-title">'
        f"<span>Catatan Kualitas Foto &amp; Cakupan Pembacaan</span></div>"
        f'<ul class="lc-quality-list">{items}</ul>'
        f"</div>",
        unsafe_allow_html=True,
    )


def render_copy_summary_strip(result: AnalysisResult) -> None:
    """Render client-side 'Salin ringkasan' button with inline aria-live confirmation (`A8`)."""
    summary = format_copyable_summary(result)
    summary_attr = html.escape(summary, quote=True)
    st.html(
        inline_static_assets(
            f'<div class="lc-copy-wrap">'
        f'<button type="button" class="lc-copy-btn" data-lc-copy-btn="1" '
        f'data-lc-summary="{summary_attr}" data-lc-copy-status="lc-copy-live">'
        f"Salin ringkasan</button>"
        f'<span id="lc-copy-live" class="lc-copy-status" aria-live="polite" hidden></span>'
        f"</div>"
            f'<script src="/app/static/scanner/viewer.js"></script>'
        ),
        unsafe_allow_javascript=True,
    )


def render_evidence_and_technical(
    result: AnalysisResult, timings: StageTimings | None = None
) -> None:
    """Render expandable detailed evidence table & OCR technical diagnostics."""
    with st.expander("Rincian Bukti Pencocokan & Teks Terbaca OCR", expanded=False):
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
            st.markdown(
                f'<div class="lc-ev-list">{"".join(items_html)}</div>', unsafe_allow_html=True
            )
        else:
            st.caption("Tidak ada potongan istilah pada teks terbaca yang cocok dengan kamus.")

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

        timing_str = ""
        if timings is not None:
            timing_str = (
                f" · tahap pra-olah {timings.preproc_s:.2f} dtk, "
                f"OCR {timings.ocr_s:.2f} dtk, kamus {timings.match_s:.2f} dtk"
            )
        st.caption(
            f"Diagnostik teknis — skor fokus: {result.quality.blur_score:.1f} · "
            f"rerata kecerahan: {result.quality.brightness:.1f} · "
            f"fraksi piksel jenuh: {result.quality.saturated_fraction:.1%} · "
            f"mesin: {result.meta.get('engine', '-')} ({result.elapsed_s:.2f} dtk{timing_str})"
        )


def render_footer_disclaimer() -> None:
    st.markdown(
        f'<footer class="lc-footer">'
        f"<strong>Pernyataan Batasan &amp; Keselamatan:</strong> "
        f"{html.escape(DISCLAIMER_TEXT)}"
        f"</footer>",
        unsafe_allow_html=True,
    )
