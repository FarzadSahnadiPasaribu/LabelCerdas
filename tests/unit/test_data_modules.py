"""Unit tests for data schema, validator, product-grouped splitting, synth, and OFF fetcher."""

from __future__ import annotations

from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import cv2
import numpy as np
import pytest

from labelcerdas.data.openfoodfacts import USER_AGENT, fetch_openfoodfacts, map_off_allergens
from labelcerdas.data.schema import AnnotationRecord, save_annotation
from labelcerdas.data.split import assign_product_splits, grouped_k_fold, write_split_manifest
from labelcerdas.data.synth import generate_synthetic_dataset
from labelcerdas.data.validate import validate_dataset


def _make_record(
    iid: str,
    pid: str,
    *,
    source: str = "local",
    split: str = "dev",
    allergens: dict[str, str] | None = None,
    packaging: str = "flexible",
) -> AnnotationRecord:
    return AnnotationRecord.model_validate(
        {
            "image_id": iid,
            "product_id": pid,
            "source": source,
            "source_ref": None,
            "license": "own" if source == "local" else source,
            "packaging": packaging,
            "language": ["id"],
            "conditions": [],
            "roi_text_gt": "Komposisi: tepung terigu, gula",
            "allergens_gt": allergens or {"gluten": "contains"},
            "split": split,
            "annotator": "ab",
            "notes": "",
        }
    )


def test_product_split_has_zero_product_leakage_between_val_and_test() -> None:
    """PRD §14.4: no product may appear in both val and test."""
    records: list[AnnotationRecord] = []
    for p in range(30):
        n_photos = (p % 3) + 1
        cat = ["susu", "gluten", "telur"][p % 3]
        pkg = "flexible" if p % 2 == 0 else "rigid"
        for k in range(n_photos):
            records.append(
                _make_record(
                    f"img_{p:02d}_{k}",
                    f"prod_{p:02d}",
                    allergens={cat: "contains"},
                    packaging=pkg,
                )
            )
    a1 = assign_product_splits(records, val_ratio=0.4, seed=42)
    a2 = assign_product_splits(records, val_ratio=0.4, seed=42)
    assert a1 == a2  # deterministic

    val_prods = {r.product_id for r in records if a1[r.image_id] == "val"}
    test_prods = {r.product_id for r in records if a1[r.image_id] == "test"}
    assert val_prods and test_prods
    assert val_prods.isdisjoint(test_prods), "Leakage: product in both val and test!"


def test_grouped_k_fold_zero_leakage() -> None:
    records = [_make_record(f"i_{p}_{k}", f"p_{p}") for p in range(15) for k in range(2)]
    folds = grouped_k_fold(records, k=5, seed=42)
    assert len(folds) == 5
    by_id = {r.image_id: r.product_id for r in records}
    seen_held: set[str] = set()
    for train_ids, held_ids in folds:
        tr_p = {by_id[i] for i in train_ids}
        he_p = {by_id[i] for i in held_ids}
        assert tr_p.isdisjoint(he_p)
        seen_held.update(held_ids)
    assert seen_held == set(by_id)


def test_validator_catches_product_leakage_and_mixed_synthetic(tmp_path: Path) -> None:
    img_dir = tmp_path / "imgs"
    ann_dir = tmp_path / "anns"
    img_dir.mkdir()
    ann_dir.mkdir()

    for iid in ("a1", "a2", "a3"):
        cv2.imwrite(str(img_dir / f"{iid}.jpg"), np.full((30, 30, 3), 200, np.uint8))

    # Same product_id in both val and test -> leakage error!
    save_annotation(_make_record("a1", "p1", split="val"), ann_dir / "a1.json")
    save_annotation(_make_record("a2", "p1", split="test"), ann_dir / "a2.json")
    # Mixing synthetic with local -> FR-SYN-03 error!
    save_annotation(_make_record("a3", "p2", source="synthetic", split="test"), ann_dir / "a3.json")

    rep = validate_dataset(ann_dir, img_dir)
    assert not rep.ok
    joined = "\n".join(rep.errors)
    assert "Kebocoran data" in joined
    assert "sintetis tercampur" in joined


def test_validator_catches_missing_image_and_unknown_category(tmp_path: Path) -> None:
    ann_dir = tmp_path / "anns"
    img_dir = tmp_path / "imgs"
    ann_dir.mkdir()
    img_dir.mkdir()
    save_annotation(
        _make_record("ghost", "p1", allergens={"moluska": "contains"}), ann_dir / "g.json"
    )
    rep = validate_dataset(ann_dir, img_dir)
    assert not rep.ok
    joined = "\n".join(rep.errors)
    assert "tidak ditemukan" in joined
    assert "tidak dikenal" in joined


def test_synthetic_generator_produces_valid_split_dataset(tmp_path: Path) -> None:
    recs = generate_synthetic_dataset(tmp_path, n=16, seed=42, val_ratio=0.4)
    assert len(recs) == 16
    assert all(r.source == "synthetic" and r.license == "synthetic" for r in recs)
    rep = validate_dataset(tmp_path / "annotations", tmp_path / "images")
    assert rep.ok, rep.errors
    assert rep.by_split.get("val", 0) > 0 and rep.by_split.get("test", 0) > 0
    assert (tmp_path / "splits.json").exists()
    # Write manifest helper check
    assignment = {r.image_id: r.split for r in recs}
    m = write_split_manifest(assignment, recs, tmp_path / "m.json", seed=42, val_ratio=0.4)
    assert m.exists()


def test_map_off_allergens() -> None:
    mapped = map_off_allergens(["en:milk", "en:gluten"], ["en:peanuts", "en:milk"])
    # contains overrides may_contain for milk
    assert mapped == {"susu": "contains", "gluten": "contains", "kacang_tanah": "may_contain"}


def test_fetch_openfoodfacts_respects_user_agent_and_weak_labels(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr("labelcerdas.data.openfoodfacts.time.sleep", lambda _s: None)
    sess = MagicMock()
    search_resp = MagicMock()
    search_resp.status_code = 200
    search_resp.json.return_value = {
        "products": [
            {
                "code": "8991234567890",
                "ingredients_text_id": "Komposisi: tepung terigu, gula, susu bubuk.",
                "allergens_tags": ["en:gluten", "en:milk"],
                "traces_tags": ["en:peanuts"],
                "image_ingredients_url": "https://example.org/ing.jpg",
                "lang": "id",
                "packaging_tags": ["plastic-pouch"],
            }
        ]
    }
    img_resp = MagicMock()
    img_resp.status_code = 200
    img_resp.content = b"\xff\xd8\xff\xe0fakejpg"

    calls: list[dict[str, Any]] = []

    def fake_get(url: str, **kwargs: Any) -> Any:
        calls.append({"url": url, "headers": kwargs.get("headers", {})})
        return search_resp if "api/v2/search" in url else img_resp

    sess.get.side_effect = fake_get
    recs = fetch_openfoodfacts(tmp_path, limit=1, session=sess)
    assert len(recs) == 1
    assert recs[0].source == "off"
    assert recs[0].license == "ODbL/CC-BY-SA"
    assert "WEAK LABEL" in recs[0].notes
    assert recs[0].allergens_gt == {
        "gluten": "contains",
        "susu": "contains",
        "kacang_tanah": "may_contain",
    }
    assert all(c["headers"].get("User-Agent") == USER_AGENT for c in calls)
