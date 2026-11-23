"""Command line entry point. Subcommands are added in later phases."""

from __future__ import annotations

import typer

app = typer.Typer(
    help="LabelCerdas: penapis awal alergen pada label kemasan.",
    no_args_is_help=True,
)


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
