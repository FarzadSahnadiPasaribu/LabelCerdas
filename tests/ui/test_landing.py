"""Automated verification for the LabelCerdas Landing Page & multipage integration (Step L4)."""

from __future__ import annotations

import re
import sys
from html.parser import HTMLParser
from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from app.ui.landing import (  # noqa: E402
    LANDING_CSS_PATH,
    LANDING_HTML_PATH,
    LANDING_TOKENS,
)
from app.ui.theme import contrast_ratio, is_green_hue  # noqa: E402

from labelcerdas.constants import DISCLAIMER_TEXT, NO_ALLERGEN_MESSAGE  # noqa: E402

APP_MAIN = REPO_ROOT / "app" / "main.py"
APP_STATIC_DIR = REPO_ROOT / "app" / "static"

# Word-boundary forbidden patterns (Prompt §0.3: word boundaries so 'halaman' is allowed).
_FORBIDDEN_WORD_RE = re.compile(
    r"\b(?:aman|keamanan)\b|\bbebas\s+alergen\b|\btidak\s+mengandung\s+alergen\b",
    re.IGNORECASE,
)


class _LandingDomParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.h1_count = 0
        self.landmarks: set[str] = set()
        self.ids: set[str] = set()
        self.hrefs: list[str] = []
        self.srcs: list[str] = []
        self.text_chunks: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = dict(attrs)
        if tag == "h1":
            self.h1_count += 1
        if tag in ("header", "main", "nav", "footer"):
            self.landmarks.add(tag)
        el_id = attr_map.get("id")
        if el_id:
            self.ids.add(el_id)
        href = attr_map.get("href")
        if href is not None:
            self.hrefs.append(href)
        src = attr_map.get("src")
        if src is not None:
            self.srcs.append(src)

    def handle_data(self, data: str) -> None:
        if data.strip():
            self.text_chunks.append(data)


def _parse_landing() -> _LandingDomParser:
    parser = _LandingDomParser()
    parser.feed(LANDING_HTML_PATH.read_text(encoding="utf-8"))
    return parser


def _scrub_approved(text: str) -> str:
    low = text.lower()
    low = low.replace(DISCLAIMER_TEXT.lower(), " ")
    low = low.replace(NO_ALLERGEN_MESSAGE.lower(), " ")
    low = low.replace("bukan jaminan produk bebas alergen", " ")
    return low


def test_landing_has_single_h1_and_semantic_landmarks() -> None:
    dom = _parse_landing()
    assert dom.h1_count == 1, f"Expected exactly 1 <h1>, got {dom.h1_count}"
    assert {"header", "main", "nav", "footer"} <= dom.landmarks


def test_landing_contains_verbatim_disclaimer_in_footer() -> None:
    raw = LANDING_HTML_PATH.read_text(encoding="utf-8")
    footer_match = re.search(r"<footer\b.*?</footer>", raw, flags=re.DOTALL | re.IGNORECASE)
    assert footer_match is not None, "Missing <footer> landmark"
    footer_norm = " ".join(footer_match.group(0).split())
    assert DISCLAIMER_TEXT in footer_norm


def test_landing_contains_no_forbidden_words_word_boundary() -> None:
    dom = _parse_landing()
    full_text = " ".join(dom.text_chunks)
    scrubbed = _scrub_approved(full_text)
    hits = _FORBIDDEN_WORD_RE.findall(scrubbed)
    assert not hits, f"Forbidden terms found on landing page: {hits}"
    # Confirm word-boundary rule does not false-positive on ordinary words like 'halaman'
    assert "halaman" in full_text.lower()


def test_landing_internal_links_and_zero_external_assets() -> None:
    dom = _parse_landing()
    valid_routes = {"/", "/pindai"}
    assert dom.hrefs, "Expected navigation links on landing page"

    for href in dom.hrefs:
        assert not href.startswith(("http://", "https://", "//")), (
            f"External href forbidden: {href}"
        )
        if href.startswith("#"):
            target_id = href[1:]
            assert target_id in dom.ids, f"Broken anchor link {href} (missing id={target_id!r})"
        else:
            assert href in valid_routes, f"Unknown internal route {href!r}"

    assert "/pindai" in dom.hrefs

    for src in dom.srcs:
        assert src.startswith("/app/static/"), f"Asset src must be self-hosted: {src!r}"
        rel = src.removeprefix("/app/static/")
        assert (APP_STATIC_DIR / rel).is_file(), f"Missing static asset file: {rel}"

    css = LANDING_CSS_PATH.read_text(encoding="utf-8")
    # Guard against HTML-like '<tag' sequences in CSS comments that cause DOMPurify to drop <style>
    assert not re.search(r"<[/!a-zA-Z]", css), "CSS must not contain '<tag' sequences"
    for url in re.findall(r"url\(['\"]?([^'\")]+)['\"]?\)", css):
        assert not url.startswith(("http://", "https://", "//")), f"External CSS url: {url}"
        if url.startswith("/app/static/"):
            rel = url.removeprefix("/app/static/")
            assert (APP_STATIC_DIR / rel).is_file(), f"Missing CSS font/asset file: {rel}"


def test_landing_status_not_found_is_not_green_and_contrast_passes() -> None:
    t = LANDING_TOKENS
    assert not is_green_hue(t["not_found_fg"])
    nf_svg = (APP_STATIC_DIR / "icons" / "status-not-found.svg").read_text(encoding="utf-8")
    assert "polyline" not in nf_svg.lower()  # no checkmark

    pairs = [
        (t["ink"], t["paper"], 4.5),
        (t["ink"], t["paper_2"], 4.5),
        (t["ink"], t["label_sheet"], 4.5),
        (t["ink_2"], t["paper"], 4.5),
        (t["ink_2"], t["paper_2"], 4.5),
        (t["cobalt"], t["paper"], 4.5),
        (t["label_sheet"], t["cobalt"], 4.5),
        (t["paper"], t["dark_band"], 4.5),
        (t["dark_band_muted"], t["dark_band"], 4.5),
        (t["paper"], t["ink"], 4.5),
        (t["footer_muted"], t["ink"], 4.5),
        (t["detected_fg"], t["paper"], 4.5),
        (t["ink"], t["detected_bg"], 4.5),
        (t["review_fg"], t["paper"], 4.5),
        (t["ink"], t["review_bg"], 4.5),
        (t["not_found_fg"], t["paper"], 4.5),
        (t["not_found_fg"], t["paper_2"], 4.5),
        (t["border_ui"], t["paper"], 3.0),
        (t["border_ui"], t["paper_2"], 3.0),
    ]
    for fg, bg, req in pairs:
        ratio = contrast_ratio(fg, bg)
        assert ratio >= req, f"{fg} on {bg} contrast {ratio:.2f}:1 < {req}:1"


@pytest.mark.filterwarnings("ignore::UserWarning")
def test_apptest_loads_both_landing_and_scanner_pages() -> None:
    st.cache_resource.clear()
    at = AppTest.from_file(str(APP_MAIN), default_timeout=20)
    at.run()
    assert not at.exception
    assert len(at.html) >= 2
    combined_html = "\n".join(h.value for h in at.html)
    assert "lc-landing-root" in combined_html
    assert DISCLAIMER_TEXT in " ".join(combined_html.split())

    # Navigate to /pindai scanner page
    at.switch_page("pages/pindai.py").run()
    assert not at.exception
    rendered_all = "\n".join([*(m.value for m in at.markdown), *(h.value for h in at.html)])
    assert 'href="/"' in rendered_all
    assert "Kembali ke beranda" in rendered_all
    assert DISCLAIMER_TEXT in rendered_all
