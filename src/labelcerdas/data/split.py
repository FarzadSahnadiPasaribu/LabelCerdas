"""Product-grouped train/val/test splitting and grouped k-fold (PRD §8.3, A5)."""

from __future__ import annotations

import json
import random
from collections.abc import Sequence
from pathlib import Path
from typing import Literal

from labelcerdas.data.schema import AnnotationRecord, SplitType


def _product_strata(records: Sequence[AnnotationRecord]) -> str:
    """Coarse stratification key per product: packaging + primary allergen bucket."""
    pkg = records[0].packaging
    cats = sorted({c for r in records for c in r.allergens_gt})
    primary = cats[0] if cats else "none"
    return f"{pkg}:{primary}"


def assign_product_splits(
    records: Sequence[AnnotationRecord],
    *,
    val_ratio: float = 0.4,
    seed: int = 42,
) -> dict[str, SplitType]:
    """Return mapping `image_id -> 'val' | 'test'` grouped strictly by `product_id`."""
    if not 0.0 < val_ratio < 1.0:
        raise ValueError("val_ratio harus berada di antara 0 dan 1.")

    by_product: dict[str, list[AnnotationRecord]] = {}
    for rec in records:
        by_product.setdefault(rec.product_id, []).append(rec)

    if len(by_product) < 2:
        raise ValueError("Minimal dibutuhkan 2 product_id berbeda untuk pembagian val/test.")

    rng = random.Random(seed)
    strata: dict[str, list[str]] = {}
    for pid, recs in sorted(by_product.items()):
        strata.setdefault(_product_strata(recs), []).append(pid)

    ordered_pids: list[str] = []
    for key in sorted(strata):
        group = list(strata[key])
        rng.shuffle(group)
        ordered_pids.extend(group)

    # Greedy assignment preserving target val image ratio while keeping products intact.
    target_val_imgs = max(1, round(len(records) * val_ratio))
    val_pids: set[str] = set()
    test_pids: set[str] = set()
    val_count = 0

    for idx, pid in enumerate(ordered_pids):
        remaining = len(ordered_pids) - idx
        n_imgs = len(by_product[pid])
        if not test_pids and remaining == 1:
            test_pids.add(pid)
        elif not val_pids and remaining == 1:
            val_pids.add(pid)
        elif val_count + n_imgs <= target_val_imgs or (
            val_count < target_val_imgs
            and abs(val_count + n_imgs - target_val_imgs) < abs(val_count - target_val_imgs)
        ):
            val_pids.add(pid)
            val_count += n_imgs
        else:
            test_pids.add(pid)

    if not val_pids or not test_pids:
        # Ensure both splits are non-empty when >= 2 products exist.
        first = ordered_pids[0]
        val_pids = {first}
        test_pids = set(ordered_pids[1:])

    assignment: dict[str, SplitType] = {}
    for pid, recs in by_product.items():
        split: Literal["val", "test"] = "val" if pid in val_pids else "test"
        for r in recs:
            assignment[r.image_id] = split
    return assignment


def grouped_k_fold(
    records: Sequence[AnnotationRecord], *, k: int = 5, seed: int = 42
) -> list[tuple[list[str], list[str]]]:
    """Return k folds of (train_val_image_ids, heldout_image_ids) grouped by product_id (§8.3)."""
    by_product: dict[str, list[AnnotationRecord]] = {}
    for rec in records:
        by_product.setdefault(rec.product_id, []).append(rec)
    pids = sorted(by_product)
    if len(pids) < k:
        raise ValueError(f"Jumlah produk ({len(pids)}) lebih kecil dari k={k}.")
    rng = random.Random(seed)
    rng.shuffle(pids)

    buckets: list[list[str]] = [[] for _ in range(k)]
    bucket_sizes = [0] * k
    for pid in pids:
        target = min(range(k), key=lambda i: bucket_sizes[i])
        buckets[target].append(pid)
        bucket_sizes[target] += len(by_product[pid])

    folds: list[tuple[list[str], list[str]]] = []
    for f in range(k):
        held_pids = set(buckets[f])
        held = [r.image_id for pid in buckets[f] for r in by_product[pid]]
        rest = [r.image_id for pid in pids if pid not in held_pids for r in by_product[pid]]
        folds.append((rest, held))
    return folds


def write_split_manifest(
    assignment: dict[str, SplitType],
    records: Sequence[AnnotationRecord],
    out_path: str | Path,
    *,
    seed: int,
    val_ratio: float,
) -> Path:
    val_ids = sorted(k for k, v in assignment.items() if v == "val")
    test_ids = sorted(k for k, v in assignment.items() if v == "test")
    by_id = {r.image_id: r.product_id for r in records}
    val_prods = sorted({by_id[i] for i in val_ids if i in by_id})
    test_prods = sorted({by_id[i] for i in test_ids if i in by_id})
    assert not (set(val_prods) & set(test_prods)), "Product leakage detected!"
    payload = {
        "seed": seed,
        "val_ratio": val_ratio,
        "group_by": "product_id",
        "val_images": val_ids,
        "test_images": test_ids,
        "val_products": val_prods,
        "test_products": test_prods,
    }
    p = Path(out_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return p
