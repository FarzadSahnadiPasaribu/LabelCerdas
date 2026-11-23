"""Command line entry point. Subcommands are added in later phases."""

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
