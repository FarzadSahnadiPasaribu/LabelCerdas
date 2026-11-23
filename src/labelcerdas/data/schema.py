"""Dataset annotation schema and I/O helpers (PRD §8.2)."""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

SourceType = Literal["local", "off", "synthetic"]
PackagingType = Literal["flexible", "rigid"]
PresenceType = Literal["contains", "may_contain"]
SplitType = Literal["val", "test", "dev"]

VALID_CONDITIONS = frozenset(
    {"glare", "curved", "small_text", "skew", "low_light", "cropped", "blur", "low_contrast"}
)
IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".webp")


class AnnotationRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    image_id: str = Field(min_length=1)
    product_id: str = Field(min_length=1)
    source: SourceType
    source_ref: str | None = None
    license: str = Field(min_length=1)
    packaging: PackagingType
    language: list[str] = Field(min_length=1)
    conditions: list[str] = []
    roi_text_gt: str
    allergens_gt: dict[str, PresenceType] = {}
    split: SplitType = "dev"
    annotator: str = Field(min_length=1)
    notes: str = ""
    image_path: str | None = None  # optional relative path hint


def save_annotation(record: AnnotationRecord, path: str | Path) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(record.model_dump_json(indent=2), encoding="utf-8")
    return p


def load_annotation(path: str | Path) -> AnnotationRecord:
    return AnnotationRecord.model_validate(json.loads(Path(path).read_text(encoding="utf-8")))


def load_annotations(ann_dir: str | Path) -> list[tuple[Path, AnnotationRecord]]:
    root = Path(ann_dir)
    if not root.exists():
        return []
    out: list[tuple[Path, AnnotationRecord]] = []
    for p in sorted(root.glob("*.json")):
        out.append((p, load_annotation(p)))
    return out


def find_image_path(record: AnnotationRecord, images_dir: str | Path) -> Path | None:
    base = Path(images_dir)
    if record.image_path:
        direct = Path(record.image_path)
        if direct.exists():
            return direct
        rel = base / record.image_path
        if rel.exists():
            return rel
    for ext in IMAGE_EXTS:
        cand = base / f"{record.image_id}{ext}"
        if cand.exists():
            return cand
    return None


def is_synthetic_dataset(records: Sequence[AnnotationRecord]) -> bool:
    return any(r.source == "synthetic" for r in records)
