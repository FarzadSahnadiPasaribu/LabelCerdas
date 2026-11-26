"""Cross-platform task runner (Windows-friendly equivalent of the Makefile).

Usage: python tasks.py <setup|check|test-ocr|app|synth|data-validate|experiments|landing-data>
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

UV = [sys.executable, "-m", "uv"]


def run(*cmd: str) -> None:
    print("+", " ".join(cmd), flush=True)
    code = subprocess.call(list(cmd))
    if code != 0:
        sys.exit(code)


def setup() -> None:
    run(*UV, "sync", "--extra", "dev", "--extra", "app")


def check() -> None:
    run(*UV, "run", "ruff", "check", "src", "app", "tests", "tasks.py")
    run(*UV, "run", "mypy")
    run(*UV, "run", "pytest", "--cov", "--cov-report=term-missing")


def test_ocr() -> None:
    run(*UV, "run", "pytest", "-m", "ocr", "-o", "addopts=")


def app() -> None:
    run(*UV, "run", "streamlit", "run", "app/main.py")


def synth() -> None:
    run(*UV, "run", "labelcerdas", "synth", "--n", "200", "--seed", "42", "--out", "data/synthetic")


def data_validate() -> None:
    run(*UV, "run", "labelcerdas", "lexicon", "check")
    if any(Path("data/annotations").glob("*.json")):
        run(
            *UV,
            "run",
            "labelcerdas",
            "data",
            "validate",
            "--annotations",
            "data/annotations",
            "--images",
            "data/raw",
        )
    elif any(Path("data/synthetic/annotations").glob("*.json")):
        run(
            *UV,
            "run",
            "labelcerdas",
            "data",
            "validate",
            "--annotations",
            "data/synthetic/annotations",
            "--images",
            "data/synthetic/images",
        )
    else:
        print(
            "Belum ada data anotasi (jalankan `python tasks.py synth` atau isi data/annotations/)."
        )


def experiments() -> None:
    if any(Path("data/annotations").glob("*.json")):
        run(
            *UV,
            "run",
            "labelcerdas",
            "experiments",
            "--annotations",
            "data/annotations",
            "--images",
            "data/raw",
            "--out",
            "reports",
            "--write-e-best",
        )
    else:
        if not any(Path("data/synthetic/annotations").glob("*.json")):
            run(
                *UV,
                "run",
                "labelcerdas",
                "synth",
                "--n",
                "20",
                "--seed",
                "42",
                "--out",
                "data/synthetic",
            )
        run(
            *UV,
            "run",
            "labelcerdas",
            "experiments",
            "--annotations",
            "data/synthetic/annotations",
            "--images",
            "data/synthetic/images",
            "--engines",
            "paddle",
            "--preprocs",
            "A,D",
            "--bootstrap-n",
            "200",
            "--out",
            "reports/synthetic",
        )


def landing_data() -> None:
    run(*UV, "run", "python", "-m", "app.ui.landing.build_data")
    for rel_src, rel_dst in (
        ("app/static/landing/landing.js", "static/landing/landing.js"),
        ("app/static/scanner/viewer.js", "static/scanner/viewer.js"),
    ):
        src_p = Path(rel_src)
        if src_p.is_file():
            dst_p = Path(rel_dst)
            dst_p.parent.mkdir(parents=True, exist_ok=True)
            dst_p.write_bytes(src_p.read_bytes())


TASKS = {
    "setup": setup,
    "check": check,
    "test-ocr": test_ocr,
    "app": app,
    "synth": synth,
    "data-validate": data_validate,
    "experiments": experiments,
    "landing-data": landing_data,
}

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in TASKS:
        print(__doc__)
        sys.exit(2)
    TASKS[sys.argv[1]]()
