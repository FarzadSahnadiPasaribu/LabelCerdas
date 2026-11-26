"""Build deterministic JSON data files for the LabelCerdas landing page (Step I2: L1 & L2).

Single source of truth: `data/lexicon/allergens.yaml` + `configs/default.yaml` +
`labelcerdas.match.weighted.weighted_similarity`.

Writes byte-identical copies to both:
- `app/static/landing/{lexicon.json, demo.json}` (served by Streamlit at `/app/static/landing/...`)
- `static/landing/{lexicon.json, demo.json}` (conventional repo-root static mirror)
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml

from app.ui.icons import write_allergen_svg_files
from app.ui.samples import write_sample_assets
from labelcerdas.config import MatchConfig, load_app_config
from labelcerdas.lexicon import DEFAULT_LEXICON_PATH, LexiconFile
from labelcerdas.match.engine import _tier
from labelcerdas.match.fuzzy import threshold_for
from labelcerdas.match.weighted import weighted_similarity
from labelcerdas.models import MatchType
from labelcerdas.text import norm_term

REPO_ROOT = Path(__file__).resolve().parents[3]
APP_LANDING_STATIC = REPO_ROOT / "app" / "static" / "landing"
ROOT_LANDING_STATIC = REPO_ROOT / "static" / "landing"

CATEGORY_SHORT_LABELS: dict[str, str] = {
    "susu": "Susu",
    "telur": "Telur",
    "ikan": "Ikan",
    "krustasea": "Krustasea",
    "kacang_tanah": "Kacang tanah",
    "kacang_pohon": "Kacang pohon",
    "kedelai": "Kedelai",
    "gluten": "Gluten",
    "sulfit": "Sulfit",
}


def _dedup_norm(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for raw in items:
        n = norm_term(raw)
        if n and n not in seen:
            seen.add(n)
            out.append(n)
    return out


def build_lexicon_payload(lexicon_path: Path = DEFAULT_LEXICON_PATH) -> dict[str, Any]:
    """Convert `allergens.yaml` + `default.yaml` thresholds into the landing JSON structure."""
    with open(lexicon_path, encoding="utf-8") as fh:
        raw = yaml.safe_load(fh)
    spec = LexiconFile.model_validate(raw)
    mcfg = load_app_config().match

    categories: list[dict[str, Any]] = []
    for key, cat in spec.categories.items():
        entry: dict[str, Any] = {
            "key": key,
            "short": CATEGORY_SHORT_LABELS.get(key, key.replace("_", " ").title()),
            "display": cat.display,
            "terms": _dedup_norm(cat.terms),
            "ambiguous": _dedup_norm(cat.ambiguous),
        }
        if cat.note:
            entry["note"] = cat.note
        categories.append(entry)

    return {
        "version": spec.version,
        "thresholds": {
            "t": mcfg.t,
            "t_high": mcfg.t_high,
            "t_short": mcfg.t_short,
            "t_short_weighted": mcfg.t_short_weighted,
            "short_len": mcfg.short_len,
            "fuzzy_min_len": mcfg.fuzzy_min_len,
            "ocr_conf_low": mcfg.ocr_conf_low,
        },
        "categories": categories,
        "exclusions": _dedup_norm(spec.exclusions),
    }


def slider_match_config(slider_t: float, base: MatchConfig | None = None) -> MatchConfig:
    """Derive MatchConfig for a hero slider position `slider_t` in [0.70, 0.95].

    At `slider_t == 0.80` (LabelCerdas default), `(t, t_short_weighted, t_high)` equals
    `(0.80, 0.85, 0.90)` — identical to `configs/default.yaml`.
    """
    ref = base or load_app_config().match
    s = round(float(slider_t), 4)
    return MatchConfig(
        distance="weighted",
        t=s,
        t_short_weighted=min(0.98, round(s + 0.05, 4)),
        t_short=ref.t_short,
        t_high=min(0.99, round(s + 0.10, 4)),
        short_len=ref.short_len,
        ocr_conf_low=ref.ocr_conf_low,
        use_statement=ref.use_statement,
        use_exclusions=ref.use_exclusions,
        fuzzy=ref.fuzzy,
        fuzzy_min_len=ref.fuzzy_min_len,
    )


def classify_demo_span(
    span: dict[str, Any],
    *,
    glare_on: bool,
    slider_t: float,
    base_cfg: MatchConfig | None = None,
) -> str:
    """Reference Python tier classifier for a hero demo token span (JS parity-tested)."""
    if not span.get("cat"):
        return "NOT_FOUND"
    cfg = slider_match_config(slider_t, base_cfg)
    ambiguous = bool(span.get("ambiguous", False))
    if glare_on and span.get("has_glare"):
        term = str(span["glare_lexicon_term"])
        sim = float(span["sim_glare"])
        conf = float(span["conf_glare"])
        if sim + 1e-9 < threshold_for(term, cfg):
            return "NOT_FOUND"
        tier = _tier(
            MatchType.FUZZY_WEIGHTED,
            sim,
            conf,
            cfg,
            ambiguous=ambiguous,
            roi_found=True,
        )
        return str(tier.value)

    conf_clean = float(span.get("conf_clean", 0.95))
    mtype = MatchType.AMBIGUOUS_TERM if ambiguous else MatchType.EXACT
    tier = _tier(mtype, 1.0, conf_clean, cfg, ambiguous=ambiguous, roi_found=True)
    return str(tier.value)


def build_demo_payload() -> dict[str, Any]:
    """Build the 4 fictional hero label samples with exact `weighted_similarity` scores."""
    mcfg = load_app_config().match
    sim_su5u = round(weighted_similarity("su5u", "susu"), 4)
    sim_kecaq = round(weighted_similarity("kecaq", "kecap"), 4)
    sim_kasen = round(weighted_similarity("kasen", "kasein"), 4)

    samples: list[dict[str, Any]] = [
        {
            "id": "wafer",
            "tab": "Wafer vanila",
            "meta": "Wafer krim vanila, 120 g (contoh label fiktif)",
            "total_groups": 9,
            "segments": [
                {"bold": "Komposisi: "},
                {
                    "id": "m1",
                    "cat": "gluten",
                    "cat_label": "Gluten",
                    "clean_text": "tepung terigu",
                    "lexicon_term": "tepung terigu",
                    "has_glare": False,
                    "ambiguous": False,
                    "statement": "CONTAINS",
                    "conf_clean": 0.96,
                },
                {"text": ", gula, minyak nabati (sawit), "},
                {
                    "id": "m2",
                    "cat": "susu",
                    "cat_label": "Susu",
                    "clean_text": "susu bubuk",
                    "lexicon_term": "susu bubuk",
                    "has_glare": True,
                    "glare_ocr": "su5u",
                    "glare_display": "su5u bubuk",
                    "glare_lexicon_term": "susu",
                    "sim_glare": sim_su5u,
                    "conf_glare": 0.74,
                    "conf_clean": 0.95,
                    "ambiguous": False,
                    "statement": "CONTAINS",
                },
                {"text": ", "},
                {
                    "id": "m3",
                    "cat": "kedelai",
                    "cat_label": "Kedelai",
                    "clean_text": "lesitin kedelai",
                    "lexicon_term": "lesitin kedelai",
                    "has_glare": False,
                    "ambiguous": False,
                    "statement": "CONTAINS",
                    "conf_clean": 0.95,
                },
                {"text": ", garam, pengembang (natrium bikarbonat), perisa vanila. "},
                {"bold": "Mengandung alergen, lihat daftar bahan yang dicetak tebal. "},
                {"text": "Diproduksi menggunakan peralatan yang juga memproses "},
                {
                    "id": "m4",
                    "cat": "telur",
                    "cat_label": "Telur",
                    "clean_text": "telur",
                    "lexicon_term": "telur",
                    "has_glare": False,
                    "ambiguous": False,
                    "statement": "MAY_CONTAIN",
                    "conf_clean": 0.94,
                },
                {"text": "."},
            ],
        },
        {
            "id": "mi_ayam",
            "tab": "Mi instan",
            "meta": "Mi instan rasa ayam bawang, 75 g (contoh label fiktif)",
            "total_groups": 9,
            "segments": [
                {"bold": "Komposisi mi: "},
                {
                    "id": "m1",
                    "cat": "gluten",
                    "cat_label": "Gluten",
                    "clean_text": "tepung terigu",
                    "lexicon_term": "tepung terigu",
                    "has_glare": False,
                    "ambiguous": False,
                    "statement": "CONTAINS",
                    "conf_clean": 0.97,
                },
                {"text": ", minyak nabati, garam, pengatur keasaman. "},
                {"bold": "Bumbu: "},
                {"text": "gula, garam, "},
                {
                    "id": "m2",
                    "cat": "kedelai",
                    "cat_label": "Kedelai",
                    "clean_text": "kecap manis",
                    "lexicon_term": "kecap manis",
                    "has_glare": True,
                    "glare_ocr": "kecaq",
                    "glare_display": "kecaq manis",
                    "glare_lexicon_term": "kecap",
                    "sim_glare": sim_kecaq,
                    "conf_glare": 0.72,
                    "conf_clean": 0.95,
                    "ambiguous": False,
                    "statement": "CONTAINS",
                },
                {"text": ", bawang putih, "},
                {
                    "id": "m3",
                    "cat": "susu",
                    "cat_label": "Susu",
                    "clean_text": "perisa susu",
                    "lexicon_term": "perisa susu",
                    "has_glare": False,
                    "ambiguous": True,
                    "statement": "CONTAINS",
                    "conf_clean": 0.93,
                },
                {"text": ", bubuk lada."},
            ],
        },
        {
            "id": "selai_kacang",
            "tab": "Selai kacang",
            "meta": "Selai kacang panggang lembut, 200 g (contoh label fiktif)",
            "total_groups": 9,
            "segments": [
                {"bold": "Komposisi: "},
                {
                    "id": "m1",
                    "cat": "kacang_tanah",
                    "cat_label": "Kacang tanah",
                    "clean_text": "kacang tanah",
                    "lexicon_term": "kacang tanah",
                    "has_glare": False,
                    "ambiguous": False,
                    "statement": "CONTAINS",
                    "conf_clean": 0.97,
                },
                {"text": " panggang (82%), gula aren, minyak nabati, "},
                {
                    "id": "m2",
                    "cat": "susu",
                    "cat_label": "Susu",
                    "clean_text": "kasein",
                    "lexicon_term": "kasein",
                    "has_glare": True,
                    "glare_ocr": "kasen",
                    "glare_display": "kasen",
                    "glare_lexicon_term": "kasein",
                    "sim_glare": sim_kasen,
                    "conf_glare": 0.75,
                    "conf_clean": 0.95,
                    "ambiguous": False,
                    "statement": "CONTAINS",
                },
                {"text": ", garam. "},
                {"bold": "Informasi alergen: "},
                {"text": "Dapat mengandung "},
                {
                    "id": "m3",
                    "cat": "kacang_pohon",
                    "cat_label": "Kacang pohon",
                    "clean_text": "kacang pohon",
                    "lexicon_term": "kacang pohon",
                    "has_glare": False,
                    "ambiguous": False,
                    "statement": "MAY_CONTAIN",
                    "conf_clean": 0.94,
                },
                {"text": " (almond, mede)."},
            ],
        },
        {
            "id": "teh_melati",
            "tab": "Teh melati",
            "meta": "Teh hijau melati celup, 50 g (contoh label fiktif)",
            "total_groups": 9,
            "segments": [
                {"bold": "Komposisi: "},
                {"text": "daun teh hijau (85%), "},
                {
                    "id": "m1",
                    "cat": None,
                    "cat_label": None,
                    "clean_text": "bunga melati",
                    "lexicon_term": None,
                    "has_glare": True,
                    "glare_ocr": "me1ati",
                    "glare_display": "bunga me1ati",
                    "glare_lexicon_term": "",
                    "sim_glare": 0.0,
                    "conf_glare": 0.76,
                    "conf_clean": 0.96,
                    "ambiguous": False,
                    "statement": "CONTAINS",
                },
                {"text": " (15%). Simpan di tempat sejuk dan kering."},
            ],
        },
    ]

    return {
        "default_slider_t": mcfg.t,
        "slider_min": 0.70,
        "slider_max": 0.95,
        "slider_step": 0.01,
        "short_len": mcfg.short_len,
        "ocr_conf_low": mcfg.ocr_conf_low,
        "samples": samples,
    }


def serialize_json(payload: dict[str, Any]) -> str:
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def write_landing_data() -> tuple[Path, Path]:
    """Generate `lexicon.json`, `demo.json`, allergen SVGs, and gallery sample PNGs."""
    write_allergen_svg_files(REPO_ROOT)
    write_sample_assets(REPO_ROOT)
    lex_txt = serialize_json(build_lexicon_payload())
    demo_txt = serialize_json(build_demo_payload())

    for folder in (APP_LANDING_STATIC, ROOT_LANDING_STATIC):
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "lexicon.json").write_text(lex_txt, encoding="utf-8")
        (folder / "demo.json").write_text(demo_txt, encoding="utf-8")

    return APP_LANDING_STATIC / "lexicon.json", APP_LANDING_STATIC / "demo.json"


if __name__ == "__main__":
    lex_path, demo_path = write_landing_data()
    print(f"Wrote {lex_path} ({lex_path.stat().st_size} B)")
    print(f"Wrote {demo_path} ({demo_path.stat().st_size} B)")
