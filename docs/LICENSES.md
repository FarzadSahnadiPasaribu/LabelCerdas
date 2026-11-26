# Dependency Licenses (NFR-08)

Verified directly from installed package metadata (`uv.lock`, 2026-11-23).

| Package | Version | License |
|---|---|---|
| pydantic | 2.14.4 | MIT |
| rapidfuzz | 3.14.6 | MIT |
| numpy | 2.3.5 | BSD-3-Clause |
| opencv-python-headless | 5.1.0.95 | Apache-2.0 |
| pillow | 13.0.0 | MIT-CMU |
| typer | 0.29.2 | MIT |
| pyyaml | 6.0.2 | MIT |
| pandas | 3.1.1 | BSD-3-Clause |
| matplotlib | 3.11.2 | PSF-based (Matplotlib License) |
| streamlit | 1.67.0 | Apache-2.0 |
| paddlepaddle | 3.3.1 | Apache-2.0 |
| paddleocr | 3.7.0 | Apache-2.0 |
| easyocr | 1.7.2 | Apache-2.0 |
| torch | 2.15.0 | BSD-3-Clause / Apache-2.0 (SPDX expression) |
| pytest | 9.2.0 | MIT |
| ruff | 0.17.6 | MIT |
| mypy | 2.4.1 | MIT |
| jiwer | 4.0.0 | Apache-2.0 |

## Self-Hosted Webfonts (`app/static/fonts/` & `static/fonts/`)
- **Archivo Variable (`archivo-latin-variable.woff2`):** Copyright Omnibus-Type, SIL Open Font License 1.1 (OFL-1.1).
- **IBM Plex Mono (`ibm-plex-mono-latin-*.woff2`):** Copyright IBM Corp., SIL Open Font License 1.1 (OFL-1.1).
- **Fraunces (`fraunces-latin-*.woff2`):** Copyright Undercase Type, SIL Open Font License 1.1 (OFL-1.1).
- **Instrument Sans (`instrument-sans-latin-*.woff2`):** Copyright Instrument & Rodrigo Fuenzalida, SIL Open Font License 1.1 (OFL-1.1).
- **JetBrains Mono (`jetbrains-mono-latin-*.woff2`):** Copyright JetBrains s.r.o., SIL Open Font License 1.1 (OFL-1.1).

## Self-Hosted Custom Icons & Synthetic Samples (`app/static/icons/`, `app/static/samples/`)
- **Status icons, 10 allergen pictograms (`allergen/*.svg`), and `photo-guide.svg`:** Original geometric vector artwork authored in-repository for LabelCerdas (same license as repository; zero external icon packs).
- **Synthetic gallery samples (`sample_1..4_*.png`):** Deterministically rendered in-repository via OpenCV (`app/ui/samples.py`, marked `CONTOH FIKTIF`); zero third-party or AI-generated imagery.

## Dataset Licenses (§8.5)
- **Local packaging photos (`source="local"`):** owned by the team; must not contain faces/people.
- **Open Food Facts (`source="off"`):** database under ODbL, images generally CC BY-SA (verify per-image license on OFF before public redistribution).
- **Synthetic data (`source="synthetic"`):** generated locally for smoke tests only; never mixed with real metrics.
