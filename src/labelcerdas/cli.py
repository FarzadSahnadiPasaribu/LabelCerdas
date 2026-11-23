"""Command line entry point for LabelCerdas."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

app = typer.Typer(
    help="LabelCerdas: penapis awal alergen pada label kemasan.",
    no_args_is_help=True,
)

lexicon_app = typer.Typer(help="Perintah untuk lexicon alergen.", no_args_is_help=True)
data_app = typer.Typer(help="Perintah pengelolaan dan validasi dataset.", no_args_is_help=True)
eval_app = typer.Typer(help="Perintah evaluasi OCR dan penandaan alergen.", no_args_is_help=True)
app.add_typer(lexicon_app, name="lexicon")
app.add_typer(data_app, name="data")
app.add_typer(eval_app, name="eval")


@lexicon_app.command("check")
def lexicon_check(
    path: Annotated[
        Path | None, typer.Option(help="Path ke allergens.yaml (default: bawaan)")
    ] = None,
) -> None:
    """Validasi lexicon (FR-LEX-04): skema, istilah kosong/ganda, normalisasi, cakupan."""
    from labelcerdas.lexicon import check_lexicon

    report = check_lexicon(path)
    for cat, cov in report.coverage.items():
        typer.echo(f"{cat}: {cov['terms']} istilah, {cov['ambiguous']} ambigu")
    for w in report.warnings:
        typer.echo(f"PERINGATAN: {w}")
    for e in report.errors:
        typer.echo(f"GALAT: {e}")
    if not report.ok:
        raise typer.Exit(code=1)
    typer.echo("Lexicon valid.")


@app.command("synth")
def synth_cmd(
    n: Annotated[int, typer.Option("--n", help="Jumlah citra sintetis")] = 200,
    seed: Annotated[int, typer.Option("--seed", help="Seed acak tetap")] = 42,
    out: Annotated[Path, typer.Option("--out", help="Direktori keluaran sintetis")] = Path(
        "data/synthetic"
    ),
    val_ratio: Annotated[float, typer.Option("--val-ratio", help="Proporsi set validasi")] = 0.4,
) -> None:
    """Bangkitkan dataset label sintetis untuk uji asap (FR-SYN-01..03)."""
    from labelcerdas.data.synth import generate_synthetic_dataset

    records = generate_synthetic_dataset(out, n=n, seed=seed, val_ratio=val_ratio)
    n_val = sum(1 for r in records if r.split == "val")
    n_test = sum(1 for r in records if r.split == "test")
    typer.echo(
        f"Berhasil membangkitkan {len(records)} citra sintetis di {out} "
        f"(val={n_val}, test={n_test}, seed={seed}). CATATAN: BUKAN DATA NYATA."
    )


@data_app.command("validate")
def data_validate_cmd(
    annotations: Annotated[
        Path, typer.Option("--annotations", help="Direktori JSON anotasi")
    ] = Path("data/annotations"),
    images: Annotated[Path, typer.Option("--images", help="Direktori citra")] = Path("data/raw"),
) -> None:
    """Validasi skema anotasi, citra, kategori lexicon, dan bebas kebocoran produk."""
    from labelcerdas.data.validate import validate_dataset

    report = validate_dataset(annotations, images)
    typer.echo(
        f"Total anotasi: {report.total} ({report.unique_products} produk unik), "
        f"split={report.by_split}, source={report.by_source}"
    )
    for cat, count in report.category_counts.items():
        typer.echo(f"  {cat}: n={count}")
    for w in report.warnings:
        typer.echo(f"PERINGATAN: {w}")
    for e in report.errors:
        typer.echo(f"GALAT: {e}")
    if not report.ok:
        raise typer.Exit(code=1)
    typer.echo("Dataset valid.")


@data_app.command("split")
def data_split_cmd(
    annotations: Annotated[
        Path, typer.Option("--annotations", help="Direktori JSON anotasi")
    ] = Path("data/annotations"),
    manifest: Annotated[Path, typer.Option("--out", help="Path manifest split JSON")] = Path(
        "data/splits/splits.json"
    ),
    val_ratio: Annotated[float, typer.Option("--val-ratio", help="Proporsi validasi")] = 0.4,
    seed: Annotated[int, typer.Option("--seed", help="Seed tetap")] = 42,
) -> None:
    """Bagi dataset per product_id menjadi val/test dan perbarui field split."""
    from labelcerdas.data.schema import load_annotations, save_annotation
    from labelcerdas.data.split import assign_product_splits, write_split_manifest

    loaded = load_annotations(annotations)
    if not loaded:
        typer.echo(f"GALAT: Tidak ada anotasi di {annotations}.", err=True)
        raise typer.Exit(code=1)
    records = [r for _, r in loaded]
    assignment = assign_product_splits(records, val_ratio=val_ratio, seed=seed)
    for path, rec in loaded:
        rec.split = assignment[rec.image_id]
        save_annotation(rec, path)
    write_split_manifest(assignment, records, manifest, seed=seed, val_ratio=val_ratio)
    typer.echo(f"Split per produk tersimpan di {manifest}.")


@data_app.command("fetch-off")
def data_fetch_off_cmd(
    limit: Annotated[int, typer.Option("--limit", help="Jumlah produk maksimal")] = 50,
    country: Annotated[str, typer.Option("--country", help="Filter negara OFF")] = "indonesia",
    out: Annotated[Path, typer.Option("--out", help="Direktori data akar")] = Path("data"),
    delay: Annotated[float, typer.Option("--delay", help="Jeda antar permintaan (detik)")] = 1.0,
) -> None:
    """Unduh kandidat produk Open Food Facts sebagai weak label (wajib verifikasi manual)."""
    from labelcerdas.data.openfoodfacts import fetch_openfoodfacts

    records = fetch_openfoodfacts(out, limit=limit, country=country, delay_s=delay)
    typer.echo(
        f"Berhasil mengunduh {len(records)} kandidat OFF di {out}. "
        "Wajib diverifikasi manual sebelum evaluasi."
    )


@app.command("analyze")
def analyze_cmd(
    image: Annotated[Path, typer.Argument(help="Path ke foto label kemasan (JPG/PNG/WebP)")],
    engine: Annotated[
        str | None, typer.Option("--engine", help="Mesin OCR: paddle atau easyocr")
    ] = None,
    preproc: Annotated[
        str | None,
        typer.Option("--preproc", help="Konfigurasi pra-pengolahan: A/B/C/D/E atau path YAML"),
    ] = None,
    config: Annotated[
        Path | None, typer.Option("--config", help="Path ke konfigurasi YAML utama")
    ] = None,
    lexicon: Annotated[
        Path | None, typer.Option("--lexicon", help="Path ke allergens.yaml")
    ] = None,
    cache_dir: Annotated[
        Path | None, typer.Option("--cache-dir", help="Direktori cache OCR opsional")
    ] = None,
    out: Annotated[
        Path | None, typer.Option("--out", help="Simpan hasil AnalysisResult sebagai JSON")
    ] = None,
    vis: Annotated[
        Path | None, typer.Option("--vis", help="Simpan citra dengan sorotan alergen (PNG/JPG)")
    ] = None,
) -> None:
    """Analisis satu foto label kemasan dan tampilkan penandaan alergen."""
    import cv2

    from labelcerdas.analyze import Analyzer
    from labelcerdas.config import load_app_config, resolve_preproc_path
    from labelcerdas.constants import NO_ALLERGEN_MESSAGE, STATEMENT_LABELS, TIER_LABELS
    from labelcerdas.io import ImageError
    from labelcerdas.lexicon import Lexicon
    from labelcerdas.models import Statement, Tier
    from labelcerdas.ocr import OcrCache, OcrUnavailableError, create_engine
    from labelcerdas.preprocess import PreprocError, load_preproc_config
    from labelcerdas.visualize import draw_highlights

    try:
        app_cfg = load_app_config(config)
        eng_name = engine or app_cfg.engine
        pre_spec = preproc or app_cfg.preproc
        pre_cfg = load_preproc_config(resolve_preproc_path(pre_spec))
        lex = Lexicon.load(lexicon) if lexicon else Lexicon.load()
        ocr_engine = create_engine(eng_name)
        cache = OcrCache(cache_dir) if cache_dir else None
        analyzer = Analyzer(
            ocr_engine,
            lexicon=lex,
            match_config=app_cfg.match,
            quality_config=app_cfg.quality,
            preproc_config=pre_cfg,
            cache=cache,
            max_side=app_cfg.max_side,
            config_path=config,
        )
        result, vis_img = analyzer.analyze_with_image(image)
    except (ImageError, PreprocError, OcrUnavailableError, FileNotFoundError, ValueError) as exc:
        typer.echo(f"GALAT: {exc}", err=True)
        raise typer.Exit(code=1) from None
    except OSError as exc:
        typer.echo(f"GALAT: Gagal membaca berkas ({exc.strerror or exc}).", err=True)
        raise typer.Exit(code=1) from None

    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(result.model_dump_json(indent=2), encoding="utf-8")
        typer.echo(f"JSON tersimpan di: {out}")

    if vis is not None:
        vis.parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(vis), draw_highlights(vis_img, result))
        typer.echo(f"Sorotan citra tersimpan di: {vis}")

    flagged = [c for c in result.categories if c.tier in (Tier.DETECTED, Tier.REVIEW)]
    if flagged:
        for cat in flagged:
            stmt_txt = STATEMENT_LABELS.get(cat.statement.value, "") if cat.statement else ""
            typer.echo(f"{TIER_LABELS[cat.tier.value]} | {cat.display} ({stmt_txt})")
    else:
        typer.echo(NO_ALLERGEN_MESSAGE)

    free_notes = [c for c in result.categories if c.statement is Statement.FREE_FROM]
    for cat in free_notes:
        typer.echo(f"[i] {cat.display}: {STATEMENT_LABELS['FREE_FROM']}")

    for w in result.warnings:
        typer.echo(f"PERINGATAN: {w}")

    typer.echo(f"\nDisclaimer: {result.disclaimer}")


@eval_app.command("ocr")
def eval_ocr_cmd(
    annotations: Annotated[Path, typer.Option("--annotations")] = Path(
        "data/synthetic/annotations"
    ),
    images: Annotated[Path, typer.Option("--images")] = Path("data/synthetic/images"),
    engines: Annotated[
        str, typer.Option("--engines", help="Pisah koma: paddle,easyocr")
    ] = "paddle",
    preprocs: Annotated[str, typer.Option("--preprocs", help="Pisah koma: A,B,C,D")] = "A,D",
    split: Annotated[str, typer.Option("--split", help="val | test | all")] = "test",
    cache_dir: Annotated[Path, typer.Option("--cache-dir")] = Path("ocr_cache"),
    bootstrap_n: Annotated[int, typer.Option("--bootstrap-n")] = 200,
) -> None:
    """Evaluasi CER/WER pada grid engine x pra-pengolahan."""
    from labelcerdas.data.schema import load_annotations
    from labelcerdas.eval.ocr_eval import evaluate_ocr_grid
    from labelcerdas.ocr import OcrCache, create_engine

    loaded = load_annotations(annotations)
    recs = [r for _, r in loaded if split == "all" or r.split == split]
    if not recs:
        typer.echo("GALAT: Tidak ada record yang cocok untuk evaluasi OCR.", err=True)
        raise typer.Exit(code=1)
    eng_objs = [create_engine(e.strip()) for e in engines.split(",") if e.strip()]
    pre_list = [p.strip() for p in preprocs.split(",") if p.strip()]
    grid = evaluate_ocr_grid(
        recs, images, eng_objs, pre_list, cache=OcrCache(cache_dir), bootstrap_n=bootstrap_n
    )
    for c in grid.cells:
        typer.echo(
            f"{c.engine} | {c.preproc} | CER={c.cer_ci.estimate:.4f} "
            f"[{c.cer_ci.ci_low:.3f},{c.cer_ci.ci_high:.3f}] | WER={c.wer_ci.estimate:.4f}"
        )
    typer.echo(f"Terbaik: {grid.best_engine} + {grid.best_preproc}")


@eval_app.command("allergen")
def eval_allergen_cmd(
    annotations: Annotated[Path, typer.Option("--annotations")] = Path(
        "data/synthetic/annotations"
    ),
    images: Annotated[Path, typer.Option("--images")] = Path("data/synthetic/images"),
    engine: Annotated[str, typer.Option("--engine")] = "paddle",
    preproc: Annotated[str, typer.Option("--preproc")] = "A",
    split: Annotated[str, typer.Option("--split")] = "test",
    cache_dir: Annotated[Path, typer.Option("--cache-dir")] = Path("ocr_cache"),
    bootstrap_n: Annotated[int, typer.Option("--bootstrap-n")] = 200,
) -> None:
    """Evaluasi P/R/F1 penandaan alergen (strict & inclusive) dengan cache OCR."""
    from labelcerdas.config import load_app_config, resolve_preproc_path
    from labelcerdas.data.schema import load_annotations
    from labelcerdas.eval.allergen_eval import evaluate_allergens
    from labelcerdas.eval.ocr_eval import evaluate_ocr_cell
    from labelcerdas.lexicon import Lexicon
    from labelcerdas.ocr import OcrCache, create_engine
    from labelcerdas.preprocess import load_preproc_config

    loaded = load_annotations(annotations)
    recs = [r for _, r in loaded if split == "all" or r.split == split]
    if not recs:
        typer.echo("GALAT: Tidak ada record yang cocok untuk evaluasi alergen.", err=True)
        raise typer.Exit(code=1)
    app_cfg = load_app_config()
    pre_cfg = load_preproc_config(resolve_preproc_path(preproc))
    cell = evaluate_ocr_cell(
        recs, images, create_engine(engine), pre_cfg, cache=OcrCache(cache_dir), bootstrap_n=10
    )
    res = evaluate_allergens(
        recs, cell.ocr_results, Lexicon.load(), app_cfg.match, bootstrap_n=bootstrap_n
    )
    typer.echo(
        f"Strict    P={res.strict.micro.precision:.4f} R={res.strict.micro.recall:.4f} "
        f"F1={res.strict.micro.f1:.4f}"
    )
    typer.echo(
        f"Inclusive P={res.inclusive.micro.precision:.4f} R={res.inclusive.micro.recall:.4f} "
        f"F1={res.inclusive.micro.f1:.4f} | Review img rate={res.inclusive.review_image_rate:.2%}"
    )


@app.command("tune")
def tune_cmd(
    annotations: Annotated[Path, typer.Option("--annotations")] = Path(
        "data/synthetic/annotations"
    ),
    images: Annotated[Path, typer.Option("--images")] = Path("data/synthetic/images"),
    engine: Annotated[str, typer.Option("--engine")] = "paddle",
    preproc: Annotated[str, typer.Option("--preproc")] = "A",
    cache_dir: Annotated[Path, typer.Option("--cache-dir")] = Path("ocr_cache"),
    recall_target: Annotated[float, typer.Option("--recall-target")] = 0.95,
    out: Annotated[Path, typer.Option("--out")] = Path("reports/tuned_match_config.yaml"),
) -> None:
    """Setel ambang pada set validasi saja dan bekukan hasilnya ke YAML (FR-EVAL-07)."""
    import yaml

    from labelcerdas.config import load_app_config, resolve_preproc_path
    from labelcerdas.data.schema import load_annotations
    from labelcerdas.eval.ocr_eval import evaluate_ocr_cell
    from labelcerdas.eval.tuning import tune_thresholds
    from labelcerdas.lexicon import Lexicon
    from labelcerdas.ocr import OcrCache, create_engine
    from labelcerdas.preprocess import load_preproc_config

    val_recs = [r for _, r in load_annotations(annotations) if r.split == "val"]
    if not val_recs:
        typer.echo("GALAT: Tidak ada record split='val' untuk tuning.", err=True)
        raise typer.Exit(code=1)
    app_cfg = load_app_config()
    pre_cfg = load_preproc_config(resolve_preproc_path(preproc))
    cell = evaluate_ocr_cell(
        val_recs, images, create_engine(engine), pre_cfg, cache=OcrCache(cache_dir), bootstrap_n=10
    )
    res = tune_thresholds(
        val_recs, cell.ocr_results, Lexicon.load(), app_cfg.match, recall_target=recall_target
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        yaml.safe_dump({"match": res.best_config.model_dump()}, sort_keys=False), encoding="utf-8"
    )
    typer.echo(
        f"Ambang beku tersimpan di {out}: t={res.best_config.t}, "
        f"t_high={res.best_config.t_high}, ocr_conf_low={res.best_config.ocr_conf_low} "
        f"(val R_inc={res.best_point.recall_inc:.4f}, P_inc={res.best_point.precision_inc:.4f})"
    )


@app.command("experiments")
def experiments_cmd(
    annotations: Annotated[Path, typer.Option("--annotations")] = Path(
        "data/synthetic/annotations"
    ),
    images: Annotated[Path, typer.Option("--images")] = Path("data/synthetic/images"),
    engines: Annotated[str, typer.Option("--engines")] = "paddle,easyocr",
    preprocs: Annotated[str, typer.Option("--preprocs")] = "A,B,C,D",
    out: Annotated[Path, typer.Option("--out")] = Path("reports"),
    cache_dir: Annotated[Path, typer.Option("--cache-dir")] = Path("ocr_cache"),
    bootstrap_n: Annotated[int, typer.Option("--bootstrap-n")] = 1000,
    seed: Annotated[int, typer.Option("--seed")] = 42,
    write_e_best: Annotated[bool, typer.Option("--write-e-best")] = False,
) -> None:
    """Jalankan grid OCR -> tuning val -> evaluasi test -> ablasi -> laporan lengkap."""
    from labelcerdas.config import PREPROC_DIR
    from labelcerdas.data.schema import load_annotations
    from labelcerdas.eval.report import run_experiments
    from labelcerdas.ocr import OcrCache, create_engine

    recs = [r for _, r in load_annotations(annotations)]
    if not recs:
        typer.echo(f"GALAT: Tidak ada anotasi di {annotations}.", err=True)
        raise typer.Exit(code=1)
    eng_objs = [create_engine(e.strip()) for e in engines.split(",") if e.strip()]
    pre_list = [p.strip() for p in preprocs.split(",") if p.strip()]
    report_md = run_experiments(
        recs,
        images,
        eng_objs,
        pre_list,
        out,
        cache=OcrCache(cache_dir),
        seed=seed,
        bootstrap_n=bootstrap_n,
        write_e_best_path=(PREPROC_DIR / "E_best.yaml") if write_e_best else None,
    )
    typer.echo(f"Laporan eksperimen selesai: {report_md}")


@app.callback()
def main() -> None:
    """LabelCerdas command group (keeps subcommands addressable)."""


@app.command()
def version() -> None:
    """Print the package version."""
    from labelcerdas import __version__

    typer.echo(__version__)


if __name__ == "__main__":
    app()
