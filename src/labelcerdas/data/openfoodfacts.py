"""Open Food Facts fetcher obeying User-Agent, rate limiting, and weak-label rules (§8.1, §8.5)."""

from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import Any

import requests

from labelcerdas.data.schema import AnnotationRecord, PresenceType, save_annotation

log = logging.getLogger(__name__)

OFF_SEARCH_URL = "https://world.openfoodfacts.org/api/v2/search"
USER_AGENT = "LabelCerdas/0.1 (Academic Research; Universitas Negeri Medan; contact: local)"
MIN_DELAY_S = 1.0

# Mapping OFF taxonomy tags -> LabelCerdas 9 root categories (weak labels; manual check mandatory).
OFF_TAG_MAP: dict[str, str] = {
    "en:gluten": "gluten",
    "en:crustaceans": "krustasea",
    "en:eggs": "telur",
    "en:fish": "ikan",
    "en:peanuts": "kacang_tanah",
    "en:soybeans": "kedelai",
    "en:milk": "susu",
    "en:nuts": "kacang_pohon",
    "en:sulphur-dioxide-and-sulphites": "sulfit",
}


def map_off_allergens(
    allergens_tags: list[str] | None, traces_tags: list[str] | None
) -> dict[str, PresenceType]:
    out: dict[str, PresenceType] = {}
    for tag in traces_tags or []:
        cat = OFF_TAG_MAP.get(tag.lower())
        if cat:
            out[cat] = "may_contain"
    for tag in allergens_tags or []:
        cat = OFF_TAG_MAP.get(tag.lower())
        if cat:
            out[cat] = "contains"
    return out


def fetch_openfoodfacts(
    out_dir: str | Path,
    *,
    limit: int = 50,
    country: str = "indonesia",
    delay_s: float = MIN_DELAY_S,
    session: requests.Session | None = None,
) -> list[AnnotationRecord]:
    """Download Indonesian food packaging ingredient images + weak-label draft annotations."""
    root = Path(out_dir)
    img_dir = root / "raw" / "off"
    ann_dir = root / "annotations" / "off_draft"
    img_dir.mkdir(parents=True, exist_ok=True)
    ann_dir.mkdir(parents=True, exist_ok=True)

    sess = session or requests.Session()
    headers = {"User-Agent": USER_AGENT}
    effective_delay = max(MIN_DELAY_S, delay_s)

    records: list[AnnotationRecord] = []
    page = 1
    while len(records) < limit:
        params: dict[str, Any] = {
            "countries_tags_en": country,
            "fields": (
                "code,product_name,ingredients_text,ingredients_text_id,"
                "allergens_tags,traces_tags,image_ingredients_url,lang,packaging_tags"
            ),
            "page_size": min(50, limit - len(records) + 10),
            "page": page,
        }
        resp = sess.get(OFF_SEARCH_URL, params=params, headers=headers, timeout=20)
        resp.raise_for_status()
        products = resp.json().get("products", [])
        if not products:
            break

        for prod in products:
            if len(records) >= limit:
                break
            code = str(prod.get("code", "")).strip()
            img_url = str(prod.get("image_ingredients_url", "")).strip()
            ing_text = str(
                prod.get("ingredients_text_id") or prod.get("ingredients_text") or ""
            ).strip()
            if not code or not img_url or not ing_text:
                continue

            time.sleep(effective_delay)
            img_resp = sess.get(img_url, headers=headers, timeout=20)
            if img_resp.status_code != 200 or not img_resp.content:
                continue

            iid = f"off_{code}"
            img_path = img_dir / f"{iid}.jpg"
            img_path.write_bytes(img_resp.content)

            lang = str(prod.get("lang") or "id").lower()
            pkg_tags = " ".join(prod.get("packaging_tags") or []).lower()
            packaging = (
                "rigid"
                if any(k in pkg_tags for k in ("bottle", "can", "box", "jar"))
                else "flexible"
            )

            rec = AnnotationRecord(
                image_id=iid,
                product_id=f"off_prod_{code}",
                source="off",
                source_ref=code,
                license="ODbL/CC-BY-SA",
                packaging=packaging,
                language=[lang] if lang else ["id"],
                conditions=[],
                roi_text_gt=ing_text,
                allergens_gt=map_off_allergens(prod.get("allergens_tags"), prod.get("traces_tags")),
                split="dev",
                annotator="off_weak_label",
                notes="WEAK LABEL dari Open Food Facts — wajib verifikasi manual sebelum evaluasi.",
                image_path=str(img_path),
            )
            save_annotation(rec, ann_dir / f"{iid}.json")
            records.append(rec)

        page += 1
        time.sleep(effective_delay)

    log.info("Fetched %d Open Food Facts draft records into %s", len(records), root)
    return records
