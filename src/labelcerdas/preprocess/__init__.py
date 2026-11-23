"""Configurable image preprocessing pipeline (FR-PRE)."""

from labelcerdas.preprocess.pipeline import (
    PreprocConfig,
    PreprocError,
    PreprocResult,
    binarize,
    load_preproc_config,
    preprocess,
    to_bgr,
    to_gray,
)

__all__ = [
    "PreprocConfig",
    "PreprocError",
    "PreprocResult",
    "binarize",
    "load_preproc_config",
    "preprocess",
    "to_bgr",
    "to_gray",
]
