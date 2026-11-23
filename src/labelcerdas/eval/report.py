"""Experiment runner and report generator (CSV, PNG charts, Markdown) (FR-EVAL-09, FR-SYN-03)."""

from __future__ import annotations

import dataclasses
from collections.abc import Sequence
from pathlib import Path

import matplotlib
import pandas as pd
import yaml

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from labelcerdas import __version__
from labelcerdas.analyze import git_commit_hash
from labelcerdas.config import MatchConfig, load_app_config
from labelcerdas.constants import DISCLAIMER_TEXT
from labelcerdas.data.schema import AnnotationRecord, is_synthetic_dataset
from labelcerdas.eval.allergen_eval import AllergenEvalResult, evaluate_allergens, run_ablations
from labelcerdas.eval.error_analysis import ErrorCase, analyze_errors
from labelcerdas.eval.ocr_eval import OcrGridResult, evaluate_ocr_grid
from labelcerdas.eval.tuning import TuningResult, tune_thresholds
from labelcerdas.lexicon import Lexicon
from labelcerdas.ocr.base import OcrEngine
from labelcerdas.ocr.cache import OcrCache
from labelcerdas.preprocess.pipeline import PreprocConfig

SYNTHETIC_BANNER = (
    "> **PERINGATAN — DATA SINTETIS:** Laporan ini dihasilkan pada dataset **sintetis** "
    "(FR-SYN-03) hanya untuk uji asap (*smoke test*) dan verifikasi pipeline. "
    "Angka di bawah ini **BUKAN** hasil penelitian dan tidak boleh dicampur ke metrik utama."
)


def _plot_ocr_grid(grid: OcrGridResult, out_png: Path) -> None:
    labels = [f"{c.engine}\n{c.preproc}" for c in grid.cells]
    cer_vals = [c.cer_ci.estimate for c in grid.cells]
    cer_lo = [max(0.0, c.cer_ci.estimate - c.cer_ci.ci_low) for c in grid.cells]
    cer_hi = [max(0.0, c.cer_ci.ci_high - c.cer_ci.estimate) for c in grid.cells]
    wer_vals = [c.wer_ci.estimate for c in grid.cells]
    wer_lo = [max(0.0, c.wer_ci.estimate - c.wer_ci.ci_low) for c in grid.cells]
    wer_hi = [max(0.0, c.wer_ci.ci_high - c.wer_ci.estimate) for c in grid.cells]

    x = list(range(len(labels)))
    w = 0.36
    fig, ax = plt.subplots(figsize=(max(6.5, 1.5 * len(labels)), 4.5))
    ax.bar([i - w / 2 for i in x], cer_vals, w, yerr=[cer_lo, cer_hi], capsize=4, label="CER")
    ax.bar([i + w / 2 for i in x], wer_vals, w, yerr=[wer_lo, wer_hi], capsize=4, label="WER")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8)
    ax.set_ylabel("Error Rate (lebih rendah lebih baik)")
    ax.set_title("Perbandingan CER & WER (95% Bootstrap CI)")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(out_png, dpi=150)
    plt.close(fig)


def _plot_pr_curve(tuning: TuningResult, out_png: Path) -> None:
    recalls = [p.recall_inc for p in tuning.pr_curve]
    precs = [p.precision_inc for p in tuning.pr_curve]
    fig, ax = plt.subplots(figsize=(6.0, 4.5))
    ax.plot(recalls, precs, marker="o", linewidth=1.6, label="Inclusive P-R (val)")
    ax.scatter(
        [tuning.best_point.recall_inc],
        [tuning.best_point.precision_inc],
        color="crimson",
        s=80,
        zorder=5,
        label=f"Terpilih (t={tuning.best_point.t:.2f})",
    )
    ax.axvline(
        tuning.recall_target,
        linestyle="--",
        color="gray",
        label=f"Target Recall={tuning.recall_target:.2f}",
    )
    ax.set_xlim(0.0, 1.05)
    ax.set_ylim(0.0, 1.05)
    ax.set_xlabel("Recall (inclusive, micro)")
    ax.set_ylabel("Precision (inclusive, micro)")
    ax.set_title("Kurva Precision–Recall pada Set Validasi")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out_png, dpi=150)
    plt.close(fig)


def _fmt_ci(ci_low: float, ci_high: float) -> str:
    return f"[{ci_low:.3f}, {ci_high:.3f}]"


def _df_to_markdown(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    lines = [
        "| " + " | ".join(str(c) for c in cols) + " |",
        "| " + " | ".join("---" for _ in cols) + " |",
    ]
    for _, row in df.iterrows():
        cells = [f"{v:.4f}" if isinstance(v, float) else str(v) for v in row]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def write_experiment_report(
    out_dir: str | Path,
    *,
    grid: OcrGridResult,
    tuning: TuningResult,
    test_eval: AllergenEvalResult,
    ablations: Sequence[AllergenEvalResult],
    errors: Sequence[ErrorCase],
    error_counts: dict[str, int],
    synthetic: bool,
    seed: int,
    metadata: dict[str, object] | None = None,
) -> Path:
    """Write CSV tables, PNG plots, tuned config YAML, and Markdown report."""
    root = Path(out_dir)
    root.mkdir(parents=True, exist_ok=True)

    # 1. OCR grid table + plot
    ocr_rows = [
        {
            "engine": c.engine,
            "preproc": c.preproc,
            "model_name": c.model_name,
            "n_images": c.n_images,
            "cer": round(c.cer_ci.estimate, 4),
            "cer_ci_low": round(c.cer_ci.ci_low, 4),
            "cer_ci_high": round(c.cer_ci.ci_high, 4),
            "wer": round(c.wer_ci.estimate, 4),
            "wer_ci_low": round(c.wer_ci.ci_low, 4),
            "wer_ci_high": round(c.wer_ci.ci_high, 4),
            "median_s": round(c.median_elapsed_s, 3),
        }
        for c in grid.cells
    ]
    ocr_df = pd.DataFrame(ocr_rows)
    ocr_df.to_csv(root / "ocr_grid.csv", index=False)
    _plot_ocr_grid(grid, root / "ocr_grid.png")

    # 2. Tuning P-R curve + frozen config
    pr_df = pd.DataFrame([dataclasses.asdict(p) for p in tuning.pr_curve])
    pr_df.to_csv(root / "tuning_pr_curve.csv", index=False)
    _plot_pr_curve(tuning, root / "pr_curve.png")
    (root / "tuned_match_config.yaml").write_text(
        yaml.safe_dump({"match": tuning.best_config.model_dump()}, sort_keys=False),
        encoding="utf-8",
    )

    # 3. Allergen summary + per-category + ablations
    summary_rows = [
        {
            "mode": "strict",
            "micro_P": round(test_eval.strict.micro.precision, 4),
            "micro_P_ci": _fmt_ci(test_eval.strict_p_ci.ci_low, test_eval.strict_p_ci.ci_high),
            "micro_R": round(test_eval.strict.micro.recall, 4),
            "micro_R_ci": _fmt_ci(test_eval.strict_r_ci.ci_low, test_eval.strict_r_ci.ci_high),
            "micro_F1": round(test_eval.strict.micro.f1, 4),
            "micro_F1_ci": _fmt_ci(test_eval.strict_f1_ci.ci_low, test_eval.strict_f1_ci.ci_high),
            "macro_F1": round(test_eval.strict.macro_f1, 4),
            "review_img_rate": round(test_eval.strict.review_image_rate, 4),
            "mean_review_per_img": round(test_eval.strict.mean_review_per_image, 3),
        },
        {
            "mode": "inclusive",
            "micro_P": round(test_eval.inclusive.micro.precision, 4),
            "micro_P_ci": _fmt_ci(
                test_eval.inclusive_p_ci.ci_low, test_eval.inclusive_p_ci.ci_high
            ),
            "micro_R": round(test_eval.inclusive.micro.recall, 4),
            "micro_R_ci": _fmt_ci(
                test_eval.inclusive_r_ci.ci_low, test_eval.inclusive_r_ci.ci_high
            ),
            "micro_F1": round(test_eval.inclusive.micro.f1, 4),
            "micro_F1_ci": _fmt_ci(
                test_eval.inclusive_f1_ci.ci_low, test_eval.inclusive_f1_ci.ci_high
            ),
            "macro_F1": round(test_eval.inclusive.macro_f1, 4),
            "review_img_rate": round(test_eval.inclusive.review_image_rate, 4),
            "mean_review_per_img": round(test_eval.inclusive.mean_review_per_image, 3),
        },
    ]
    summary_df = pd.DataFrame(summary_rows)
    summary_df.to_csv(root / "allergen_metrics.csv", index=False)

    cat_rows = []
    for cat, m_inc in test_eval.inclusive.per_category.items():
        m_st = test_eval.strict.per_category[cat]
        cat_rows.append(
            {
                "category": cat,
                "n_pos": m_inc.n_pos,
                "strict_P": round(m_st.precision, 4),
                "strict_R": round(m_st.recall, 4),
                "strict_F1": round(m_st.f1, 4),
                "inc_P": round(m_inc.precision, 4),
                "inc_R": round(m_inc.recall, 4),
                "inc_F1": round(m_inc.f1, 4),
                "note": "n < 5 (deskriptif saja)" if m_inc.n_pos < 5 else "",
            }
        )
    cat_df = pd.DataFrame(cat_rows)
    cat_df.to_csv(root / "per_category_metrics.csv", index=False)

    abl_rows = [
        {
            "variant": ab.label,
            "strict_P": round(ab.strict.micro.precision, 4),
            "strict_R": round(ab.strict.micro.recall, 4),
            "strict_F1": round(ab.strict.micro.f1, 4),
            "inc_P": round(ab.inclusive.micro.precision, 4),
            "inc_R": round(ab.inclusive.micro.recall, 4),
            "inc_F1": round(ab.inclusive.micro.f1, 4),
            "review_img_rate": round(ab.inclusive.review_image_rate, 4),
        }
        for ab in ablations
    ]
    abl_df = pd.DataFrame(abl_rows)
    abl_df.to_csv(root / "ablations.csv", index=False)

    # 4. Error analysis
    err_df = (
        pd.DataFrame([dataclasses.asdict(e) for e in errors])
        if errors
        else pd.DataFrame(columns=[f.name for f in dataclasses.fields(ErrorCase)])
    )
    err_df.to_csv(root / "error_analysis.csv", index=False)
    err_sum_df = pd.DataFrame([{"cause": k, "count": v} for k, v in error_counts.items()])
    err_sum_df.to_csv(root / "error_summary.csv", index=False)

    # 5. Markdown report
    meta = dict(metadata or {})
    meta.setdefault("package_version", __version__)
    meta.setdefault("git_commit", git_commit_hash())
    meta.setdefault("seed", seed)
    meta.setdefault("dataset_kind", "synthetic" if synthetic else "real")

    title = (
        "# Laporan Eksperimen LabelCerdas (SINTETIS — UJI ASAP)"
        if synthetic
        else "# Laporan Eksperimen LabelCerdas"
    )
    parts: list[str] = [title, ""]
    if synthetic:
        parts.extend([SYNTHETIC_BANNER, ""])

    parts.extend(
        [
            "## Metadata Reproduktibilitas",
            "```yaml",
            yaml.safe_dump(meta, sort_keys=False).strip(),
            "```",
            "",
            "## 1. Evaluasi OCR (CER & WER per Engine × Pra-Pengolahan)",
            _df_to_markdown(ocr_df),
            "",
            f"- Konfigurasi terbaik (CER terendah dari A–D): "
            f"**{grid.best_engine} + {grid.best_preproc}**.",
        ]
    )
    if grid.engine_comparison is not None:
        w = grid.engine_comparison
        parts.append(
            f"- Uji Wilcoxon berpasangan antar engine pada {grid.best_preproc}: "
            f"W={w.statistic:.2f}, p={w.p_value:.4f} "
            f"(n_nonzero={w.n_nonzero}, median_diff={w.median_diff:.4f})."
        )
    parts.extend(
        [
            "",
            "![OCR Grid](ocr_grid.png)",
            "",
            "## 2. Penyetelan Ambang (Set Validasi Saja — Dibekukan Sebelum Uji)",
            f"- Ambang terpilih: `t={tuning.best_config.t}`, `t_high={tuning.best_config.t_high}`, "
            f"`ocr_conf_low={tuning.best_config.ocr_conf_low}` "
            f"(kendala Recall >= {tuning.recall_target:.2f}: "
            f"{'terpenuhi' if tuning.constraint_satisfied else 'tidak terpenuhi, fallback F2'}).",
            "",
            "![PR Curve](pr_curve.png)",
            "",
            "## 3. Evaluasi Penandaan Alergen (Set Uji)",
            _df_to_markdown(summary_df),
            "",
            "### Per Kategori (dengan n positif)",
            _df_to_markdown(cat_df),
            "",
            "## 4. Studi Ablasi (FR-EVAL-05)",
            _df_to_markdown(abl_df),
            "",
            "## 5. Ringkasan Analisis Kesalahan (FR-EVAL-08)",
            f"Total kasus FN/FP (mode inclusive): **{len(errors)}**.",
            "",
            _df_to_markdown(err_sum_df),
            "",
            "---",
            f"> {DISCLAIMER_TEXT}",
            "",
        ]
    )

    md_path = root / "REPORT.md"
    md_path.write_text("\n".join(parts), encoding="utf-8")
    return md_path


def run_experiments(
    records: Sequence[AnnotationRecord],
    images_dir: str | Path,
    engines: Sequence[OcrEngine],
    preprocs: Sequence[str | PreprocConfig],
    out_dir: str | Path,
    *,
    cache: OcrCache | None = None,
    lexicon: Lexicon | None = None,
    base_match: MatchConfig | None = None,
    seed: int = 42,
    bootstrap_n: int = 1000,
    recall_target: float = 0.95,
    write_e_best_path: str | Path | None = None,
) -> Path:
    """Reproducible pipeline: OCR grid -> val tuning -> frozen test eval -> ablations -> report."""
    lex = lexicon or Lexicon.load()
    app_cfg = load_app_config()
    match_cfg = base_match or app_cfg.match
    synthetic = is_synthetic_dataset(records)

    val_records = [r for r in records if r.split == "val"]
    test_records = [r for r in records if r.split == "test"]
    if not val_records or not test_records:
        raise ValueError("Dataset harus memiliki record pada split 'val' dan 'test'.")

    # Separate synthetic output directory if caller passed the main reports/ root (FR-SYN-03).
    target_dir = Path(out_dir)
    if synthetic and target_dir.name != "synthetic":
        target_dir = target_dir / "synthetic"

    # Run OCR grid on val + test (cached by image hash + preproc + engine).
    all_records = [*val_records, *test_records]
    grid_all = evaluate_ocr_grid(
        all_records,
        images_dir,
        engines,
        preprocs,
        cache=cache,
        max_side=app_cfg.max_side,
        bootstrap_n=bootstrap_n,
        seed=seed,
        write_e_best_path=None if synthetic else write_e_best_path,
    )

    # Extract test-split OCR metrics for the main grid table (no val leakage into test CER/WER).
    test_grid = evaluate_ocr_grid(
        test_records,
        images_dir,
        engines,
        preprocs,
        cache=cache,
        max_side=app_cfg.max_side,
        bootstrap_n=bootstrap_n,
        seed=seed,
    )

    # Pick best (engine, preproc) on validation CER to avoid peeking at test set!
    val_grid = evaluate_ocr_grid(
        val_records,
        images_dir,
        engines,
        preprocs,
        cache=cache,
        max_side=app_cfg.max_side,
        bootstrap_n=min(200, bootstrap_n),
        seed=seed,
    )
    best_eng = val_grid.best_engine
    best_pre = val_grid.best_preproc
    best_cell_all = next(
        c for c in grid_all.cells if c.engine == best_eng and c.preproc == best_pre
    )
    raw_a_cell = next(
        (c for c in grid_all.cells if c.engine == best_eng and c.preproc.startswith("A_")),
        None,
    )

    # Tune thresholds on validation set ONLY and freeze before opening test set.
    val_ocr = {r.image_id: best_cell_all.ocr_results[r.image_id] for r in val_records}
    tuning = tune_thresholds(val_records, val_ocr, lex, match_cfg, recall_target=recall_target)

    # Evaluate frozen config ONCE on test set.
    test_ocr = {r.image_id: best_cell_all.ocr_results[r.image_id] for r in test_records}
    raw_a_test = (
        {r.image_id: raw_a_cell.ocr_results[r.image_id] for r in test_records}
        if raw_a_cell is not None
        else None
    )
    test_eval = evaluate_allergens(
        test_records,
        test_ocr,
        lex,
        tuning.best_config,
        label="frozen_test",
        bootstrap_n=bootstrap_n,
        seed=seed,
    )
    ablations = run_ablations(
        test_records,
        test_ocr,
        raw_a_test,
        lex,
        tuning.best_config,
        bootstrap_n=min(500, bootstrap_n),
        seed=seed,
    )
    errors, error_counts = analyze_errors(
        test_records,
        test_ocr,
        test_eval.predictions,
        images_dir,
        crops_dir=target_dir / "error_crops",
        mode="inclusive",
    )

    return write_experiment_report(
        target_dir,
        grid=test_grid,
        tuning=tuning,
        test_eval=test_eval,
        ablations=ablations,
        errors=errors,
        error_counts=error_counts,
        synthetic=synthetic,
        seed=seed,
        metadata={
            "best_engine_val": best_eng,
            "best_preproc_val": best_pre,
            "n_val": len(val_records),
            "n_test": len(test_records),
            "n_products_val": len({r.product_id for r in val_records}),
            "n_products_test": len({r.product_id for r in test_records}),
            "lexicon_version": lex.version,
        },
    )
