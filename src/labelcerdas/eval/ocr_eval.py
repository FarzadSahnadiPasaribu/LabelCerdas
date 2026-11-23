"""OCR grid evaluation ({engines} x {preprocs}) using OcrCache (FR-EVAL-02, FR-EVAL-06)."""

from __future__ import annotations

import statistics
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from labelcerdas.config import resolve_preproc_path
from labelcerdas.data.schema import AnnotationRecord, find_image_path
from labelcerdas.eval.bootstrap import (
    BootstrapCI,
    WilcoxonResult,
    product_bootstrap_ci,
    wilcoxon_signed_rank,
)
from labelcerdas.eval.metrics import cer, normalize_ocr_text, wer
from labelcerdas.io import load_image
from labelcerdas.models import OcrResult
from labelcerdas.ocr.base import OcrEngine
from labelcerdas.ocr.cache import OcrCache, run_cached
from labelcerdas.preprocess.pipeline import PreprocConfig, load_preproc_config
from labelcerdas.roi import segment_roi


@dataclass
class OcrCellResult:
    engine: str
    preproc: str
    model_name: str
    n_images: int
    cer_ci: BootstrapCI
    wer_ci: BootstrapCI
    median_elapsed_s: float
    per_image_cer: dict[str, float]
    per_image_wer: dict[str, float]
    ocr_results: dict[str, OcrResult]


@dataclass
class OcrGridResult:
    cells: list[OcrCellResult]
    best_preproc: str
    best_engine: str
    engine_comparison: WilcoxonResult | None = None


def evaluate_ocr_cell(
    records: Sequence[AnnotationRecord],
    images_dir: str | Path,
    engine: OcrEngine,
    preproc: PreprocConfig,
    *,
    cache: OcrCache | None = None,
    max_side: int = 2000,
    bootstrap_n: int = 1000,
    seed: int = 42,
) -> OcrCellResult:
    """Evaluate one (engine, preproc) pair over `records` with OCR caching."""
    per_cer: dict[str, float] = {}
    per_wer: dict[str, float] = {}
    ocr_map: dict[str, OcrResult] = {}
    times: list[float] = []
    model_name = engine.model_name

    for rec in records:
        img_path = find_image_path(rec, images_dir)
        if img_path is None:
            raise FileNotFoundError(
                f"Gambar untuk '{rec.image_id}' tidak ditemukan di {images_dir}."
            )
        img = load_image(img_path, max_side=max_side)
        res = run_cached(engine, img, preproc, cache)
        model_name = res.model_name
        ocr_map[rec.image_id] = res
        times.append(res.elapsed_s)

        roi = segment_roi(res)
        hyp = normalize_ocr_text(" ".join(ln.text for ln in roi.lines))
        ref = normalize_ocr_text(rec.roi_text_gt)
        per_cer[rec.image_id] = cer(ref, hyp)
        per_wer[rec.image_id] = wer(ref, hyp)

    pids = [r.product_id for r in records]
    cer_vals = [per_cer[r.image_id] for r in records]
    wer_vals = [per_wer[r.image_id] for r in records]

    cer_ci = product_bootstrap_ci(
        cer_vals, pids, lambda xs: float(sum(xs) / len(xs)), n_resamples=bootstrap_n, seed=seed
    )
    wer_ci = product_bootstrap_ci(
        wer_vals, pids, lambda xs: float(sum(xs) / len(xs)), n_resamples=bootstrap_n, seed=seed
    )
    return OcrCellResult(
        engine=engine.name,
        preproc=preproc.name or "custom",
        model_name=model_name,
        n_images=len(records),
        cer_ci=cer_ci,
        wer_ci=wer_ci,
        median_elapsed_s=statistics.median(times) if times else 0.0,
        per_image_cer=per_cer,
        per_image_wer=per_wer,
        ocr_results=ocr_map,
    )


def evaluate_ocr_grid(
    records: Sequence[AnnotationRecord],
    images_dir: str | Path,
    engines: Sequence[OcrEngine],
    preprocs: Sequence[str | PreprocConfig],
    *,
    cache: OcrCache | None = None,
    max_side: int = 2000,
    bootstrap_n: int = 1000,
    seed: int = 42,
    write_e_best_path: str | Path | None = None,
    on_cell: Callable[[OcrCellResult], None] | None = None,
) -> OcrGridResult:
    """Run `{engines} x {preprocs}` and select best config E from A–D (lowest CER)."""
    cfgs: list[tuple[PreprocConfig, Path | None]] = []
    for p in preprocs:
        if isinstance(p, PreprocConfig):
            cfgs.append((p, None))
        else:
            path = resolve_preproc_path(p)
            cfgs.append((load_preproc_config(path), path))

    cells: list[OcrCellResult] = []
    for eng in engines:
        for cfg, _path in cfgs:
            cell = evaluate_ocr_cell(
                records,
                images_dir,
                eng,
                cfg,
                cache=cache,
                max_side=max_side,
                bootstrap_n=bootstrap_n,
                seed=seed,
            )
            cells.append(cell)
            if on_cell:
                on_cell(cell)

    # Best (engine, preproc) among non-E_best cells by lowest CER.
    candidates = [c for c in cells if not c.preproc.startswith("E_")] or cells
    best = min(candidates, key=lambda c: c.cer_ci.estimate)

    if write_e_best_path is not None:
        src_path = next((p for cfg, p in cfgs if cfg.name == best.preproc and p is not None), None)
        if src_path is not None:
            dst = Path(write_e_best_path)
            dst.parent.mkdir(parents=True, exist_ok=True)
            header = (
                f"# Auto-selected best preproc from A-D: {best.preproc} "
                f"(CER={best.cer_ci.estimate:.4f})\n"
            )
            dst.write_text(header + src_path.read_text(encoding="utf-8"), encoding="utf-8")

    # Paired Wilcoxon between the first two distinct engines on the best preproc (H2).
    comp: WilcoxonResult | None = None
    eng_names = list(dict.fromkeys(c.engine for c in cells))
    if len(eng_names) >= 2:
        c0 = next(
            (c for c in cells if c.engine == eng_names[0] and c.preproc == best.preproc), None
        )
        c1 = next(
            (c for c in cells if c.engine == eng_names[1] and c.preproc == best.preproc), None
        )
        if c0 and c1:
            ids = [r.image_id for r in records]
            comp = wilcoxon_signed_rank(
                [c0.per_image_cer[i] for i in ids],
                [c1.per_image_cer[i] for i in ids],
            )

    return OcrGridResult(
        cells=cells,
        best_preproc=best.preproc,
        best_engine=best.engine,
        engine_comparison=comp,
    )
