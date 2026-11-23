"""Dataset validator (PRD §8.2, §14.4, `labelcerdas data validate`)."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from pydantic import ValidationError

from labelcerdas.data.schema import AnnotationRecord, find_image_path
from labelcerdas.lexicon import Lexicon


@dataclass
class DatasetReport:
    total: int = 0
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    by_split: dict[str, int] = field(default_factory=dict)
    by_source: dict[str, int] = field(default_factory=dict)
    category_counts: dict[str, int] = field(default_factory=dict)
    unique_products: int = 0

    @property
    def ok(self) -> bool:
        return not self.errors


def validate_dataset(
    annotations_dir: str | Path,
    images_dir: str | Path,
    lexicon: Lexicon | None = None,
) -> DatasetReport:
    """Validate annotation JSONs, linked images, lexicon keys, and zero val/test product leak."""
    lex = lexicon or Lexicon.load()
    ann_root = Path(annotations_dir)
    img_root = Path(images_dir)
    report = DatasetReport(category_counts={cat: 0 for cat in lex.order})

    if not ann_root.exists():
        report.errors.append(f"Direktori anotasi tidak ditemukan: {ann_root}")
        return report

    files = sorted(ann_root.glob("*.json"))
    if not files:
        report.warnings.append(f"Belum ada berkas anotasi JSON di {ann_root}.")
        return report

    seen_ids: set[str] = set()
    product_splits: dict[str, set[str]] = {}
    records: list[AnnotationRecord] = []

    for fp in files:
        try:
            raw = json.loads(fp.read_text(encoding="utf-8"))
            rec = AnnotationRecord.model_validate(raw)
        except (OSError, ValueError, ValidationError) as exc:
            report.errors.append(f"{fp.name}: skema tidak valid ({exc})")
            continue

        records.append(rec)
        if rec.image_id in seen_ids:
            report.errors.append(f"{fp.name}: duplikat image_id '{rec.image_id}'")
        seen_ids.add(rec.image_id)

        if find_image_path(rec, img_root) is None:
            report.errors.append(f"{fp.name}: gambar untuk '{rec.image_id}' tidak ditemukan")

        for cat in rec.allergens_gt:
            if cat not in report.category_counts:
                report.errors.append(f"{fp.name}: kategori alergen tidak dikenal '{cat}'")
            else:
                report.category_counts[cat] += 1

        report.by_split[rec.split] = report.by_split.get(rec.split, 0) + 1
        report.by_source[rec.source] = report.by_source.get(rec.source, 0) + 1
        product_splits.setdefault(rec.product_id, set()).add(rec.split)

    report.total = len(records)
    report.unique_products = len(product_splits)

    # PRD A5 & §14.4: no product may appear in both val and test.
    for pid, splits in sorted(product_splits.items()):
        if "val" in splits and "test" in splits:
            report.errors.append(
                f"Kebocoran data: product_id '{pid}' muncul di set val sekaligus test."
            )

    if "synthetic" in report.by_source and (
        "local" in report.by_source or "off" in report.by_source
    ):
        report.errors.append(
            "Data sintetis tercampur dengan data nyata (dilarang oleh PRD FR-SYN-03)."
        )

    for cat, count in report.category_counts.items():
        if report.total > 0 and count < 5:
            report.warnings.append(
                f"Kategori '{cat}' hanya memiliki {count} contoh positif "
                "(n < 5; laporkan deskriptif)."
            )

    return report
