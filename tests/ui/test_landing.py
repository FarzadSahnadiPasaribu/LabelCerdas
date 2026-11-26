"""Automated verification for the LabelCerdas Interactive Landing Page (Steps L4 & I2)."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from app.ui.icons import ALLERGEN_ICON_BODIES  # noqa: E402
from app.ui.landing import (  # noqa: E402
    LANDING_CSS_PATH,
    LANDING_HTML_PATH,
    LANDING_TOKENS,
)
from app.ui.landing.build_data import (  # noqa: E402
    build_demo_payload,
    build_lexicon_payload,
    classify_demo_span,
    serialize_json,
)
from app.ui.theme import contrast_ratio, is_green_hue  # noqa: E402

from labelcerdas.constants import DISCLAIMER_TEXT, NO_ALLERGEN_MESSAGE  # noqa: E402
from labelcerdas.match.weighted import weighted_similarity  # noqa: E402

APP_MAIN = REPO_ROOT / "app" / "main.py"
APP_STATIC_DIR = REPO_ROOT / "app" / "static"
LANDING_JS_PATH = APP_STATIC_DIR / "landing" / "landing.js"
LEXICON_JSON_APP = APP_STATIC_DIR / "landing" / "lexicon.json"
LEXICON_JSON_ROOT = REPO_ROOT / "static" / "landing" / "lexicon.json"
DEMO_JSON_APP = APP_STATIC_DIR / "landing" / "demo.json"

# Word-boundary forbidden patterns (Prompt §1.2: word boundaries so 'halaman' is allowed).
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


def test_landing_contains_no_forbidden_words_across_html_js_and_json() -> None:
    dom = _parse_landing()
    html_text = " ".join(dom.text_chunks)
    js_text = LANDING_JS_PATH.read_text(encoding="utf-8")
    demo_text = DEMO_JSON_APP.read_text(encoding="utf-8")
    lex_text = LEXICON_JSON_APP.read_text(encoding="utf-8")

    for label, blob in (
        ("landing.html", html_text),
        ("landing.js", js_text),
        ("demo.json", demo_text),
        ("lexicon.json", lex_text),
    ):
        hits = _FORBIDDEN_WORD_RE.findall(_scrub_approved(blob))
        assert not hits, f"Forbidden terms found in {label}: {hits}"

    assert "halaman" in html_text.lower()


def test_landing_internal_links_assets_and_js_budget() -> None:
    dom = _parse_landing()
    valid_routes = {"/", "/pindai"}
    allowed_query_keys = {"contoh", "alergen"}
    assert dom.hrefs, "Expected navigation links on landing page"

    for href in dom.hrefs:
        assert not href.startswith(("http://", "https://", "//")), (
            f"External href forbidden: {href}"
        )
        if href.startswith("#"):
            target_id = href[1:]
            assert target_id in dom.ids, f"Broken anchor link {href} (missing id={target_id!r})"
        else:
            parsed = urlparse(href)
            assert parsed.path in valid_routes, f"Unknown internal route {href!r}"
            qs = parse_qs(parsed.query)
            assert set(qs.keys()) <= allowed_query_keys, f"Unexpected query keys in {href!r}"

    assert "/pindai" in dom.hrefs
    assert "/pindai?contoh=1" in dom.hrefs

    for src in dom.srcs:
        assert src.startswith("/app/static/"), f"Asset src must be self-hosted: {src!r}"
        rel = src.removeprefix("/app/static/")
        assert (APP_STATIC_DIR / rel).is_file(), f"Missing static asset file: {rel}"

    # Verify JS custom budget <= 30 KB raw and zero raw scroll event listeners
    js_bytes = LANDING_JS_PATH.read_bytes()
    assert len(js_bytes) <= 30 * 1024, f"landing.js exceeds 30 KB budget: {len(js_bytes)} B"
    js_src = js_bytes.decode("utf-8")
    assert not re.search(r"addEventListener\(\s*['\"]scroll['\"]", js_src), (
        "Raw scroll listener forbidden (use IntersectionObserver / animation-timeline)"
    )

    # Verify all 10 allergen SVG pictograms exist
    assert len(ALLERGEN_ICON_BODIES) == 10
    for key in ALLERGEN_ICON_BODIES:
        assert (APP_STATIC_DIR / "icons" / "allergen" / f"{key}.svg").is_file()

    css = LANDING_CSS_PATH.read_text(encoding="utf-8")
    assert not re.search(r"<[/!a-zA-Z]", css), "CSS must not contain '<tag' sequences"
    for url in re.findall(r"url\(['\"]?([^'\")]+)['\"]?\)", css):
        assert not url.startswith(("http://", "https://", "//")), f"External CSS url: {url}"
        if url.startswith("/app/static/"):
            rel = url.removeprefix("/app/static/")
            assert (APP_STATIC_DIR / rel).is_file(), f"Missing CSS font/asset file: {rel}"


def test_lexicon_and_demo_json_in_sync_with_yaml() -> None:
    expected_lex = serialize_json(build_lexicon_payload())
    assert LEXICON_JSON_APP.read_text(encoding="utf-8") == expected_lex, (
        "app/static/landing/lexicon.json is stale (run `python tasks.py landing-data`)"
    )
    assert LEXICON_JSON_ROOT.read_text(encoding="utf-8") == expected_lex, (
        "static/landing/lexicon.json is stale (run `python tasks.py landing-data`)"
    )
    expected_demo = serialize_json(build_demo_payload())
    assert DEMO_JSON_APP.read_text(encoding="utf-8") == expected_demo


def test_js_python_similarity_lookup_and_slider_parity() -> None:
    pairs = [
        ("su5u", "susu"),
        ("su5u bubuk", "susu bubuk"),
        ("kasen", "kasein"),
        ("kecaq", "kecap"),
        ("tepung terlgu", "tepung terigu"),
        ("gandurn", "gandum"),
        ("clairy", "dairy"),
        ("vveat", "weat"),
        ("lakt0sa", "laktosa"),
        ("al8umin", "albumin"),
        ("9andum", "gandum"),
        ("ke2u", "keju"),
        ("s0ya", "soya"),
        ("sosu", "susu"),
        ("kacang", "kacang"),
        ("", ""),
        ("a", ""),
        ("gula", "susu"),
        ("lesitin", "lecithin"),
        ("lesltin", "lesitin"),
        ("hazelnut", "hazelnuts"),
        ("pistachio", "pistasio"),
        ("mayonaise", "mayonnaise"),
        ("metabisulfit", "metabisulfite"),
        ("krustasea", "crustacea"),
        ("udang", "udan9"),
        ("terasi", "tera5i"),
        ("mentega", "mente9a"),
        ("yogurt", "yoghurt"),
        ("kaseinat", "caseinate"),
        ("kedelai", "kede1ai"),
        ("telur", "te1ur"),
    ]
    assert len(pairs) >= 30

    demo_payload = build_demo_payload()
    slider_grid = [0.70, 0.73, 0.77, 0.80, 0.83, 0.86, 0.90, 0.95]

    node_script = """
const fs = require('fs');
const vm = require('vm');
const code = fs.readFileSync(process.argv[1], 'utf8');
const lex = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const demo = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const pairs = JSON.parse(process.argv[4]);
const grid = JSON.parse(process.argv[5]);
const ctx = { globalThis: {} };
vm.createContext(ctx);
vm.runInContext(code, ctx);
const api = ctx.globalThis.LabelCerdasLanding;

const sims = pairs.map(([a, b]) => api.weightedSimilarity(a, b));
const tiers = [];
for (const sample of demo.samples) {
  for (const seg of sample.segments) {
    if (!seg.cat) continue;
    for (const glare of [true, false]) {
      for (const s of grid) {
        tiers.push(api.classifyDemoSpan(seg, glare, s, demo.short_len, demo.ocr_conf_low));
      }
    }
  }
}
const lookups = {};
const queries = ['kasein', 'kasen', 'lesitin', 'kecap', 'terasi', 'whey', 'gula', 'mentega kakao'];
for (const q of queries) {
  lookups[q] = api.lookupIngredient(q, lex);
}
process.stdout.write(JSON.stringify({ sims, tiers, lookups }));
"""
    proc = subprocess.run(
        [
            "node",
            "-e",
            node_script,
            str(LANDING_JS_PATH),
            str(LEXICON_JSON_APP),
            str(DEMO_JSON_APP),
            json.dumps(pairs),
            json.dumps(slider_grid),
        ],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    out = json.loads(proc.stdout)

    for (a, b), js_sim in zip(pairs, out["sims"], strict=True):
        py_sim = weighted_similarity(a, b)
        assert abs(js_sim - py_sim) <= 0.005, f"Mismatch on {(a, b)}: JS={js_sim} vs PY={py_sim}"

    assert abs(weighted_similarity("su5u", "susu") - 0.875) < 1e-9
    assert abs(weighted_similarity("su5u bubuk", "susu bubuk") - 0.95) < 1e-9

    expected_tiers: list[str] = []
    for sample in demo_payload["samples"]:
        for seg in sample["segments"]:
            if not seg.get("cat"):
                continue
            for glare in (True, False):
                for s in slider_grid:
                    expected_tiers.append(classify_demo_span(seg, glare_on=glare, slider_t=s))
    assert out["tiers"] == expected_tiers

    lk = out["lookups"]
    assert lk["kasein"]["status"] == "DETECTED"
    assert "Susu" in lk["kasein"]["title"]
    assert lk["kasen"]["status"] == "REVIEW"
    assert "0,83" in lk["kasen"]["title"]
    assert lk["lesitin"]["status"] == "REVIEW"
    assert "kedelai atau sumber lain" in lk["lesitin"]["title"]
    assert lk["gula"]["status"] == "NOT_FOUND"
    assert "Bukan berarti tidak ada" in lk["gula"]["title"]
    assert lk["mentega kakao"]["status"] == "NOT_FOUND"

    for q, card in lk.items():
        combined = f"{card['badge']} {card['title']} {card.get('detail', '')}"
        assert not _FORBIDDEN_WORD_RE.findall(combined), f"Forbidden term in lookup({q}): {card}"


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
        (t["ink_dim"], t["paper"], 4.5),
        (t["ink_dim"], t["paper_2"], 4.5),
        (t["ink"], t["cobalt_tint"], 4.5),
        (t["cobalt"], t["cobalt_tint"], 4.5),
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
    assert len(at.html) >= 1
    combined_html = "\n".join(h.value for h in at.html)
    assert "lc-landing-root" in combined_html
    assert DISCLAIMER_TEXT in " ".join(combined_html.split())

    at.switch_page("pages/pindai.py").run()
    assert not at.exception
    rendered_all = "\n".join([*(m.value for m in at.markdown), *(h.value for h in at.html)])
    assert 'href="/"' in rendered_all
    assert "Kembali ke beranda" in rendered_all
    assert DISCLAIMER_TEXT in rendered_all
