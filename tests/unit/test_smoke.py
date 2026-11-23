from typer.testing import CliRunner

import labelcerdas
from labelcerdas.cli import app


def test_version_string() -> None:
    assert labelcerdas.__version__


def test_cli_version() -> None:
    result = CliRunner().invoke(app, ["version"])
    assert result.exit_code == 0
    assert labelcerdas.__version__ in result.stdout
