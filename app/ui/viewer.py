"""Interactive bidirectional result viewer component for `/pindai` (Step I3: A5).

Renders via `st.html(..., unsafe_allow_javascript=True)` with:
- Zero network calls: base64 PNG data URIs generated in RAM + JSON-escaped `data-lc-viewer`.
- Full progressive enhancement: static highlighted image + full ordered 9-category status list
  (FR-APP-03 + user profile priority, never hiding 'Perlu dicek') render even without JS.
- Interactive JS upgrade (`/app/static/scanner/viewer.js`): bidirectional chip/row <-> polygon box
  linking, ArrowLeft/ArrowRight navigation, +/-/0 & pinch/drag zoom-pan, layer toggle
  ('Hanya penanda alergen' vs 'Semua kotak teks OCR'), and live Evidence Drawer.
"""

from __future__ import annotations

import base64
import html
import json
from typing import Any

import cv2
import numpy as np
import streamlit as st

from app.ui.assets import inline_static_assets
from labelcerdas.constants import NO_ALLERGEN_MESSAGE, STATEMENT_LABELS
from labelcerdas.models import AnalysisResult, CategoryResult, MatchType, Statement, Tier
from labelcerdas.ui_helpers import sort_categories_for_profile
from labelcerdas.visualize import draw_highlights

_MATCH_METHOD_LABELS: dict[MatchType, str] = {
    MatchType.EXACT: "Cocok persis",
    MatchType.FUZZY: "Mirip ejaan",
    MatchType.FUZZY_WEIGHTED: "Mirip karakter OCR",
    MatchType.AMBIGUOUS_TERM: "Istilah ambigu di kamus",
}

_TIER_LABELS_ID: dict[Tier, str] = {
    Tier.DETECTED: "Terdeteksi",
    Tier.REVIEW: "Perlu dicek",
    Tier.NOT_FOUND: "Tidak ditemukan",
}

_TIER_ICON_SRCS: dict[Tier, str] = {
    Tier.DETECTED: "/app/static/icons/status-detected.svg",
    Tier.REVIEW: "/app/static/icons/status-review.svg",
    Tier.NOT_FOUND: "/app/static/icons/status-not-found.svg",
}


def _png_data_uri(bgr: np.ndarray) -> str:
    ok, buf = cv2.imencode(".png", bgr)
    if not ok:
        return ""
    b64 = base64.b64encode(bytes(buf.tobytes())).decode("ascii")
    return f"data:image/png;base64,{b64}"


def _fmt_comma(val: float, digits: int = 2) -> str:
    return f"{val:.{digits}f}".replace(".", ",")


def build_viewer_payload(
    result: AnalysisResult,
    vis_bgr: np.ndarray | None,
    profile: list[str],
) -> tuple[dict[str, Any], str]:
    """Build JSON-safe viewer state + static fallback highlighted PNG data URI."""
    ordered = sort_categories_for_profile(result.categories, profile)
    h, w = (vis_bgr.shape[0], vis_bgr.shape[1]) if vis_bgr is not None else (360, 780)
    clean_uri = _png_data_uri(vis_bgr) if vis_bgr is not None else ""
    static_uri = _png_data_uri(draw_highlights(vis_bgr, result)) if vis_bgr is not None else ""

    findings: list[dict[str, Any]] = []
    for cat, _is_prio in ordered:
        for ev in cat.evidences:
            if ev.statement is Statement.FREE_FROM or ev.tier is Tier.NOT_FOUND:
                continue
            stmt_lbl = STATEMENT_LABELS.get(ev.statement.value, ev.statement.value)
            method_lbl = _MATCH_METHOD_LABELS.get(ev.match_type, ev.match_type.value)
            boxes = ev.boxes if ev.boxes else []
            if boxes:
                for b in boxes:
                    findings.append(
                        {
                            "category": cat.category,
                            "catDisplay": cat.display,
                            "tier": ev.tier.value,
                            "tierLabel": _TIER_LABELS_ID[ev.tier],
                            "matchedText": ev.matched_text,
                            "lexiconTerm": ev.lexicon_term,
                            "similarityLabel": (
                                f"{_fmt_comma(ev.similarity)} ({ev.similarity * 100:.0f}%)"
                            ),
                            "methodLabel": method_lbl,
                            "statementLabel": stmt_lbl,
                            "ocrConfLabel": (
                                f"{_fmt_comma(ev.ocr_conf)} ({ev.ocr_conf * 100:.0f}%)"
                            ),
                            "box": [[round(float(px), 1), round(float(py), 1)] for px, py in b],
                        }
                    )
            else:
                findings.append(
                    {
                        "category": cat.category,
                        "catDisplay": cat.display,
                        "tier": ev.tier.value,
                        "tierLabel": _TIER_LABELS_ID[ev.tier],
                        "matchedText": ev.matched_text,
                        "lexiconTerm": ev.lexicon_term,
                        "similarityLabel": (
                            f"{_fmt_comma(ev.similarity)} ({ev.similarity * 100:.0f}%)"
                        ),
                        "methodLabel": method_lbl,
                        "statementLabel": stmt_lbl,
                        "ocrConfLabel": f"{_fmt_comma(ev.ocr_conf)} ({ev.ocr_conf * 100:.0f}%)",
                        "box": [],
                    }
                )

    ocr_boxes: list[dict[str, Any]] = []
    for ln in result.roi.lines:
        if ln.box:
            ocr_boxes.append(
                {
                    "text": ln.text,
                    "confPct": f"{ln.conf * 100:.0f}%",
                    "box": [[round(float(px), 1), round(float(py), 1)] for px, py in ln.box],
                }
            )

    payload = {
        "width": w,
        "height": h,
        "cleanImageUri": clean_uri,
        "findings": findings,
        "ocrBoxes": ocr_boxes,
    }
    return payload, static_uri


def _category_reason_html(cat: CategoryResult) -> str:
    terms = sorted(
        {ev.matched_text for ev in cat.evidences if ev.statement is not Statement.FREE_FROM}
    )
    code_spans = ", ".join(f'<code class="lc-code">{html.escape(t)}</code>' for t in terms)

    if cat.tier is Tier.DETECTED:
        base = (
            "Tertulis pada keterangan jejak atau fasilitas bersama"
            if cat.statement is Statement.MAY_CONTAIN
            else "Tertulis jelas di label"
        )
        return f"{base}: {code_spans}." if code_spans else f"{base}."

    if cat.tier is Tier.REVIEW:
        base = (
            "Keterangan jejak mirip atau belum spesifik, mohon cek sendiri"
            if cat.statement is Statement.MAY_CONTAIN
            else "Mirip istilah alergen atau bacaan kurang yakin — periksa pada label asli"
        )
        return f"{base} ({code_spans})." if code_spans else f"{base}."

    if cat.statement is Statement.FREE_FROM:
        free_terms = sorted({ev.matched_text for ev in cat.evidences})
        ft = ", ".join(f'<code class="lc-code">{html.escape(t)}</code>' for t in free_terms)
        extra = f" ({ft})" if ft else ""
        return f"Label mencantumkan keterangan bebas/tanpa{extra} — tetap periksa komposisi asli."

    return "Tidak ada istilah alergen ini pada teks yang terbaca. Ini bukan jaminan."


def _render_status_row(cat: CategoryResult, is_prio: bool, delay_ms: int) -> str:
    icon_src = _TIER_ICON_SRCS[cat.tier]
    badge_cls = {
        Tier.DETECTED: "lc-badge lc-badge-detected",
        Tier.REVIEW: "lc-badge lc-badge-review",
        Tier.NOT_FOUND: "lc-badge lc-badge-notfound",
    }[cat.tier]
    badge_txt = _TIER_LABELS_ID[cat.tier]
    prio_badge = '<span class="lc-prio-chip">Untuk Anda</span>' if is_prio else ""
    has_ev = "1" if cat.tier in (Tier.DETECTED, Tier.REVIEW) else ""
    interactive_cls = " lc-row-interactive" if has_ev else ""
    ev_attr = f' data-v-has-ev="{has_ev}"' if has_ev else ""
    reason = _category_reason_html(cat)
    return (
        f'<div class="lc-row{interactive_cls}" data-v-row="{html.escape(cat.category)}"'
        f'{ev_attr} style="animation-delay:{delay_ms}ms">'
        f'<div class="lc-row-icon"><img src="{icon_src}" width="20" height="20" alt=""></div>'
        f'<div class="lc-row-name">'
        f'<span class="lc-ico lc-ico-{html.escape(cat.category)}" aria-hidden="true"></span>'
        f"<span>{prio_badge}{html.escape(cat.display)}</span>"
        f"</div>"
        f'<div><span class="{badge_cls}">{html.escape(badge_txt)}</span></div>'
        f'<div class="lc-row-reason">{reason}</div>'
        f"</div>"
    )


def render_interactive_results_viewer(
    result: AnalysisResult,
    vis_bgr: np.ndarray | None,
    profile: list[str],
) -> None:
    """Render the complete bidirectional interactive result viewer (`A5` + `A10` + `A11`)."""
    payload, static_uri = build_viewer_payload(result, vis_bgr, profile)
    payload_json = json.dumps(payload, ensure_ascii=False).replace("<", "\\u003c")
    payload_attr = html.escape(payload_json, quote=True)

    ordered = sort_categories_for_profile(result.categories, profile)
    flagged = [cat for cat, _ in ordered if cat.tier in (Tier.DETECTED, Tier.REVIEW)]

    # Category filter chips for flagged groups (or all user profile groups)
    chip_items: list[str] = []
    for cat, is_prio in ordered:
        if cat.tier not in (Tier.DETECTED, Tier.REVIEW) and not is_prio:
            continue
        t_cls = (
            "lc-v-chip-det"
            if cat.tier is Tier.DETECTED
            else ("lc-v-chip-rev" if cat.tier is Tier.REVIEW else "lc-v-chip-nf")
        )
        mine = " · Untuk Anda" if is_prio else ""
        chip_items.append(
            f'<button type="button" class="lc-v-chip {t_cls}" '
            f'data-v-chip="{html.escape(cat.category)}" aria-pressed="false">'
            f'<span class="lc-ico lc-ico-{html.escape(cat.category)}" aria-hidden="true"></span>'
            f"<span>{html.escape(cat.display.split(' (')[0].split(' dan ')[0])}{mine}</span>"
            f"</button>"
        )
    chips_bar = (
        f'<div class="lc-v-chips" role="toolbar" '
        f'aria-label="Pilih kelompok alergen untuk menyorot foto">'
        f"{''.join(chip_items)}</div>"
        if chip_items
        else ""
    )

    empty_notice = ""
    if not flagged:
        empty_notice = (
            f'<div class="lc-neutral-notice" role="status">'
            f'<img src="/app/static/icons/status-not-found.svg" width="20" height="20" alt="">'
            f"<div>{html.escape(NO_ALLERGEN_MESSAGE)}</div>"
            f"</div>"
        )

    prio_rows = [it for it in ordered if it[1]]
    other_rows = [it for it in ordered if not it[1]]
    if prio_rows:
        p_html = "".join(
            _render_status_row(cat, True, min(i * 120, 600)) for i, (cat, _) in enumerate(prio_rows)
        )
        o_html = "".join(
            _render_status_row(cat, False, min((len(prio_rows) + i) * 90, 900))
            for i, (cat, _) in enumerate(other_rows)
        )
        ribbon_blocks = (
            f'<div class="lc-subkicker">Untuk Anda (Profil Alergen)</div>'
            f'<div class="lc-ribbon">{p_html}</div>'
            f'<div class="lc-subkicker">Kelompok Alergen Lainnya</div>'
            f'<div class="lc-ribbon">{o_html}</div>'
        )
    else:
        all_html = "".join(
            _render_status_row(cat, False, min(i * 100, 900)) for i, (cat, _) in enumerate(ordered)
        )
        ribbon_blocks = f'<div class="lc-ribbon">{all_html}</div>'

    img_block = (
        f'<div class="lc-v-canvas-wrap" tabindex="0" '
        f'aria-label="Penampil foto label interaktif. Gunakan panah kiri kanan dan tambah kurang.">'
        f'<div class="lc-v-transform">'
        f'<img class="lc-v-img" src="{static_uri}" '
        f'alt="Citra label kemasan dengan penanda lokasi istilah alergen">'
        f'<div class="lc-v-svg-host"></div>'
        f"</div>"
        f"</div>"
        if static_uri
        else '<p class="lc-muted">Citra pratinjau tidak tersedia.</p>'
    )

    viewer_html = (
        f'<div id="lc-viewer-root" class="lc-viewer-root" data-lc-viewer="{payload_attr}">'
        f"{chips_bar}"
        f'<div class="lc-v-grid">'
        f'<section class="lc-v-left" aria-label="Sorotan interaktif pada foto label">'
        f'<div class="lc-section-head-row">'
        f'<h2 class="lc-disp lc-section-head">Sorotan pada Foto Label</h2>'
        f'<div class="lc-v-layer-seg" role="group" aria-label="Lapisan kotak pada foto">'
        f'<button type="button" class="lc-v-layer-btn is-active" '
        f'data-v-layer="allergens" aria-pressed="true">Hanya penanda alergen</button>'
        f'<button type="button" class="lc-v-layer-btn" '
        f'data-v-layer="all" aria-pressed="false">Semua kotak teks OCR</button>'
        f"</div>"
        f"</div>"
        f'<div class="lc-legend" aria-label="Legenda bentuk status">'
        f'<span class="lc-legend-item">'
        f'<img src="/app/static/icons/status-detected.svg" width="18" height="18" alt=""> '
        f"Terdeteksi</span>"
        f'<span class="lc-legend-item">'
        f'<img src="/app/static/icons/status-review.svg" width="18" height="18" alt=""> '
        f"Perlu dicek</span>"
        f'<span class="lc-legend-item">'
        f'<img src="/app/static/icons/status-not-found.svg" width="18" height="18" alt=""> '
        f"Tidak ditemukan</span>"
        f"</div>"
        f"{img_block}"
        f'<div class="lc-v-toolbar" role="toolbar" '
        f'aria-label="Kendali perbesaran dan navigasi temuan">'
        f'<div class="lc-v-zoom-group">'
        f'<button type="button" class="lc-v-tool-btn" data-v-zoom="out" '
        f'aria-label="Perkecil tampilan">−</button>'
        f'<span class="lc-mono lc-v-zoom-lbl" data-v-zoom-label>100%</span>'
        f'<button type="button" class="lc-v-tool-btn" data-v-zoom="in" '
        f'aria-label="Perbesar tampilan">+</button>'
        f'<button type="button" class="lc-v-tool-btn" data-v-zoom="reset">'
        f"Atur ulang tampilan</button>"
        f"</div>"
        f'<div class="lc-v-nav-group">'
        f'<button type="button" class="lc-v-tool-btn" data-v-nav="prev" '
        f'aria-label="Temuan sebelumnya">‹ Sebelumnya</button>'
        f'<span class="lc-mono lc-v-zoom-lbl" data-v-counter>0 / 0</span>'
        f'<button type="button" class="lc-v-tool-btn" data-v-nav="next" '
        f'aria-label="Temuan berikutnya">Berikutnya ›</button>'
        f"</div>"
        f"</div>"
        f'<div class="lc-v-drawer" aria-live="polite" '
        f'aria-label="Laci bukti temuan terpilih"></div>'
        f"</section>"
        f'<section class="lc-v-right" aria-label="Daftar status kesembilan kelompok alergen">'
        f'<div class="lc-section-head-row">'
        f'<h2 class="lc-disp lc-section-head">Status Penapisan Alergen</h2>'
        f'<a class="lc-why-link" href="/#cara-kerja" target="_blank" '
        f'rel="noopener noreferrer">Mengapa hasilnya begini?</a>'
        f"</div>"
        f"{empty_notice}"
        f"{ribbon_blocks}"
        f"</section>"
        f"</div>"
        f'<script src="/app/static/scanner/viewer.js"></script>'
        f"</div>"
    )
    st.html(inline_static_assets(viewer_html), unsafe_allow_javascript=True)
