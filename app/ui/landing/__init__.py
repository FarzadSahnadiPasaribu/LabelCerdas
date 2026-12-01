"""Static landing page loader for LabelCerdas (zero OCR or analysis imports)."""

from __future__ import annotations

from pathlib import Path

import streamlit as st

from app.ui.assets import inline_static_assets

LANDING_DIR = Path(__file__).resolve().parent
LANDING_CSS_PATH = LANDING_DIR / "landing.css"
LANDING_HTML_PATH = LANDING_DIR / "landing.html"

# Exposed token map for automated WCAG contrast & non-green tests.
LANDING_TOKENS: dict[str, str] = {
    "paper": "#F1F3EE",
    "paper_2": "#E6EAE2",
    "label_sheet": "#FCFCF9",
    "ink": "#13201B",
    "ink_2": "#44514B",
    "ink_dim": "#4E5B55",
    "rule": "#C5CDC2",
    "border_ui": "#6E7A73",
    "cobalt": "#2340C7",
    "cobalt_hover": "#1A319E",
    "cobalt_tint": "#E4E9FB",
    "dark_band": "#0E1B4D",
    "dark_band_muted": "#C9D2EA",
    "footer_muted": "#C4CEC8",
    "detected_fg": "#B3261A",
    "detected_bg": "#FFD3C8",
    "review_fg": "#7A4F00",
    "review_bg": "#FFE27A",
    "review_icon_fill": "#FFD23F",
    "not_found_fg": "#55605A",
}


def render_landing_page() -> None:
    """Inject scoped landing styles and interactive HTML (`unsafe_allow_javascript=True`).

    Safety note (documented in `docs/DECISIONS.md`): `LANDING_HTML_PATH` is a static
    repository-authored template that loads `/app/static/landing/landing.js`. Never
    interpolate user input, query parameters, or OCR strings into this HTML.
    """
    css_text = inline_static_assets(LANDING_CSS_PATH.read_text(encoding="utf-8"))
    html_text = inline_static_assets(LANDING_HTML_PATH.read_text(encoding="utf-8"))
    st.html(f"<style>{css_text}</style>")
    st.html(html_text, unsafe_allow_javascript=True)
