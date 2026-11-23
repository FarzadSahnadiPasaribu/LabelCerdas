# Changelog

## [Unreleased]
### Added
- Phase 3 (ROI & Analyzer): reading-order reconstruction (including 2-column detection) and keyword ROI segmentation (`roi.py`), `Analyzer` facade (`analyze.py`), accessible highlight renderer (`visualize.py`), safety constants + FR-OUT-04 forbidden-claim scanner (`constants.py`), `labelcerdas analyze` CLI, 8 golden layout tests + unit & safety tests (177 passed, 97% core coverage).
- Phase 2 (Image & OCR): image loader/validator + quality checks (`io.py`), modular YAML preprocessing pipeline (`preprocess/`, configs A–E), `PaddleOcrEngine` (Latin PP-OCRv5) and `EasyOcrEngine` (`id,en`) behind `OcrEngine` protocol, disk JSON `OcrCache`, unit tests (153 passed, 97% core coverage) and `@pytest.mark.ocr` integration tests (both engines passed).
- Phase 1 (Domain core): models, text normalizer, lexicon loader + `labelcerdas lexicon check`,
  exact/fuzzy/weighted matching, statement classification, tier aggregation, OCR noise simulator,
  58-row case table (Appendix G extended) and unit tests (98% core coverage).
- Phase 0 (Foundation): repo structure, pyproject, task runner (`tasks.py` + Makefile), Dockerfile, CI, configs, docs.
