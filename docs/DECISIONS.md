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

## D6 — Phase 1 matching assumptions (2026-11-23)
- **Fuzzy matching is per single token against single-token lexicon entries.** Multi-token fuzzy
  would make `sosu skim` match `susu skim` (plain sim 0.889 -> REVIEW), contradicting Appendix G
  row 2 (plain mode must give NOT_FOUND). Consequence: typos inside multi-word terms are only
  caught via their single-token parts. Revisit if error analysis shows misses.
- Exact matching runs first and consumes tokens (longest-match-wins, exclusions consume text).
  Fuzzy compares against exclusions too; on a tie a real term beats an exclusion.
- Fuzzy needs token length >= `fuzzy_min_len` (3, in config), alphabetic only, length window +-2.
- **Tiers:** ambiguous term or OCR conf < `ocr_conf_low` -> REVIEW (also for exact matches);
  fuzzy sim < `t_high` -> REVIEW; `roi_found=False` downgrades DETECTED to REVIEW (PRD 7.7).
- **Statements:** MAY_CONTAIN/CONTAINS persist until the next cue or '.'; FREE_FROM is narrow
  (rest of its phrase + conjunction-chained phrases; a comma ends it) to protect Recall. A trailing
  `free` token marks the preceding match FREE_FROM. FREE_FROM evidence has tier NOT_FOUND and
  the category reports `statement=FREE_FROM` (informative only).
- **Normalization:** hyphen at a line end is always joined (typographic wrap). Space-split words
  merge only if the result is a lexicon word. Digit fixes (0,1,3,5,8 -> o,l/i,e,s,b) apply only if
  the fixed word is in the lexicon vocabulary; `eNNN`, `insNNN`, lexicon words with digits (`so2`)
  are protected. `3 -> e` was added beyond the PRD list (needed by Appendix G row 14).
- Lexicon check: spelling variants that normalize identically (`non-dairy` vs `non dairy`) are a
  warning, not an error; cross-category duplicates are errors.
- Known limitation (for the team to extend the seed): plural/inflected forms such as `eggs` are not
  matched (4-char terms need an exact or near-exact match).


## D7 — Phase 2 OCR verification & Windows workarounds (2026-11-23)
- **Coexistence:** `paddlepaddle==3.3.1`, `paddleocr==3.7.0`, `easyocr==1.7.2`, and `torch==2.15.0`
  install and run together in a single Python 3.12.6 `.venv` on Windows (no split environment needed).
- **PaddleOCR 3.7.0 API (verified against installed package):**
  - Latin recognition model selected via `PaddleOCR(text_recognition_model_name="latin_PP-OCRv5_mobile_rec", ...)`.
  - Default detector loaded by PaddleOCR 3.7.0 is `PP-OCRv6_medium_det`; both actual loaded model
    names (`det+rec`) are introspected from `paddlex_pipeline._pipeline` and recorded in `OcrResult.model_name` and logs.
  - Orientation/unwarping options (`use_doc_orientation_classify`, `use_doc_unwarping`,
    `use_textline_orientation`) are exposed as constructor flags and default to `False` (FR-OCR-04).
  - **Windows oneDNN bug:** PaddlePaddle 3.3.1 raises `NotImplementedError: ConvertPirAttribute2RuntimeAttribute not support [pir::ArrayAttribute<pir::DoubleAttribute>]`
    under oneDNN on CPU. Setting `enable_mkldnn=False` resolves it cleanly (default in `PaddleOcrEngine`, configurable).
- **EasyOCR 1.7.2:** uses `languages=("id", "en")`, `gpu=False`, respects `EASYOCR_MODULE_PATH`
  (or explicit `model_storage_directory`) so model weights can live on `D:\ocr-models\easyocr`.
- **Model caches on D: drive:** because C: is nearly full on the dev machine, set
  `PADDLE_PDX_CACHE_HOME=D:\ocr-models\paddlex`, `EASYOCR_MODULE_PATH=D:\ocr-models\easyocr`,
  and `TORCH_HOME=D:\ocr-models\torch`.


## D8 — Phase 3 ROI, Analyzer & safety conventions (2026-11-23)
- **Two-column detection (`roi.py`):** a vertical split gutter is accepted only when both left and
  right sides have >= 2 distinct vertically-overlapping rows, gap >= 1.2 * median box height, and
  no box inside the columns' vertical band crosses the split (headers/footers above/below are kept).
- **Bilingual & separated allergen boxes:** ROI re-opens on subsequent start anchors (e.g.
  `Komposisi:` ... `Diproduksi oleh` ... `Ingredients:`) and always includes any line matching an
  allergen-statement anchor anywhere in the image, plus the next line if the anchor is a standalone
  header (e.g. `Informasi Alergen:`).
- **Highlight coordinate space (`analyze.py`):** when preprocessing includes geometric transforms
  (`deskew`, `perspective_roi`, `resize`), highlights are drawn on the geometrically transformed
  non-binarized image so bounding boxes align with OCR output while staying legible.
- **Safety scanner (`constants.py`, `test_safety_strings.py`):** AST-scans `src/labelcerdas` string
  literals and live `AnalysisResult` outputs to forbid standalone "aman", "bebas alergen", and
  "tidak mengandung alergen" outside the verbatim FR-OUT-03 disclaimer and S1 empty-result message.


## D9 — Phase 4 data & evaluation design (2026-11-23)
- **Validation-only model/threshold selection:** `run_experiments` picks the best `(engine, preproc)`
  and tunes `(t, t_high, ocr_conf_low)` strictly on `val` records (`tune_thresholds` rejects any
  `split == "test"` record), then freezes and evaluates `test` once (FR-EVAL-07).
- **Fast exact tuning:** `tune_thresholds` runs `find_evidence` once per distinct `t` and sweeps
  `(t_high, ocr_conf_low)` by re-tiering cached evidence (mathematically identical to full re-runs,
  ~30x faster).
- **Synthetic isolation (FR-SYN-03):** `validate_dataset` rejects mixing `synthetic` with `local`
  or `off`; `run_experiments` automatically redirects synthetic outputs to `reports/synthetic/` and
  stamps `SYNTHETIC_BANNER` at the top of `REPORT.md`. `reports/synthetic/` is gitignored.
- **Statistics:** pure Python/NumPy product-level cluster bootstrap (`B=1000`) and paired two-sided
  Wilcoxon signed-rank test (with tie correction) keep `eval/` free of heavy dependencies.
- **Error analysis:** heuristic initial cause tags from the 8 PRD FR-EVAL-08 labels are assigned
  automatically and saved alongside cropped ROI thumbnails for manual review.


## D10 — Multi-page Landing + Scanner integration & Streamlit pin (2026-11-25)
- **Architecture (Opsi A):** `app/main.py` uses `st.navigation([beranda, pindai], position="hidden")`
  so `/` serves the static landing page (`app/pages/beranda.py` -> `app/ui/landing/{landing.css, landing.html}`
  via `st.html(Path)`), and `/pindai` serves the interactive scanner (`app/pages/pindai.py`) with zero
  changes to `src/labelcerdas/*`.
- **DOMPurify finding on `st.html`:** `streamlit==1.67.0` calls `DOMPurify.sanitize` with
  `{ USE_PROFILES: { html: true }, FORCE_BODY: true }`, which strips inline `<svg>` tags while
  preserving `<img src="/app/static/icons/*.svg">`, `<details>/<summary>`, `@font-face`, `@keyframes`,
  `<input type="checkbox">` + `<label for="...">`, and same-tab `<a href="/pindai">` links.
- **Version pin:** `streamlit==1.67.0` is pinned in `pyproject.toml` (`[project.optional-dependencies].app`)
  and `uv.lock` so `st.html` sanitization and `:has(#lc-landing-root)` container selectors remain deterministic.
- **Self-hosted fonts:** added SIL OFL 1.1 `Archivo` variable (`wdth` + `wght`) and `IBM Plex Mono`
  (`.woff2`, no new Python/JS runtime dependencies).


## D11 — Interactive Landing & Scanner Architecture ("LabelCerdas Hidup", I0–I4, 2026-11-26)
- **JS execution path & XSS safety:** Both the landing page (`app/ui/landing/__init__.py`) and the
  bidirectional scanner result viewer (`app/ui/viewer.py`) use `st.html(..., unsafe_allow_javascript=True)`
  loading static same-origin scripts (`/app/static/landing/landing.js`, `28.8 KB <= 30 KB`, and
  `/app/static/scanner/viewer.js`, `15.4 KB`) with zero external dependencies or network requests.
  Risk mitigation: HTML templates are strictly repository-authored; structured viewer data is serialized
  with `json.dumps(...).replace("<", "\\u003c")` + `html.escape(..., quote=True)` on `data-lc-viewer`,
  and all dynamic DOM nodes use `textContent` / `createElementNS("http://www.w3.org/2000/svg", ...)`.
- **Why `st.html` + DOM SVG over `srcdoc` `st.iframe` for A5:** `st.iframe(html_str)` creates a `srcdoc`
  frame (`origin="null"`) that breaks unified keyboard `Tab` focus across the page, whereas `st.html`
  keeps chips, keyboard shortcuts (`ArrowLeft`/`ArrowRight`, `+`/`-`/`0`), focus rings, and
  `aria-live="polite"` in the main document while JS constructs crisp vector `<svg>` polygon overlays.
- **Fragile Streamlit scroll selector:** In `streamlit==1.67.0`, `[data-testid="stMain"]` is the scroll
  container (`overflow-y: auto`), not `window`. All `IntersectionObserver` instances (scroll-spy,
  segmented progress fallback, scrollytelling) resolve `document.querySelector('[data-testid="stMain"]')`
  with `null` fallback.
- **In-memory OCR cache & caution guardrails (§1.3, S6):** `InMemoryOcrCache` (`app/ui/pipeline_runner.py`)
  subclasses `OcrCache` backed solely by `st.session_state["ocr_mem_cache"]` (zero disk writes), enabling
  instantaneous (`< 10 ms`) re-matching inside `@st.fragment` when toggling between `Standar` (`t=0.80`)
  and `Lebih hati-hati` (`t=0.75`). Public controls cannot raise `t` above `0.80`; full threshold sliders
  are isolated inside a collapsed `Mode peneliti` expander requiring explicit opt-in.
- **Single-source lexicon & parity tests:** `python tasks.py landing-data` (`make landing-data`) compiles
  `data/lexicon/allergens.yaml` into `static/landing/lexicon.json`, `demo.json`, 10 allergen `.svg`
  pictograms, and 4 synthetic gallery PNGs; `tests/ui/test_landing.py` verifies YAML↔JSON sync and
  Node.js↔Python `weighted_similarity` + tier parity across 32 word pairs.
