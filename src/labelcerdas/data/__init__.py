"""Dataset schema, validation, product-grouped splitting, synthesis, and OFF fetching."""

from labelcerdas.data.openfoodfacts import fetch_openfoodfacts, map_off_allergens
from labelcerdas.data.schema import (
    AnnotationRecord,
    find_image_path,
    is_synthetic_dataset,
    load_annotation,
    load_annotations,
    save_annotation,
)
from labelcerdas.data.split import assign_product_splits, grouped_k_fold, write_split_manifest
from labelcerdas.data.synth import generate_synthetic_dataset
from labelcerdas.data.validate import DatasetReport, validate_dataset

__all__ = [
    "AnnotationRecord",
    "DatasetReport",
    "assign_product_splits",
    "fetch_openfoodfacts",
    "find_image_path",
    "generate_synthetic_dataset",
    "grouped_k_fold",
    "is_synthetic_dataset",
    "load_annotation",
    "load_annotations",
    "map_off_allergens",
    "save_annotation",
    "validate_dataset",
    "write_split_manifest",
]
