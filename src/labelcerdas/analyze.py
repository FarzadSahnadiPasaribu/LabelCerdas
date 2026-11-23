"""End-to-end Analyzer facade unifying IO, preprocessing, OCR, ROI, and matching."""

from __future__ import annotations

import logging
import subprocess
import time
from functools import lru_cache
from pathlib import Path

import numpy as np

from labelcerdas import __version__
from labelcerdas.config import (
    DEFAULT_CONFIG_PATH,
    MatchConfig,
    QualityConfig,
    load_app_config,
    resolve_preproc_path,
)
from labelcerdas.constants import (
    DISCLAIMER_TEXT,
    EMPTY_TEXT_WARNING,
    LOW_OCR_CONF_WARNING,
    ROI_NOT_FOUND_WARNING,
)
from labelcerdas.io import estimate_quality, load_image, resize_max_side
from labelcerdas.lexicon import Lexicon
from labelcerdas.match.engine import aggregate, find_evidence
from labelcerdas.models import AnalysisResult, Tier
from labelcerdas.normalize import Normalizer
from labelcerdas.ocr.base import OcrEngine
from labelcerdas.ocr.cache import OcrCache, run_cached
from labelcerdas.preprocess.pipeline import (
    PreprocConfig,
    load_preproc_config,
    preprocess,
    to_bgr,
)
from labelcerdas.roi import order_reading, segment_roi

log = logging.getLogger(__name__)

_GEOMETRIC_STEPS = frozenset({"deskew", "perspective_roi", "resize"})


@lru_cache(maxsize=1)
def git_commit_hash() -> str:
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=DEFAULT_CONFIG_PATH.parents[1],
            stderr=subprocess.DEVNULL,
            text=True,
        )
        return out.strip()
    except (OSError, subprocess.SubprocessError):
        return "unknown"


class Analyzer:
    """Facade combining image IO, preprocessing, OCR, ROI, normalization, and matching."""

    def __init__(
        self,
        engine: OcrEngine,
        *,
        lexicon: Lexicon | None = None,
        match_config: MatchConfig | None = None,
        quality_config: QualityConfig | None = None,
        preproc_config: PreprocConfig | None = None,
        cache: OcrCache | None = None,
        max_side: int | None = None,
        config_path: str | Path | None = None,
    ) -> None:
        app_cfg = load_app_config(config_path)
        self.engine = engine
        self.lexicon = lexicon or Lexicon.load()
        self.match_config = match_config or app_cfg.match
        self.quality_config = quality_config or app_cfg.quality
        self.preproc_config = preproc_config or load_preproc_config(
            resolve_preproc_path(app_cfg.preproc)
        )
        self.cache = cache
        self.max_side = max_side if max_side is not None else app_cfg.max_side
        self._normalizer = Normalizer(self.lexicon)

    def _display_image(self, base_bgr: np.ndarray) -> np.ndarray:
        """Image in the exact coordinate space of OCR bounding boxes."""
        has_geom = bool(self.preproc_config.max_side) or any(
            str(s.get("name")) in _GEOMETRIC_STEPS for s in self.preproc_config.steps
        )
        if not has_geom:
            return base_bgr
        # Re-run only non-binarizing steps so highlights remain readable over color/gray.
        vis_cfg = self.preproc_config.model_copy(update={"binarize": "none"})
        return to_bgr(preprocess(base_bgr, vis_cfg).image)

    def analyze_with_image(
        self, source: np.ndarray | bytes | str | Path
    ) -> tuple[AnalysisResult, np.ndarray]:
        t0 = time.perf_counter()
        if isinstance(source, np.ndarray):
            img = resize_max_side(to_bgr(source.copy()), self.max_side)
        else:
            img = load_image(source, max_side=self.max_side)

        quality = estimate_quality(img, self.quality_config)
        ocr_res = run_cached(self.engine, img, self.preproc_config, self.cache)

        ordered = order_reading(ocr_res.lines)
        roi = segment_roi(ordered)

        warnings: list[str] = list(quality.warnings)
        if not ordered:
            warnings.append(EMPTY_TEXT_WARNING)
        elif not roi.found:
            warnings.append(ROI_NOT_FOUND_WARNING)

        if any(ln.conf < self.match_config.ocr_conf_low for ln in roi.lines):
            warnings.append(LOW_OCR_CONF_WARNING)

        nt = self._normalizer.normalize_lines([ln.text for ln in roi.lines])
        evidences = find_evidence(
            nt,
            self.lexicon,
            self.match_config,
            line_confs=[ln.conf for ln in roi.lines],
            line_boxes=[ln.box for ln in roi.lines],
            roi_found=roi.found,
        )
        categories = aggregate(evidences, self.lexicon)

        # Attach category-level mandatory notes (e.g., sulfite threshold note from Appendix B).
        for cat_res in categories:
            note = self.lexicon.notes.get(cat_res.category)
            if note and cat_res.tier in (Tier.DETECTED, Tier.REVIEW):
                warnings.append(f"{cat_res.display}: {note}")

        elapsed = time.perf_counter() - t0
        result = AnalysisResult(
            text_lines=[ln.text for ln in ordered],
            roi=roi,
            categories=categories,
            quality=quality,
            warnings=warnings,
            meta={
                "engine": ocr_res.engine,
                "model_name": ocr_res.model_name,
                "lib_version": ocr_res.lib_version,
                "ocr_elapsed_s": round(ocr_res.elapsed_s, 4),
                "preproc": self.preproc_config.name or "custom",
                "match_config": self.match_config.model_dump(),
                "lexicon_version": self.lexicon.version,
                "package_version": __version__,
                "git_commit": git_commit_hash(),
            },
            elapsed_s=elapsed,
            disclaimer=DISCLAIMER_TEXT,
        )
        log.info(
            "Analyzed image in %.3fs (engine=%s, lines=%d, roi_found=%s)",
            elapsed,
            ocr_res.engine,
            len(ordered),
            roi.found,
        )
        return result, self._display_image(img)

    def analyze(self, source: np.ndarray | bytes | str | Path) -> AnalysisResult:
        result, _ = self.analyze_with_image(source)
        return result
