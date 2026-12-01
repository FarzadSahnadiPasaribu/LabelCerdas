"""Design tokens, WCAG 2.1 contrast math, and unified CSS for LabelCerdas `/pindai` (Step I3).

Cohesive with the Landing Page (`D2` / `A11`): Archivo variable + IBM Plex Mono, crisp paper
`#F1F3EE`, label sheet `#FCFCF9`, ink `#13201B`, cobalt `#2340C7`, terracotta `#B3261A`,
amber `#7A4F00`, and neutral stone `#55605A` (never green or checkmarks on NOT_FOUND).
"""

from __future__ import annotations

import colorsys

from app.ui.assets import inline_static_assets

LIGHT_TOKENS: dict[str, str] = {
    "bg_paper": "#F1F3EE",
    "bg_paper_2": "#E6EAE2",
    "bg_surface": "#FCFCF9",
    "ink_primary": "#13201B",
    "ink_secondary": "#44514B",
    "ink_dim": "#4E5B55",
    "rule_hairline": "#C5CDC2",
    "border_control": "#6E7A73",
    "accent_brand": "#2340C7",
    "accent_brand_hover": "#1A319E",
    "accent_tint": "#E4E9FB",
    "detected_fg": "#B3261A",
    "detected_badge_fg": "#8F1D14",
    "detected_wash": "#FFD3C8",
    "review_fg": "#7A4F00",
    "review_pill_bg": "#FFE27A",
    "review_wash": "#FFF3C4",
    "not_found_fg": "#55605A",
    "not_found_wash": "#E6EAE2",
    "warn_bg": "#FFF3C4",
    "warn_border": "#7A4F00",
    "warn_fg": "#4F3300",
}

DARK_TOKENS: dict[str, str] = {
    "bg_paper": "#161E1B",
    "bg_surface": "#1F2925",
    "ink_primary": "#EBF0EC",
    "ink_secondary": "#B6C2BA",
    "rule_hairline": "#32403A",
    "border_control": "#7B8A83",
    "accent_brand": "#9CB0FF",
    "detected_fg": "#FF9385",
    "review_fg": "#FFD466",
    "not_found_fg": "#AEBBB4",
}


def _srgb_channel_to_linear(channel: int) -> float:
    val = channel / 255.0
    return val / 12.92 if val <= 0.04045 else float(((val + 0.055) / 1.055) ** 2.4)


def relative_luminance(hex_color: str) -> float:
    clean = hex_color.strip().lstrip("#")
    if len(clean) != 6:
        raise ValueError(f"Expected 6-digit hex color, got {hex_color!r}")
    r = int(clean[0:2], 16)
    g = int(clean[2:4], 16)
    b = int(clean[4:6], 16)
    return (
        0.2126 * _srgb_channel_to_linear(r)
        + 0.7152 * _srgb_channel_to_linear(g)
        + 0.0722 * _srgb_channel_to_linear(b)
    )


def contrast_ratio(fg_hex: str, bg_hex: str) -> float:
    l1 = relative_luminance(fg_hex)
    l2 = relative_luminance(bg_hex)
    lighter, darker = max(l1, l2), min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)


def is_green_hue(hex_color: str) -> bool:
    """Return True if a color falls in a noticeable green hue band (forbidden on NOT_FOUND)."""
    clean = hex_color.strip().lstrip("#")
    r, g, b = (
        int(clean[0:2], 16) / 255.0,
        int(clean[2:4], 16) / 255.0,
        int(clean[4:6], 16) / 255.0,
    )
    hue, sat, _val = colorsys.rgb_to_hsv(r, g, b)
    deg = hue * 360.0
    return sat >= 0.18 and 75.0 <= deg <= 175.0


def audited_contrast_pairs() -> list[tuple[str, str, str, float]]:
    """Return (description, fg, bg, minimum_wcag_ratio) pairs for automated verification."""
    t = LIGHT_TOKENS
    d = DARK_TOKENS
    return [
        ("Tinta utama pada kertas (#F1F3EE)", t["ink_primary"], t["bg_paper"], 4.5),
        ("Tinta utama pada kertas sekunder (#E6EAE2)", t["ink_primary"], t["bg_paper_2"], 4.5),
        ("Tinta utama pada lembaran label (#FCFCF9)", t["ink_primary"], t["bg_surface"], 4.5),
        ("Teks sekunder pada kertas", t["ink_secondary"], t["bg_paper"], 4.5),
        ("Teks sekunder pada kertas sekunder", t["ink_secondary"], t["bg_paper_2"], 4.5),
        ("Teks sekunder pada lembaran label", t["ink_secondary"], t["bg_surface"], 4.5),
        (
            "Teks redup ('Alergen saya' tidak terpilih) pada kertas",
            t["ink_dim"],
            t["bg_paper"],
            4.5,
        ),
        (
            "Teks redup ('Alergen saya' tidak terpilih) pada kertas sekunder",
            t["ink_dim"],
            t["bg_paper_2"],
            4.5,
        ),
        ("Aksen kobalt pada kertas", t["accent_brand"], t["bg_paper"], 4.5),
        ("Aksen kobalt pada latar sorot (#E4E9FB)", t["accent_brand"], t["accent_tint"], 4.5),
        ("Tinta utama pada latar sorot (#E4E9FB)", t["ink_primary"], t["accent_tint"], 4.5),
        ("Teks tombol utama pada aksen kobalt", t["bg_surface"], t["accent_brand"], 4.5),
        ("Teks tombol utama saat hover (#1A319E)", t["bg_surface"], t["accent_brand_hover"], 4.5),
        ("Ikon & label Terdeteksi pada kertas", t["detected_fg"], t["bg_paper"], 4.5),
        ("Ikon & label Terdeteksi pada lembaran", t["detected_fg"], t["bg_surface"], 4.5),
        (
            "Teks lencana Terdeteksi pada latar lembut",
            t["detected_badge_fg"],
            t["detected_wash"],
            4.5,
        ),
        ("Ikon & garis Perlu dicek pada kertas", t["review_fg"], t["bg_paper"], 4.5),
        ("Ikon & garis Perlu dicek pada lembaran", t["review_fg"], t["bg_surface"], 4.5),
        ("Tinta utama pada lencana kuning (#FFE27A)", t["ink_primary"], t["review_pill_bg"], 4.5),
        ("Teks peringatan kualitas pada latar peringatan", t["warn_fg"], t["warn_bg"], 4.5),
        ("Ikon & teks Tidak ditemukan pada kertas", t["not_found_fg"], t["bg_paper"], 4.5),
        ("Ikon & teks Tidak ditemukan pada lembaran", t["not_found_fg"], t["bg_surface"], 4.5),
        ("Batas kontrol UI pada kertas (WCAG 1.4.11)", t["border_control"], t["bg_paper"], 3.0),
        ("Batas kontrol UI pada kertas sekunder", t["border_control"], t["bg_paper_2"], 3.0),
        ("Cincin fokus keyboard kobalt pada kertas", t["accent_brand"], t["bg_paper"], 3.0),
        ("Mode gelap cadangan: teks utama pada latar", d["ink_primary"], d["bg_paper"], 4.5),
        ("Mode gelap cadangan: teks sekunder pada latar", d["ink_secondary"], d["bg_paper"], 4.5),
        ("Mode gelap cadangan: Terdeteksi pada permukaan", d["detected_fg"], d["bg_surface"], 4.5),
        ("Mode gelap cadangan: Perlu dicek pada permukaan", d["review_fg"], d["bg_surface"], 4.5),
        (
            "Mode gelap cadangan: Tidak ditemukan pada permukaan",
            d["not_found_fg"],
            d["bg_surface"],
            4.5,
        ),
    ]


def build_css() -> str:
    """Return scoped CSS for `/pindai` with zero HTML-like sequences inside CSS comments."""
    t = LIGHT_TOKENS
    css_body = f"""
@font-face {{
    font-family: 'Archivo';
    src: url('/app/static/fonts/archivo-latin-variable.woff2') format('woff2');
    font-weight: 100 900;
    font-stretch: 62% 125%;
    font-style: normal;
    font-display: swap;
}}
@font-face {{
    font-family: 'IBM Plex Mono';
    src: url('/app/static/fonts/ibm-plex-mono-latin-400-normal.woff2') format('woff2');
    font-weight: 400;
    font-style: normal;
    font-display: swap;
}}
@font-face {{
    font-family: 'IBM Plex Mono';
    src: url('/app/static/fonts/ibm-plex-mono-latin-500-normal.woff2') format('woff2');
    font-weight: 500;
    font-style: normal;
    font-display: swap;
}}

:root {{
    --lc-paper: {t["bg_paper"]};
    --lc-paper-2: {t["bg_paper_2"]};
    --lc-surface: {t["bg_surface"]};
    --lc-ink: {t["ink_primary"]};
    --lc-ink-muted: {t["ink_secondary"]};
    --lc-ink-dim: {t["ink_dim"]};
    --lc-rule: {t["rule_hairline"]};
    --lc-border: {t["border_control"]};
    --lc-brand: {t["accent_brand"]};
    --lc-brand-hover: {t["accent_brand_hover"]};
    --lc-brand-tint: {t["accent_tint"]};
    --lc-detected: {t["detected_fg"]};
    --lc-detected-badge: {t["detected_badge_fg"]};
    --lc-detected-wash: {t["detected_wash"]};
    --lc-review: {t["review_fg"]};
    --lc-review-pill: {t["review_pill_bg"]};
    --lc-review-wash: {t["review_wash"]};
    --lc-neutral: {t["not_found_fg"]};
    --lc-neutral-wash: {t["not_found_wash"]};
    --lc-warn-bg: {t["warn_bg"]};
    --lc-warn-border: {t["warn_border"]};
    --lc-warn-fg: {t["warn_fg"]};
    --lc-sans: 'Archivo', 'Segoe UI', system-ui, sans-serif;
    --lc-mono: 'IBM Plex Mono', 'Cascadia Mono', Consolas, monospace;
    --t-fast: 140ms;
    --t-base: 240ms;
    --t-slow: 480ms;
    --ease-out: cubic-bezier(0.2, 0.7, 0.2, 1);
    --ease-inout: cubic-bezier(0.6, 0, 0.2, 1);
}}

.stApp {{
    background-color: var(--lc-paper);
    color: var(--lc-ink);
    font-family: var(--lc-sans);
}}

[data-testid="stHeader"] {{
    background-color: transparent;
}}

[data-testid="stSidebar"] {{
    display: none;
}}

[data-testid="stMainBlockContainer"],
.block-container {{
    max-width: 1200px;
    padding-top: 2.6rem !important;
    padding-bottom: 3.5rem;
}}

.lc-disp {{
    font-family: var(--lc-sans);
    font-stretch: 68%;
    font-weight: 800;
    font-variation-settings: "wdth" 68, "wght" 800;
    letter-spacing: -0.02em;
    color: var(--lc-ink);
    margin: 0;
}}

.lc-mono {{
    font-family: var(--lc-mono);
    font-size: 0.9em;
}}

/* Bespoke 24px geometric allergen pictograms via CSS mask + currentColor (L6 / A5) */
.lc-ico {{
    display: inline-block;
    width: 20px;
    height: 20px;
    flex-shrink: 0;
    background-color: currentColor;
    -webkit-mask-position: center;
    -webkit-mask-size: contain;
    -webkit-mask-repeat: no-repeat;
    mask-position: center;
    mask-size: contain;
    mask-repeat: no-repeat;
}}
.lc-ico-gluten {{
    -webkit-mask-image: url('/app/static/icons/allergen/gluten.svg');
    mask-image: url('/app/static/icons/allergen/gluten.svg');
}}
.lc-ico-telur {{
    -webkit-mask-image: url('/app/static/icons/allergen/telur.svg');
    mask-image: url('/app/static/icons/allergen/telur.svg');
}}
.lc-ico-ikan {{
    -webkit-mask-image: url('/app/static/icons/allergen/ikan.svg');
    mask-image: url('/app/static/icons/allergen/ikan.svg');
}}
.lc-ico-krustasea {{
    -webkit-mask-image: url('/app/static/icons/allergen/krustasea.svg');
    mask-image: url('/app/static/icons/allergen/krustasea.svg');
}}
.lc-ico-moluska {{
    -webkit-mask-image: url('/app/static/icons/allergen/moluska.svg');
    mask-image: url('/app/static/icons/allergen/moluska.svg');
}}
.lc-ico-kacang_tanah {{
    -webkit-mask-image: url('/app/static/icons/allergen/kacang_tanah.svg');
    mask-image: url('/app/static/icons/allergen/kacang_tanah.svg');
}}
.lc-ico-kedelai {{
    -webkit-mask-image: url('/app/static/icons/allergen/kedelai.svg');
    mask-image: url('/app/static/icons/allergen/kedelai.svg');
}}
.lc-ico-susu {{
    -webkit-mask-image: url('/app/static/icons/allergen/susu.svg');
    mask-image: url('/app/static/icons/allergen/susu.svg');
}}
.lc-ico-kacang_pohon {{
    -webkit-mask-image: url('/app/static/icons/allergen/kacang_pohon.svg');
    mask-image: url('/app/static/icons/allergen/kacang_pohon.svg');
}}
.lc-ico-sulfit {{
    -webkit-mask-image: url('/app/static/icons/allergen/sulfit.svg');
    mask-image: url('/app/static/icons/allergen/sulfit.svg');
}}

/* Accessible touch targets (>= 44px) and visible focus rings */
.stButton > button,
.stDownloadButton > button {{
    min-height: 48px;
    font-family: var(--lc-sans);
    font-size: 1rem;
    font-weight: 600;
    transition:
        transform var(--t-fast) var(--ease-out),
        background-color var(--t-fast) var(--ease-out);
}}
.stButton > button:active,
.stDownloadButton > button:active {{
    transform: scale(0.985);
}}
.stButton > button[kind="primary"] {{
    background-color: var(--lc-brand);
    border-color: var(--lc-brand);
    color: var(--lc-surface);
}}
.stButton > button[kind="primary"]:hover {{
    background-color: var(--lc-brand-hover);
    border-color: var(--lc-brand-hover);
    color: var(--lc-surface);
}}

a:focus-visible,
button:focus-visible,
[role="button"]:focus-visible,
input:focus-visible,
select:focus-visible,
summary:focus-visible,
[tabindex]:focus-visible {{
    outline: 3px solid var(--lc-brand) !important;
    outline-offset: 2px !important;
}}

/* Permanent 1-line top disclaimer strip + Cohesive Header (A11) */
.lc-top-strip {{
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    gap: 6px 8px;
    padding: 8px 14px;
    background-color: var(--lc-paper-2);
    border: 1px solid var(--lc-rule);
    border-radius: 4px;
    color: var(--lc-ink);
    font-size: 0.9rem;
    line-height: 1.4;
    margin-bottom: 0.75rem;
}}

.lc-shared-header {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 12px 24px;
    padding-bottom: 12px;
    margin-bottom: 1.25rem;
    border-bottom: 2px solid var(--lc-ink);
}}
.lc-brand-link {{
    display: inline-flex;
    align-items: center;
    gap: 10px;
    min-height: 44px;
    text-decoration: none !important;
    color: var(--lc-ink) !important;
}}
.lc-brand-word {{
    font-size: 28px;
    line-height: 1;
}}
.lc-header-links {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px 20px;
}}
.lc-nav-link {{
    display: inline-flex;
    align-items: center;
    min-height: 44px;
    padding: 6px 4px;
    color: var(--lc-brand) !important;
    font-weight: 600;
    font-size: 0.96rem;
    text-decoration: underline !important;
    text-underline-offset: 4px;
}}
.lc-nav-link:hover {{
    color: var(--lc-ink) !important;
}}

/* Guided 3-Step Stepper (A2: Foto -> Periksa -> Hasil) */
.lc-stepper {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    list-style: none;
    padding: 0;
    margin: 0 0 1.25rem 0;
}}
.lc-step-pill {{
    display: inline-flex;
    align-items: center;
    gap: 8px;
    min-height: 40px;
    padding: 6px 14px;
    border-radius: 999px;
    border: 1.5px solid var(--lc-rule);
    background-color: var(--lc-paper-2);
    color: var(--lc-ink-muted);
    font-size: 0.92rem;
    font-weight: 600;
}}
.lc-step-pill.is-done {{
    border-color: var(--lc-border);
    background-color: var(--lc-surface);
    color: var(--lc-ink);
}}
.lc-step-pill[aria-current="step"] {{
    border-color: var(--lc-brand);
    background-color: var(--lc-brand);
    color: var(--lc-surface);
}}
.lc-step-num {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 22px;
    height: 22px;
    border-radius: 50%;
    font-size: 0.8rem;
    font-weight: 700;
    background-color: rgba(19, 32, 27, 0.08);
}}
.lc-step-pill[aria-current="step"] .lc-step-num {{
    background-color: rgba(252, 252, 249, 0.22);
}}

/* Masthead & Empty-state copy */
.lc-masthead {{
    margin-bottom: 1.15rem;
}}
.lc-title {{
    font-size: clamp(2rem, 3.6vw, 3rem);
    line-height: 0.98;
    margin: 0 0 0.35rem 0;
}}
.lc-subtitle {{
    font-size: 1.04rem;
    line-height: 1.48;
    color: var(--lc-ink-muted);
    margin: 0;
    max-width: 66ch;
}}

/* Sample Gallery Cards (A1) */
.lc-sample-card {{
    background-color: var(--lc-surface);
    border: 1px solid var(--lc-border);
    border-radius: 6px;
    padding: 10px 12px;
    margin-bottom: 8px;
}}
.lc-sample-badge {{
    display: inline-block;
    font-size: 0.76rem;
    font-weight: 700;
    padding: 2px 7px;
    border-radius: 3px;
    background-color: var(--lc-brand-tint);
    color: var(--lc-brand);
    margin-bottom: 4px;
}}
.lc-sample-title {{
    font-weight: 700;
    font-size: 0.98rem;
    color: var(--lc-ink);
    margin: 0 0 4px 0;
}}
.lc-sample-desc {{
    font-size: 0.86rem;
    line-height: 1.4;
    color: var(--lc-ink-muted);
    margin: 0;
}}

/* Instant Quality Precheck Meters (A3) */
.lc-precheck-card {{
    background-color: var(--lc-surface);
    border: 1.5px solid var(--lc-ink);
    border-radius: 6px;
    padding: 16px 18px;
    margin-bottom: 1rem;
}}
.lc-meter-grid {{
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 10px;
    margin: 10px 0 12px 0;
}}
.lc-meter-item {{
    padding: 10px 12px;
    border-radius: 5px;
    border: 1px solid var(--lc-rule);
    background-color: var(--lc-paper);
}}
.lc-meter-item.is-warn {{
    background-color: var(--lc-warn-bg);
    border-color: var(--lc-warn-border);
}}
.lc-meter-label {{
    font-size: 0.82rem;
    font-weight: 700;
    color: var(--lc-ink-muted);
}}
.lc-meter-val {{
    font-size: 1rem;
    font-weight: 700;
    color: var(--lc-ink);
    margin-top: 2px;
}}
.lc-precheck-advice {{
    padding: 10px 12px;
    border-left: 3px solid var(--lc-brand);
    background-color: var(--lc-paper-2);
    border-radius: 3px;
    font-size: 0.95rem;
    color: var(--lc-ink);
    margin: 0;
}}
.lc-precheck-advice.is-warn {{
    border-left-color: var(--lc-warn-border);
    background-color: var(--lc-warn-bg);
    color: var(--lc-warn-fg);
}}

/* Processing Scanline Over Photo + CLS-0 Skeleton (A4) */
.lc-scan-photo-wrap {{
    position: relative;
    overflow: hidden;
    border: 1.5px solid var(--lc-ink);
    border-radius: 6px;
    background-color: var(--lc-surface);
    max-height: 320px;
}}
.lc-scan-photo-wrap img {{
    display: block;
    width: 100%;
    height: auto;
    object-fit: contain;
    max-height: 316px;
}}
.lc-scan-beam {{
    position: absolute;
    left: 0;
    right: 0;
    top: 0;
    height: 100%;
    pointer-events: none;
    background: linear-gradient(to bottom, rgba(35, 64, 199, 0) 0%, rgba(35, 64, 199, 0.14) 100%);
    border-bottom: 2.5px solid var(--lc-brand);
    animation: lcPhotoScan 2.6s var(--ease-inout) infinite;
}}
.lc-skeleton-box {{
    min-height: 316px;
    border: 1px solid var(--lc-rule);
    border-radius: 6px;
    background-color: var(--lc-surface);
    padding: 16px;
}}
.lc-skel-bar {{
    height: 18px;
    border-radius: 4px;
    background-color: var(--lc-paper-2);
    margin-bottom: 12px;
}}

@keyframes lcPhotoScan {{
    0% {{ transform: translateY(-95%); opacity: 0.9; }}
    85% {{ transform: translateY(0%); opacity: 0.95; }}
    100% {{ transform: translateY(0%); opacity: 0.2; }}
}}
@keyframes lcFadeUp {{
    from {{ opacity: 0; transform: translateY(8px); }}
    to {{ opacity: 1; transform: translateY(0); }}
}}

/* Quality & Warning Banner before results (S4 / A10) */
.lc-quality-banner {{
    background-color: var(--lc-warn-bg);
    border: 1.5px solid var(--lc-warn-border);
    border-radius: 5px;
    padding: 12px 16px;
    margin: 0.75rem 0 1.15rem 0;
    color: var(--lc-warn-fg);
    font-size: 0.95rem;
    line-height: 1.48;
}}
.lc-quality-title {{
    display: flex;
    align-items: center;
    gap: 8px;
    font-weight: 700;
    color: var(--lc-ink);
    margin-bottom: 4px;
}}
.lc-quality-list {{
    margin: 4px 0 0 22px;
    padding: 0;
}}

/* Interactive Bidirectional Result Viewer (A5) */
.lc-viewer-root {{
    margin-top: 0.5rem;
    margin-bottom: 1.25rem;
}}
.lc-v-chips {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 14px;
}}
.lc-v-chip {{
    display: inline-flex;
    align-items: center;
    gap: 7px;
    min-height: 44px;
    padding: 6px 13px;
    border-radius: 999px;
    border: 1.5px solid var(--lc-border);
    background-color: var(--lc-surface);
    color: var(--lc-ink);
    font-family: var(--lc-sans);
    font-size: 0.9rem;
    font-weight: 600;
    cursor: pointer;
    transition:
        transform var(--t-fast) var(--ease-out),
        background-color var(--t-fast) var(--ease-out),
        border-color var(--t-fast) var(--ease-out);
}}
.lc-v-chip:hover {{
    border-color: var(--lc-brand);
}}
.lc-v-chip:active {{
    transform: scale(0.98);
}}
.lc-v-chip.is-active,
.lc-v-chip[aria-pressed="true"] {{
    background-color: var(--lc-brand);
    border-color: var(--lc-brand);
    color: var(--lc-surface);
}}
.lc-v-chip-det {{ border-color: var(--lc-detected); }}
.lc-v-chip-rev {{ border-color: var(--lc-review); border-style: dashed; }}

.lc-v-grid {{
    display: grid;
    grid-template-columns: 1.02fr 0.98fr;
    gap: 28px;
    align-items: start;
}}
.lc-section-head-row {{
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: baseline;
    gap: 8px 14px;
    padding-bottom: 8px;
    margin-bottom: 10px;
    border-bottom: 2px solid var(--lc-ink);
}}
.lc-section-head {{
    font-size: 1.55rem;
    line-height: 1.05;
}}
.lc-why-link {{
    display: inline-flex;
    align-items: center;
    min-height: 36px;
    color: var(--lc-brand) !important;
    font-size: 0.88rem;
    font-weight: 600;
    text-decoration: underline !important;
    text-underline-offset: 3px;
}}

.lc-v-layer-seg {{
    display: inline-flex;
    flex-wrap: wrap;
    gap: 4px;
}}
.lc-v-layer-btn {{
    min-height: 44px;
    padding: 5px 10px;
    border: 1px solid var(--lc-border);
    border-radius: 5px;
    background-color: var(--lc-surface);
    color: var(--lc-ink);
    font-family: var(--lc-sans);
    font-size: 0.82rem;
    font-weight: 600;
    cursor: pointer;
}}
.lc-v-layer-btn.is-active,
.lc-v-layer-btn[aria-pressed="true"] {{
    background-color: var(--lc-brand);
    border-color: var(--lc-brand);
    color: var(--lc-surface);
}}

.lc-legend {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px 16px;
    align-items: center;
    padding: 4px 0 10px 0;
    font-size: 0.86rem;
    color: var(--lc-ink-muted);
}}
.lc-legend-item {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    color: var(--lc-ink);
    font-weight: 600;
}}

.lc-v-canvas-wrap {{
    position: relative;
    overflow: hidden;
    background-color: var(--lc-surface);
    border: 1.5px solid var(--lc-ink);
    border-radius: 5px;
    touch-action: none;
    cursor: grab;
}}
.lc-v-canvas-wrap:active {{
    cursor: grabbing;
}}
.lc-v-transform {{
    position: relative;
    transform-origin: center center;
    transition: transform var(--t-fast) var(--ease-out);
}}
.lc-v-img {{
    display: block;
    width: 100%;
    height: auto;
    user-select: none;
    pointer-events: none;
}}
.lc-v-svg {{
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
}}
.lc-v-box-group {{
    cursor: pointer;
}}

.lc-v-toolbar {{
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    margin-top: 8px;
}}
.lc-v-zoom-group,
.lc-v-nav-group {{
    display: inline-flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 6px;
}}
.lc-v-tool-btn {{
    min-height: 44px;
    min-width: 44px;
    padding: 6px 11px;
    border: 1px solid var(--lc-border);
    border-radius: 5px;
    background-color: var(--lc-surface);
    color: var(--lc-ink);
    font-family: var(--lc-sans);
    font-size: 0.86rem;
    font-weight: 600;
    cursor: pointer;
}}
.lc-v-tool-btn:hover {{
    border-color: var(--lc-brand);
    background-color: var(--lc-brand-tint);
}}
.lc-v-zoom-lbl {{
    font-size: 0.85rem;
    color: var(--lc-ink-muted);
    padding: 0 4px;
}}

/* Evidence Drawer (Laci bukti) */
.lc-v-drawer {{
    margin-top: 10px;
    padding: 12px 14px;
    background-color: var(--lc-surface);
    border: 1.5px solid var(--lc-ink);
    border-radius: 5px;
}}
.lc-v-drawer-empty {{
    margin: 0;
    font-size: 0.9rem;
    color: var(--lc-ink-muted);
}}
.lc-v-drawer-head {{
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    padding-bottom: 8px;
    margin-bottom: 8px;
    border-bottom: 1px solid var(--lc-rule);
}}
.lc-v-drawer-title {{
    font-size: 1rem;
    color: var(--lc-ink);
}}
.lc-v-drawer-grid {{
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 8px 14px;
    margin: 0;
}}
.lc-v-drawer-cell dt {{
    font-size: 0.78rem;
    font-weight: 700;
    color: var(--lc-ink-muted);
}}
.lc-v-drawer-cell dd {{
    margin: 2px 0 0 0;
    font-size: 0.92rem;
    color: var(--lc-ink);
}}

/* Status Ribbon Rows */
.lc-subkicker {{
    font-size: 0.78rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--lc-ink-muted);
    margin: 0.8rem 0 0.35rem 0;
}}
.lc-neutral-notice {{
    display: flex;
    align-items: flex-start;
    gap: 10px;
    padding: 12px 14px;
    background-color: var(--lc-neutral-wash);
    border: 1px solid var(--lc-rule);
    border-radius: 4px;
    color: var(--lc-ink);
    font-size: 0.95rem;
    line-height: 1.48;
    margin-bottom: 0.85rem;
}}
.lc-ribbon {{
    border-top: 1px solid var(--lc-rule);
    margin-bottom: 1rem;
}}
.lc-row {{
    display: grid;
    grid-template-columns: 22px 1fr auto;
    column-gap: 10px;
    row-gap: 3px;
    align-items: start;
    padding: 11px 6px;
    border-bottom: 1px solid var(--lc-rule);
    border-radius: 4px;
    animation: lcFadeUp var(--t-base) var(--ease-out) both;
    transition: background-color var(--t-fast) var(--ease-out);
}}
.lc-row-interactive {{
    cursor: pointer;
}}
.lc-row-interactive:hover,
.lc-row.is-active {{
    background-color: var(--lc-brand-tint);
}}
.lc-row-icon {{
    padding-top: 2px;
}}
.lc-row-name {{
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 1rem;
    font-weight: 600;
    color: var(--lc-ink);
    line-height: 1.32;
}}
.lc-row-name .lc-ico {{
    color: var(--lc-brand);
}}
.lc-row-reason {{
    grid-column: 2 / -1;
    font-size: 0.9rem;
    color: var(--lc-ink-muted);
    line-height: 1.45;
}}
.lc-code {{
    font-family: var(--lc-mono);
    font-size: 0.86rem;
    background-color: var(--lc-surface);
    border: 1px solid var(--lc-rule);
    padding: 1px 5px;
    border-radius: 3px;
    color: var(--lc-ink);
}}
.lc-prio-chip {{
    display: inline-block;
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    background-color: var(--lc-brand);
    color: var(--lc-surface);
    padding: 2px 6px;
    border-radius: 3px;
    margin-right: 6px;
}}

.lc-badge {{
    font-size: 0.76rem;
    font-weight: 700;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    padding: 3px 8px;
    border-radius: 3px;
    white-space: nowrap;
}}
.lc-badge-detected {{
    background-color: var(--lc-detected-wash);
    color: var(--lc-detected-badge);
    border: 1px solid var(--lc-detected);
}}
.lc-badge-review {{
    background-color: var(--lc-review-pill);
    color: var(--lc-ink);
    border: 1px solid var(--lc-review);
}}
.lc-badge-notfound {{
    background-color: transparent;
    color: var(--lc-neutral);
    border: 1px solid var(--lc-rule);
}}

/* Summary Copy Button & Action Strip (A8) */
.lc-copy-wrap {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 10px 14px;
    margin: 0.5rem 0;
}}
.lc-copy-btn {{
    min-height: 48px;
    padding: 10px 18px;
    border: 1.5px solid var(--lc-ink);
    border-radius: 6px;
    background-color: var(--lc-surface);
    color: var(--lc-ink);
    font-family: var(--lc-sans);
    font-size: 0.98rem;
    font-weight: 600;
    cursor: pointer;
    transition:
        transform var(--t-fast) var(--ease-out),
        background-color var(--t-fast) var(--ease-out);
}}
.lc-copy-btn:hover {{
    background-color: var(--lc-brand-tint);
    border-color: var(--lc-brand);
    color: var(--lc-brand);
}}
.lc-copy-btn:active {{
    transform: scale(0.98);
}}
.lc-copy-status {{
    font-size: 0.9rem;
    font-weight: 600;
    color: var(--lc-brand);
}}

/* Evidence List */
.lc-ev-list {{
    border-top: 1px solid var(--lc-rule);
    margin-top: 0.4rem;
    margin-bottom: 1rem;
}}
.lc-ev-item {{
    padding: 9px 2px;
    border-bottom: 1px solid var(--lc-rule);
    font-size: 0.92rem;
    line-height: 1.45;
}}
.lc-ev-top {{
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: 8px;
    flex-wrap: wrap;
}}
.lc-ev-cat {{
    font-weight: 600;
    color: var(--lc-ink);
}}
.lc-ev-score {{
    font-family: var(--lc-mono);
    font-size: 0.82rem;
    color: var(--lc-ink-muted);
}}
.lc-ev-match {{
    margin-top: 2px;
    color: var(--lc-ink-muted);
}}

/* Researcher Mode Warning Banner (A7) */
.lc-researcher-warn {{
    padding: 10px 14px;
    background-color: var(--lc-warn-bg);
    border-left: 4px solid var(--lc-warn-border);
    border-radius: 4px;
    color: var(--lc-warn-fg);
    font-size: 0.9rem;
    margin-bottom: 10px;
}}

/* Footer Disclaimer */
.lc-footer {{
    margin-top: 2.5rem;
    padding-top: 1.25rem;
    border-top: 2px solid var(--lc-ink);
    font-size: 0.88rem;
    line-height: 1.55;
    color: var(--lc-ink-muted);
}}
.lc-footer strong {{
    color: var(--lc-ink);
}}

/* Mobile: stack Status Penapisan Alergen BEFORE Photo per FR-APP-03 */
@media (max-width: 920px) {{
    .lc-v-grid {{
        display: flex;
        flex-direction: column-reverse;
    }}
    .lc-meter-grid,
    .lc-v-drawer-grid {{
        grid-template-columns: 1fr;
    }}
    .lc-row {{
        grid-template-columns: 22px 1fr;
    }}
    .lc-badge {{
        grid-column: 2;
        justify-self: start;
        margin-top: 2px;
    }}
}}

@media (prefers-reduced-motion: reduce) {{
    .lc-row,
    .lc-scan-beam,
    .lc-v-transform {{
        animation: none !important;
        transition: none !important;
    }}
}}
"""
    return inline_static_assets(f"<style>{css_body}</style>")
