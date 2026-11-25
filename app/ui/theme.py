"""Design tokens, WCAG 2.1 contrast math, and minimal scoped CSS for LabelCerdas UI."""

from __future__ import annotations

import colorsys

# Warm Editorial Label Instrument tokens (no pure #000000 or #FFFFFF; zero green on NOT_FOUND).
LIGHT_TOKENS: dict[str, str] = {
    "bg_paper": "#F7F4EE",
    "bg_surface": "#FBF9F5",
    "ink_primary": "#1F2430",
    "ink_secondary": "#4A5160",
    "rule_hairline": "#E2DDD3",
    "border_control": "#888276",
    "accent_brand": "#2B3A67",
    "accent_brand_hover": "#1E2A4F",
    "detected_fg": "#B3361E",
    "detected_badge_fg": "#9E2B16",
    "detected_wash": "#F9EAE6",
    "review_fg": "#7D5006",
    "review_pill_bg": "#E9B949",
    "review_wash": "#FBF2DC",
    "not_found_fg": "#545B68",
    "not_found_wash": "#EFECE4",
    "warn_bg": "#FBF2DC",
    "warn_border": "#7D5006",
    "warn_fg": "#5E3B02",
}

DARK_TOKENS: dict[str, str] = {
    "bg_paper": "#1C2026",
    "bg_surface": "#242932",
    "ink_primary": "#EAE5DC",
    "ink_secondary": "#B4B9C4",
    "rule_hairline": "#343B47",
    "border_control": "#7D8594",
    "accent_brand": "#9BB1EE",
    "detected_fg": "#F0826C",
    "review_fg": "#ECC05F",
    "not_found_fg": "#ABB2BF",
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
    r, g, b = int(clean[0:2], 16) / 255.0, int(clean[2:4], 16) / 255.0, int(clean[4:6], 16) / 255.0
    hue, sat, _val = colorsys.rgb_to_hsv(r, g, b)
    deg = hue * 360.0
    return sat >= 0.18 and 75.0 <= deg <= 175.0


def audited_contrast_pairs() -> list[tuple[str, str, str, float]]:
    """Return (description, fg, bg, minimum_wcag_ratio) pairs for automated verification."""
    t = LIGHT_TOKENS
    d = DARK_TOKENS
    return [
        ("Tinta utama pada kertas hangat", t["ink_primary"], t["bg_paper"], 4.5),
        ("Tinta utama pada permukaan panel", t["ink_primary"], t["bg_surface"], 4.5),
        ("Teks sekunder pada kertas hangat", t["ink_secondary"], t["bg_paper"], 4.5),
        ("Teks sekunder pada permukaan panel", t["ink_secondary"], t["bg_surface"], 4.5),
        ("Aksen biru tinta pada kertas", t["accent_brand"], t["bg_paper"], 4.5),
        ("Teks tombol utama pada aksen biru tinta", t["bg_surface"], t["accent_brand"], 4.5),
        ("Ikon & label Terdeteksi pada kertas", t["detected_fg"], t["bg_paper"], 4.5),
        ("Ikon & label Terdeteksi pada permukaan", t["detected_fg"], t["bg_surface"], 4.5),
        (
            "Teks lencana Terdeteksi pada latar lembut",
            t["detected_badge_fg"],
            t["detected_wash"],
            4.5,
        ),
        ("Ikon & garis Perlu dicek pada kertas", t["review_fg"], t["bg_paper"], 4.5),
        ("Ikon & garis Perlu dicek pada permukaan", t["review_fg"], t["bg_surface"], 4.5),
        ("Tinta utama pada lencana oker (#E9B949)", t["ink_primary"], t["review_pill_bg"], 4.5),
        ("Teks peringatan kualitas pada latar peringatan", t["warn_fg"], t["warn_bg"], 4.5),
        ("Ikon & teks Tidak ditemukan pada kertas", t["not_found_fg"], t["bg_paper"], 4.5),
        ("Ikon & teks Tidak ditemukan pada permukaan", t["not_found_fg"], t["bg_surface"], 4.5),
        ("Batas kontrol UI pada kertas (WCAG 1.4.11)", t["border_control"], t["bg_paper"], 3.0),
        ("Cincin fokus keyboard pada kertas", t["accent_brand"], t["bg_paper"], 3.0),
        ("Mode gelap opsional: teks utama pada latar", d["ink_primary"], d["bg_paper"], 4.5),
        ("Mode gelap opsional: teks sekunder pada latar", d["ink_secondary"], d["bg_paper"], 4.5),
        ("Mode gelap opsional: Terdeteksi pada permukaan", d["detected_fg"], d["bg_surface"], 4.5),
        ("Mode gelap opsional: Perlu dicek pada permukaan", d["review_fg"], d["bg_surface"], 4.5),
        (
            "Mode gelap opsional: Tidak ditemukan pada permukaan",
            d["not_found_fg"],
            d["bg_surface"],
            4.5,
        ),
    ]


def build_css() -> str:
    """Return minimal, scoped CSS using custom properties (no wildcard font resets)."""
    t = LIGHT_TOKENS
    return f"""
<style>
@font-face {{
    font-family: 'Fraunces';
    src: url('app/static/fonts/fraunces-latin-600-normal.woff2') format('woff2');
    font-weight: 600;
    font-style: normal;
    font-display: swap;
}}
@font-face {{
    font-family: 'Fraunces';
    src: url('app/static/fonts/fraunces-latin-700-normal.woff2') format('woff2');
    font-weight: 700;
    font-style: normal;
    font-display: swap;
}}
@font-face {{
    font-family: 'Instrument Sans';
    src: url('app/static/fonts/instrument-sans-latin-400-normal.woff2') format('woff2');
    font-weight: 400;
    font-style: normal;
    font-display: swap;
}}
@font-face {{
    font-family: 'Instrument Sans';
    src: url('app/static/fonts/instrument-sans-latin-500-normal.woff2') format('woff2');
    font-weight: 500;
    font-style: normal;
    font-display: swap;
}}
@font-face {{
    font-family: 'Instrument Sans';
    src: url('app/static/fonts/instrument-sans-latin-600-normal.woff2') format('woff2');
    font-weight: 600;
    font-style: normal;
    font-display: swap;
}}
@font-face {{
    font-family: 'Instrument Sans';
    src: url('app/static/fonts/instrument-sans-latin-700-normal.woff2') format('woff2');
    font-weight: 700;
    font-style: normal;
    font-display: swap;
}}
@font-face {{
    font-family: 'JetBrains Mono';
    src: url('app/static/fonts/jetbrains-mono-latin-400-normal.woff2') format('woff2');
    font-weight: 400;
    font-style: normal;
    font-display: swap;
}}
@font-face {{
    font-family: 'JetBrains Mono';
    src: url('app/static/fonts/jetbrains-mono-latin-500-normal.woff2') format('woff2');
    font-weight: 500;
    font-style: normal;
    font-display: swap;
}}

:root {{
    --lc-paper: {t["bg_paper"]};
    --lc-surface: {t["bg_surface"]};
    --lc-ink: {t["ink_primary"]};
    --lc-ink-muted: {t["ink_secondary"]};
    --lc-rule: {t["rule_hairline"]};
    --lc-border: {t["border_control"]};
    --lc-brand: {t["accent_brand"]};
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
    --lc-serif: 'Fraunces', Georgia, Cambria, serif;
    --lc-sans: 'Instrument Sans', 'Segoe UI', system-ui, sans-serif;
    --lc-mono: 'JetBrains Mono', 'Cascadia Mono', Consolas, monospace;
}}

.stApp {{
    background-color: var(--lc-paper);
    color: var(--lc-ink);
    font-family: var(--lc-sans);
}}

[data-testid="stHeader"] {{
    background-color: var(--lc-paper);
}}

[data-testid="stMainBlockContainer"],
.block-container {{
    max-width: 1120px;
    padding-top: 4.5rem !important;
    padding-bottom: 3rem;
}}

/* Accessible touch targets (>= 44px) and visible keyboard focus ring */
.stButton > button,
.stDownloadButton > button {{
    min-height: 48px;
    font-family: var(--lc-sans);
    font-size: 1rem;
    font-weight: 600;
    letter-spacing: 0.005em;
}}
.stButton > button[kind="primary"] {{
    background-color: var(--lc-brand);
    border-color: var(--lc-brand);
    color: var(--lc-surface);
}}
.stButton > button[kind="primary"]:hover {{
    background-color: {t["accent_brand_hover"]};
    border-color: {t["accent_brand_hover"]};
    color: var(--lc-surface);
}}

button:focus-visible,
[role="button"]:focus-visible,
input:focus-visible,
select:focus-visible,
summary:focus-visible {{
    outline: 2px solid var(--lc-brand) !important;
    outline-offset: 2px !important;
}}

/* Back-to-home link on /pindai */
.lc-back-nav {{
    margin-bottom: 0.5rem;
}}
.lc-back-home {{
    display: inline-flex;
    align-items: center;
    min-height: 44px;
    padding: 4px 2px;
    font-family: var(--lc-sans);
    font-size: 0.92rem;
    font-weight: 600;
    color: var(--lc-brand) !important;
    text-decoration: underline !important;
    text-underline-offset: 4px;
}}
.lc-back-home:hover {{
    color: var(--lc-ink) !important;
}}

/* Permanent 1-line top disclaimer strip (cannot be dismissed) */
.lc-top-strip {{
    display: flex;
    align-items: baseline;
    gap: 8px;
    padding: 8px 12px;
    background-color: var(--lc-surface);
    border-top: 1px solid var(--lc-rule);
    border-bottom: 1px solid var(--lc-rule);
    color: var(--lc-ink-muted);
    font-family: var(--lc-sans);
    font-size: 0.875rem;
    line-height: 1.4;
    margin-bottom: 1.5rem;
}}
.lc-top-strip strong {{
    color: var(--lc-ink);
    font-weight: 600;
    white-space: nowrap;
}}

/* Editorial header */
.lc-masthead {{
    margin-bottom: 1.75rem;
    padding-bottom: 1.1rem;
    border-bottom: 1.5px solid var(--lc-ink);
}}
.lc-kicker {{
    font-family: var(--lc-sans);
    font-size: 0.78rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.09em;
    color: var(--lc-ink-muted);
    margin-bottom: 0.25rem;
}}
.lc-title {{
    font-family: var(--lc-serif);
    font-size: clamp(1.85rem, 3.2vw, 2.45rem);
    font-weight: 700;
    letter-spacing: -0.025em;
    line-height: 1.12;
    color: var(--lc-ink);
    margin: 0 0 0.35rem 0;
}}
.lc-subtitle {{
    font-family: var(--lc-sans);
    font-size: 1.02rem;
    line-height: 1.45;
    color: var(--lc-ink-muted);
    margin: 0;
    max-width: 62ch;
}}

/* Concise photo tips strip */
.lc-tips {{
    display: flex;
    flex-wrap: wrap;
    gap: 6px 18px;
    padding: 10px 0 6px 0;
    color: var(--lc-ink-muted);
    font-family: var(--lc-sans);
    font-size: 0.9rem;
}}
.lc-tips span::before {{
    content: "• ";
    color: var(--lc-brand);
    font-weight: 700;
}}

/* Section headings with editorial rhythm */
.lc-section-head {{
    font-family: var(--lc-serif);
    font-size: 1.3rem;
    font-weight: 600;
    letter-spacing: -0.015em;
    color: var(--lc-ink);
    margin: 0.25rem 0 0.65rem 0;
    padding-bottom: 0.4rem;
    border-bottom: 1px solid var(--lc-ink);
}}
.lc-subkicker {{
    font-family: var(--lc-sans);
    font-size: 0.78rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--lc-ink-muted);
    margin: 1.1rem 0 0.35rem 0;
}}

/* Pre-result image quality alert (S4: shown BEFORE results when quality is poor) */
.lc-quality-banner {{
    background-color: var(--lc-warn-bg);
    border: 1px solid var(--lc-warn-border);
    border-radius: 4px;
    padding: 12px 16px;
    margin: 1.25rem 0 1.5rem 0;
    color: var(--lc-warn-fg);
    font-family: var(--lc-sans);
    font-size: 0.96rem;
    line-height: 1.5;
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
    margin: 4px 0 0 24px;
    padding: 0;
}}

/* Neutral empty-detection notice (S1: never green, never reassuring) */
.lc-neutral-notice {{
    display: flex;
    align-items: flex-start;
    gap: 10px;
    padding: 12px 14px;
    background-color: var(--lc-neutral-wash);
    border: 1px solid var(--lc-rule);
    border-radius: 4px;
    color: var(--lc-ink);
    font-family: var(--lc-sans);
    font-size: 0.96rem;
    line-height: 1.48;
    margin-bottom: 0.9rem;
}}

/* Editorial status ribbon: hairline-divided rows, NOT stacked rounded cards */
.lc-ribbon {{
    border-top: 1px solid var(--lc-rule);
    margin-bottom: 1.5rem;
}}
.lc-row {{
    display: grid;
    grid-template-columns: 24px 1fr auto;
    column-gap: 12px;
    row-gap: 3px;
    align-items: start;
    padding: 12px 4px;
    border-bottom: 1px solid var(--lc-rule);
    font-family: var(--lc-sans);
    animation: lcFadeUp 190ms cubic-bezier(0.16, 1, 0.3, 1) both;
}}
.lc-row-icon {{
    padding-top: 2px;
    display: flex;
    align-items: center;
    justify-content: center;
}}
.lc-row-name {{
    font-size: 1.02rem;
    font-weight: 600;
    color: var(--lc-ink);
    line-height: 1.35;
}}
.lc-row-reason {{
    grid-column: 2 / -1;
    font-size: 0.92rem;
    color: var(--lc-ink-muted);
    line-height: 1.45;
}}
.lc-code {{
    font-family: var(--lc-mono);
    font-size: 0.85rem;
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
    letter-spacing: 0.06em;
    text-transform: uppercase;
    background-color: var(--lc-brand);
    color: var(--lc-surface);
    padding: 2px 6px;
    border-radius: 3px;
    margin-right: 6px;
    vertical-align: middle;
}}

/* Status badges: distinct contrast-verified tokens, never green */
.lc-badge {{
    font-family: var(--lc-sans);
    font-size: 0.78rem;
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

/* Image legend matching SVG shapes */
.lc-legend {{
    display: flex;
    flex-wrap: wrap;
    gap: 10px 18px;
    align-items: center;
    padding: 8px 0 10px 0;
    border-bottom: 1px solid var(--lc-rule);
    margin-bottom: 12px;
    font-family: var(--lc-sans);
    font-size: 0.86rem;
    color: var(--lc-ink-muted);
}}
.lc-legend-item {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    color: var(--lc-ink);
    font-weight: 500;
}}

/* Evidence row list (replaces cramped mobile spreadsheet) */
.lc-ev-list {{
    border-top: 1px solid var(--lc-rule);
    margin-top: 0.5rem;
    margin-bottom: 1.5rem;
}}
.lc-ev-item {{
    padding: 10px 2px;
    border-bottom: 1px solid var(--lc-rule);
    font-family: var(--lc-sans);
    font-size: 0.93rem;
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
    font-variant-numeric: tabular-nums;
    font-size: 0.84rem;
    color: var(--lc-ink-muted);
}}
.lc-ev-match {{
    margin-top: 3px;
    color: var(--lc-ink-muted);
}}

/* Signature single motion: scanline overlay while OCR processes (transform + opacity only) */
.lc-scan-wrap {{
    position: relative;
    overflow: hidden;
    border: 1px solid var(--lc-rule);
    border-radius: 4px;
    background-color: var(--lc-surface);
    padding: 14px 16px;
    margin: 0.75rem 0 1rem 0;
}}
.lc-scan-beam {{
    position: absolute;
    left: 0;
    right: 0;
    top: 0;
    height: 2px;
    background-color: var(--lc-brand);
    opacity: 0.85;
    animation: lcScanBeam 1.6s cubic-bezier(0.37, 0, 0.63, 1) infinite;
}}
@keyframes lcScanBeam {{
    0% {{ transform: translateY(0px); opacity: 0.25; }}
    50% {{ transform: translateY(44px); opacity: 0.9; }}
    100% {{ transform: translateY(0px); opacity: 0.25; }}
}}
@keyframes lcFadeUp {{
    from {{ opacity: 0; transform: translateY(6px); }}
    to {{ opacity: 1; transform: translateY(0); }}
}}

/* Mobile (max-width 899px): stack Status Ribbon BEFORE Highlighted Image to preserve FR-APP-03 */
@media (max-width: 899px) {{
    .st-key-lc_results_split > div[data-testid="stHorizontalBlock"] {{
        flex-direction: column-reverse;
    }}
    .lc-top-strip {{
        flex-direction: column;
        gap: 2px;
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

/* Permanent footer with full verbatim FR-OUT-03 disclaimer */
.lc-footer {{
    margin-top: 2.75rem;
    padding-top: 1.25rem;
    border-top: 1.5px solid var(--lc-ink);
    font-family: var(--lc-sans);
    font-size: 0.88rem;
    line-height: 1.55;
    color: var(--lc-ink-muted);
}}
.lc-footer strong {{
    color: var(--lc-ink);
}}

/* Strict respect for prefers-reduced-motion */
@media (prefers-reduced-motion: reduce) {{
    .lc-row,
    .lc-scan-beam {{
        animation: none !important;
        transition: none !important;
    }}
}}
</style>
"""
