# Changelog

## [Unreleased]
### Added
- Phase 4 (Data & Evaluation): dataset schema/validator (`data/schema.py`, `data/validate.py`), product-grouped split & k-fold (`data/split.py`), synthetic label generator (`data/synth.py`), Open Food Facts weak-label fetcher (`data/openfoodfacts.py`), CER/WER (cross-verified vs `jiwer`), strict/inclusive P/R/F1/F2 & review burden (`eval/metrics.py`), product-level bootstrap & Wilcoxon test (`eval/bootstrap.py`), cached OCR grid (`eval/ocr_eval.py`), validation-only threshold tuning (`eval/tuning.py`), 5-ablation harness (`eval/allergen_eval.py`), error analysis + crops (`eval/error_analysis.py`), report/chart generator (`eval/report.py`), `docs/ANNOTATION_GUIDE.md`, CLI & `tasks.py` integration, and synthetic smoke run (199 passed, 94% coverage).
- Phase 3 (ROI & Analyzer): reading-order reconstruction (including 2-column detection) and keyword ROI segmentation (`roi.py`), `Analyzer` facade (`analyze.py`), accessible highlight renderer (`visualize.py`), safety constants + FR-OUT-04 forbidden-claim scanner (`constants.py`), `labelcerdas analyze` CLI, 8 golden layout tests + unit & safety tests (177 passed, 97% core coverage).
- Phase 2 (Image & OCR): image loader/validator + quality checks (`io.py`), modular YAML preprocessing pipeline (`preprocess/`, configs A–E), `PaddleOcrEngine` (Latin PP-OCRv5) and `EasyOcrEngine` (`id,en`) behind `OcrEngine` protocol, disk JSON `OcrCache`, unit tests (153 passed, 97% core coverage) and `@pytest.mark.ocr` integration tests (both engines passed).
- Phase 1 (Domain core): models, text normalizer, lexicon loader + `labelcerdas lexicon check`,
  exact/fuzzy/weighted matching, statement classification, tier aggregation, OCR noise simulator,
  58-row case table (Appendix G extended) and unit tests (98% core coverage).
- Phase 0 (Foundation): repo structure, pyproject, task runner (`tasks.py` + Makefile), Dockerfile, CI, configs, docs.
