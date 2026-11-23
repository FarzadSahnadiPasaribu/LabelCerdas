"""Pure UI helpers for the Streamlit demo app (FR-APP-01..07, S6 privacy)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import cv2
import numpy as np

from labelcerdas.analyze import Analyzer
from labelcerdas.config import MatchConfig, load_app_config, resolve_preproc_path
from labelcerdas.constants import STATEMENT_LABELS, TIER_LABELS
from labelcerdas.io import ImageError
from labelcerdas.lexicon import Lexicon
from labelcerdas.models import AnalysisResult, CategoryResult, Tier
from labelcerdas.ocr import OcrEngine, OcrUnavailableError, create_engine
from labelcerdas.preprocess import PreprocError, load_preproc_config

_TIER_SORT_RANK = {Tier.DETECTED: 0, Tier.REVIEW: 1, Tier.NOT_FOUND: 2}

PREPROC_OPTIONS: tuple[str, ...] = (
    "A_none",
    "B_gray_otsu",
    "C_gray_adaptive",
    "D_clahe_deglare_deskew",
    "E_best",
)

DEMO_SAMPLES: dict[str, list[str]] = {
    "Contoh 1: Biskuit (Susu, Gluten, Jejak Kacang)": [
        "BISKUIT COKELAT DEMO",
        "Komposisi: tepung terigu, gula, susu bubuk,",
        "minyak nabati, garam, pengembang.",
        "Diproduksi oleh PT Contoh Pangan",
        "Dapat mengandung kacang tanah dan lesitin.",
    ],
    "Contoh 2: Saus Bumbu (Kedelai, Krustasea, Sulfit)": [
        "SAUS BUMBU DEMO",
        "Komposisi: kecap manis, air, gula, terasi,",
        "bawang putih, natrium metabisulfit (INS 223).",
        "BPOM RI MD 1234567890",
    ],
    "Contoh 3: Minuman Jahe (Tanpa Alergen di Kamus / Bebas Susu)": [
        "MINUMAN JAHE DEMO",
        "Komposisi: air, gula, ekstrak jahe, garam.",
        "Tidak mengandung susu.",
        "Simpan di tempat sejuk dan kering.",
    ],
}


def render_demo_sample_png(sample_name: str) -> bytes:
    """Render a built-in synthetic demo label entirely in memory as PNG bytes (FR-APP-01, S6)."""
    lines = DEMO_SAMPLES.get(sample_name)
    if lines is None:
        raise ValueError(f"Contoh demo tidak dikenal: {sample_name}")
    h = max(240, 60 + 48 * len(lines))
    w = 780
    img = np.full((h, w, 3), 246, dtype=np.uint8)
    y = 50
    for idx, line in enumerate(lines):
        scale = 0.85 if idx == 0 else 0.72
        thick = 2
        cv2.putText(
            img, line, (24, y), cv2.FONT_HERSHEY_SIMPLEX, scale, (20, 20, 20), thick, cv2.LINE_AA
        )
        y += 48
    ok, buf = cv2.imencode(".png", img)
    if not ok:
        raise ImageError("Gagal membuat gambar contoh demo.")
    return bytes(buf.tobytes())


def sort_categories_for_profile(
    categories: list[CategoryResult], profile: list[str]
) -> list[tuple[CategoryResult, bool]]:
    """Put user-selected allergen categories first while keeping all others visible (FR-APP-04)."""
    selected = set(profile)
    decorated = [(cat, cat.category in selected) for cat in categories]
    decorated.sort(
        key=lambda item: (
            0 if item[1] else 1,
            _TIER_SORT_RANK[item[0].tier],
        )
    )
    return decorated


def evidence_table_rows(result: AnalysisResult) -> list[dict[str, Any]]:
    """Format evidence items for display in Streamlit dataframe (FR-APP-03)."""
    rows: list[dict[str, Any]] = []
    for cat in result.categories:
        for ev in cat.evidences:
            rows.append(
                {
                    "Kategori": cat.display,
                    "Tingkat": TIER_LABELS.get(ev.tier.value, ev.tier.value),
                    "Pernyataan": STATEMENT_LABELS.get(ev.statement.value, ev.statement.value),
                    "Teks Terbaca": ev.matched_text,
                    "Istilah Kamus": ev.lexicon_term,
                    "Kemiripan": round(ev.similarity, 3),
                    "Metode": ev.match_type.value,
                    "Kepercayaan OCR": round(ev.ocr_conf, 3),
                }
            )
    return rows


def build_engine(engine_name: str) -> OcrEngine:
    """Factory hook for OCR engine construction (overridable in UI tests)."""
    return create_engine(engine_name)


@dataclass(frozen=True)
class UiRunOutcome:
    result: AnalysisResult | None
    vis_bgr: np.ndarray | None
    error_message: str | None


def run_ui_analysis(
    image_bytes: bytes,
    *,
    engine: OcrEngine,
    preproc_name: str,
    threshold_t: float,
    distance_mode: str,
    lexicon: Lexicon | None = None,
) -> UiRunOutcome:
    """Run in-memory analysis and map all failures to friendly Indonesian messages (FR-APP-07)."""
    try:
        app_cfg = load_app_config()
        t_val = float(threshold_t)
        match_cfg = MatchConfig(
            distance="weighted" if distance_mode == "weighted" else "plain",
            t=t_val,
            t_high=max(app_cfg.match.t_high, t_val),
            t_short=app_cfg.match.t_short,
            t_short_weighted=app_cfg.match.t_short_weighted,
            short_len=app_cfg.match.short_len,
            ocr_conf_low=app_cfg.match.ocr_conf_low,
            use_statement=app_cfg.match.use_statement,
            use_exclusions=app_cfg.match.use_exclusions,
            fuzzy=app_cfg.match.fuzzy,
            fuzzy_min_len=app_cfg.match.fuzzy_min_len,
        )
        pre_cfg = load_preproc_config(resolve_preproc_path(preproc_name))
        analyzer = Analyzer(
            engine,
            lexicon=lexicon or Lexicon.load(),
            match_config=match_cfg,
            quality_config=app_cfg.quality,
            preproc_config=pre_cfg,
            max_side=app_cfg.max_side,
        )
        result, vis_img = analyzer.analyze_with_image(image_bytes)
        return UiRunOutcome(result=result, vis_bgr=vis_img, error_message=None)
    except (ImageError, PreprocError, OcrUnavailableError, FileNotFoundError, ValueError) as exc:
        return UiRunOutcome(result=None, vis_bgr=None, error_message=str(exc))
    except OSError:
        return UiRunOutcome(
            result=None,
            vis_bgr=None,
            error_message="Terjadi kendala saat membaca berkas atau model lokal.",
        )
    except Exception:
        return UiRunOutcome(
            result=None,
            vis_bgr=None,
            error_message=(
                "Terjadi kendala tak terduga saat memproses gambar. "
                "Coba unggah ulang gambar lain atau ganti konfigurasi di panel pengaturan."
            ),
        )
