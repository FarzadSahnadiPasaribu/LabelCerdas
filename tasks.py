"""Cross-platform task runner (Windows-friendly equivalent of the Makefile).

Usage: python tasks.py <setup|check|test-ocr|app|synth|data-validate|experiments>
"""

from __future__ import annotations

import subprocess
import sys

UV = [sys.executable, "-m", "uv"]


def run(*cmd: str) -> None:
    print("+", " ".join(cmd), flush=True)
    code = subprocess.call(list(cmd))
    if code != 0:
        sys.exit(code)


def setup() -> None:
    run(*UV, "sync", "--extra", "dev", "--extra", "app")


def check() -> None:
    run(*UV, "run", "ruff", "check", "src", "tests", "tasks.py")
    run(*UV, "run", "mypy")
    run(*UV, "run", "pytest", "--cov", "--cov-report=term-missing")


def test_ocr() -> None:
    run(*UV, "run", "pytest", "-m", "ocr", "-o", "addopts=")


def app() -> None:
    run(*UV, "run", "streamlit", "run", "app/main.py")


def not_yet(name: str) -> None:
    print(f"[{name}] belum diimplementasikan (fase berikutnya, lihat PRD 13).")


TASKS = {
    "setup": setup,
    "check": check,
    "test-ocr": test_ocr,
    "app": app,
    "synth": lambda: not_yet("synth"),
    "data-validate": lambda: not_yet("data-validate"),
    "experiments": lambda: not_yet("experiments"),
}

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in TASKS:
        print(__doc__)
        sys.exit(2)
    TASKS[sys.argv[1]]()
