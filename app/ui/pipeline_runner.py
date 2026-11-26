"""UI-layer analysis orchestration: in-memory OCR cache, stage timing proxy,
safe caution-mode config, instant quality precheck, and summary builder (Step I3).

Zero modifications to `src/labelcerdas/*`. Never persists user images or OCR output to disk.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from labelcerdas.analyze import Analyzer
from labelcerdas.config import MatchConfig, load_app_config, resolve_preproc_path
from labelcerdas.io import ImageError, estimate_quality, load_image
from labelcerdas.lexicon import Lexicon
from labelcerdas.models import AnalysisResult, ImageQuality, OcrResult, Tier
from labelcerdas.ocr import OcrEngine, OcrUnavailableError
from labelcerdas.ocr.cache import OcrCache
from labelcerdas.preprocess import PreprocError, load_preproc_config

CAUTION_MODES: dict[str, str] = {
    "standar": "Standar (ambang acuan)",
    "hati_hati": "Lebih hati-hati",
}


class InMemoryOcrCache(OcrCache):
    """Session-scoped RAM cache for `OcrResult` — never touches the filesystem (S6 privacy)."""

    def __init__(self, store: dict[str, OcrResult]) -> None:
        self.dir = Path("__memory_only__")
        self._store = store
        self.last_hit: bool = False

    def get(self, key: str) -> OcrResult | None:
        hit = self._store.get(key)
        self.last_hit = hit is not None
        return hit.model_copy(deep=True) if hit is not None else None

    def put(self, key: str, result: OcrResult) -> None:
        self._store[key] = result.model_copy(deep=True)


@dataclass
class StageTimings:
    preproc_s: float = 0.0
    ocr_s: float = 0.0
    match_s: float = 0.0
    cache_hit: bool = False


class TimedEngineProxy:
    """Transparent `OcrEngine` wrapper measuring real stage durations for `st.status` (A4)."""

    def __init__(
        self,
        inner: OcrEngine,
        *,
        t_start: float,
        timings: StageTimings,
        on_before_ocr: Callable[[], None] | None = None,
        on_after_ocr: Callable[[], None] | None = None,
    ) -> None:
        self._inner = inner
        self.name = inner.name
        self.model_name = inner.model_name
        self.lib_version = inner.lib_version
        self._t_start = t_start
        self._timings = timings
        self._on_before_ocr = on_before_ocr
        self._on_after_ocr = on_after_ocr
        self.t_ocr_done: float | None = None

    def run(self, image: np.ndarray) -> OcrResult:
        t_pre_done = time.perf_counter()
        self._timings.preproc_s = max(0.0, t_pre_done - self._t_start)
        if self._on_before_ocr is not None:
            self._on_before_ocr()
        t_ocr0 = time.perf_counter()
        res = self._inner.run(image)
        t_ocr1 = time.perf_counter()
        self._timings.ocr_s = max(0.0, t_ocr1 - t_ocr0)
        self.t_ocr_done = t_ocr1
        if self._on_after_ocr is not None:
            self._on_after_ocr()
        return res


def build_caution_match_config(
    caution_mode: str,
    *,
    researcher_enabled: bool = False,
    researcher_t: float | None = None,
    researcher_distance: str | None = None,
) -> MatchConfig:
    """Enforce §1.3 safety rule: public UI modes never raise thresholds above defaults."""
    base = load_app_config().match
    if researcher_enabled and researcher_t is not None:
        t_val = float(researcher_t)
        dist = "plain" if researcher_distance == "plain" else "weighted"
        t_short_w = min(0.98, max(0.70, round(t_val + 0.05, 4)))
    elif caution_mode == "hati_hati":
        t_val = max(0.70, round(base.t - 0.05, 4))
        t_short_w = max(0.70, round(base.t_short_weighted - 0.05, 4))
        dist = base.distance
    else:
        t_val = base.t
        t_short_w = base.t_short_weighted
        dist = base.distance

    return MatchConfig(
        distance="weighted" if dist == "weighted" else "plain",
        t=t_val,
        t_high=max(base.t_high, t_val),
        t_short=base.t_short,
        t_short_weighted=t_short_w,
        short_len=base.short_len,
        ocr_conf_low=base.ocr_conf_low,
        use_statement=base.use_statement,
        use_exclusions=base.use_exclusions,
        fuzzy=base.fuzzy,
        fuzzy_min_len=base.fuzzy_min_len,
    )


@dataclass(frozen=True)
class PrecheckReport:
    quality: ImageQuality | None
    preview_bgr: np.ndarray | None
    sharpness_ok: bool
    light_ok: bool
    glare_ok: bool
    advice: str
    error_message: str | None = None


def run_instant_precheck(image_bytes: bytes) -> PrecheckReport:
    """Fast (< 20 ms) pre-OCR image check returning 3 meter statuses and warm advice (A3)."""
    try:
        cfg = load_app_config()
        bgr = load_image(image_bytes, max_side=cfg.max_side)
        qcfg = cfg.quality
        q = estimate_quality(bgr, qcfg)
    except ImageError as exc:
        return PrecheckReport(
            quality=None,
            preview_bgr=None,
            sharpness_ok=False,
            light_ok=False,
            glare_ok=False,
            advice="",
            error_message=str(exc),
        )

    sharp_ok = q.blur_score >= qcfg.blur_min
    light_ok = q.brightness >= qcfg.dark_max
    glare_ok = q.saturated_fraction <= qcfg.saturated_max

    tips: list[str] = []
    if not light_ok:
        tips.append("Fotonya agak gelap. Cari cahaya yang lebih terang, atau pindai tetap.")
    if not glare_ok:
        tips.append(
            "Ada pantulan cahaya pada kemasan. Miringkan sedikit agar tulisan jelas, "
            "atau pindai tetap."
        )
    if not sharp_ok:
        tips.append(
            "Tulisan tampak kurang tajam. Dekatkan kamera dan tahan stabil, atau pindai tetap."
        )

    advice = (
        " ".join(tips)
        if tips
        else "Ketajaman dan pencahayaan tampak memadai. Lanjutkan memindai label."
    )
    return PrecheckReport(
        quality=q,
        preview_bgr=bgr,
        sharpness_ok=sharp_ok,
        light_ok=light_ok,
        glare_ok=glare_ok,
        advice=advice,
        error_message=None,
    )


@dataclass(frozen=True)
class TimedAnalysisOutcome:
    result: AnalysisResult | None
    vis_bgr: np.ndarray | None
    timings: StageTimings
    error_message: str | None


def run_timed_analysis(
    image_bytes: bytes,
    *,
    engine: OcrEngine,
    preproc_name: str,
    match_cfg: MatchConfig,
    lexicon: Lexicon,
    mem_cache_store: dict[str, OcrResult],
    on_before_ocr: Callable[[], None] | None = None,
    on_after_ocr: Callable[[], None] | None = None,
) -> TimedAnalysisOutcome:
    """Execute full analysis with stage timings and RAM-only OCR caching (A4, A7)."""
    timings = StageTimings()
    t0 = time.perf_counter()
    mem_cache = InMemoryOcrCache(mem_cache_store)
    proxy = TimedEngineProxy(
        engine,
        t_start=t0,
        timings=timings,
        on_before_ocr=on_before_ocr,
        on_after_ocr=on_after_ocr,
    )
    try:
        app_cfg = load_app_config()
        pre_cfg = load_preproc_config(resolve_preproc_path(preproc_name))
        analyzer = Analyzer(
            proxy,
            lexicon=lexicon,
            match_config=match_cfg,
            quality_config=app_cfg.quality,
            preproc_config=pre_cfg,
            cache=mem_cache,
            max_side=app_cfg.max_side,
        )
        result, vis_bgr = analyzer.analyze_with_image(image_bytes)
        t_end = time.perf_counter()
        timings.cache_hit = mem_cache.last_hit
        if proxy.t_ocr_done is not None:
            timings.match_s = max(0.0, t_end - proxy.t_ocr_done)
        else:
            timings.match_s = max(0.0, t_end - t0)
        return TimedAnalysisOutcome(
            result=result, vis_bgr=vis_bgr, timings=timings, error_message=None
        )
    except (ImageError, PreprocError, OcrUnavailableError, FileNotFoundError, ValueError) as exc:
        return TimedAnalysisOutcome(
            result=None, vis_bgr=None, timings=timings, error_message=str(exc)
        )
    except OSError:
        return TimedAnalysisOutcome(
            result=None,
            vis_bgr=None,
            timings=timings,
            error_message="Terjadi kendala saat membaca berkas atau model lokal.",
        )
    except Exception:
        return TimedAnalysisOutcome(
            result=None,
            vis_bgr=None,
            timings=timings,
            error_message=(
                "Terjadi kendala tak terduga saat memproses gambar. "
                "Coba unggah ulang foto lain atau gunakan salah satu contoh di galeri."
            ),
        )


def format_copyable_summary(result: AnalysisResult) -> str:
    """Build concise plain-text summary always ending with the required safety reminder (A8, §7)."""
    det = [c.display for c in result.categories if c.tier is Tier.DETECTED]
    rev = [c.display for c in result.categories if c.tier is Tier.REVIEW]
    parts: list[str] = []
    if det:
        parts.append(f"Terdeteksi: {', '.join(det)}")
    if rev:
        parts.append(f"Perlu dicek: {', '.join(rev)}")
    body = "; ".join(parts) if parts else "Tidak ada istilah alergen pada teks yang terbaca"
    return f"Hasil LabelCerdas: {body}. Ini penapis awal, baca label asli."


def sanitize_profile_param(raw_param: str | None, valid_keys: list[str]) -> list[str]:
    """Parse `?alergen=susu,telur` strictly against the lexicon category whitelist (A6)."""
    if not raw_param:
        return []
    allowed = set(valid_keys)
    seen: set[str] = set()
    out: list[str] = []
    for part in raw_param.split(","):
        k = part.strip().lower()
        if k in allowed and k not in seen:
            seen.add(k)
            out.append(k)
    return out
