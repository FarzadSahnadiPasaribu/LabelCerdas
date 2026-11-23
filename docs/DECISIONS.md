# Decisions (ADR log)

## D1 — Python version (2026-11-23)
PRD suggests 3.11; the dev machine has 3.12.6. `requires-python = ">=3.11,<3.13"`. `uv lock` resolves
the `paddle` and `easyocr` extras together on 3.12 (no resolution conflict). Actual import/runtime
compatibility is verified in Phase 2. Docker image uses 3.11.

## D2 — Package manager
`uv` 0.13.9 installed via `pip install --user uv`; invoked as `python -m uv` by `tasks.py`
(no `uv` on PATH, no `make` on Windows). `Makefile` delegates to `tasks.py`.

## D3 — Pinned versions (see `uv.lock`, the source of truth)
| Package | Locked |
|---|---|
| pydantic | 2.14.4 |
| rapidfuzz | 3.14.6 |
| numpy | 2.3.5 |
| opencv-python-headless | 5.1.0.95 |
| pillow | 13.0.0 |
| typer | 0.29.2 |
| pandas / matplotlib | 3.1.1 / 3.11.2 |
| streamlit | 1.67.0 |
| pytest / ruff / mypy / jiwer | 9.2.0 / 0.17.6 / 2.4.1 / 4.0.0 |
| paddlepaddle / paddleocr (extra) | 3.3.1 / 3.7.0 |
| easyocr / torch (extra) | 1.7.2 / 2.15.0 |

Extras (`paddle`, `easyocr`) are resolved in the lock but NOT yet installed or tested.
PaddleOCR 3.x Latin-model selection API is NOT yet verified against official docs; do it in Phase 2
(PRD §0.5) before writing the adapter.

## D4 — Disk layout workaround
Drive C: was full on the dev machine. Set `UV_CACHE_DIR=D:\uv-cache` and `TEMP/TMP=D:\tmp` when
running uv. Not needed on a normal machine.

## D5 — Repo location
Repo root is `d:\pengenalanpola\labelcerdas` (team choice).
