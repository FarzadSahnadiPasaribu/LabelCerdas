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
app.add_typer(lexicon_app, name="lexicon")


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
