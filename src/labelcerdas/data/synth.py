"""Synthetic food label generator for smoke testing & dev (PRD FR-SYN-01..03).

Synthetic results MUST NEVER be mixed into main research metrics (FR-SYN-03).
"""

from __future__ import annotations

import math
import random
from pathlib import Path

import cv2
import numpy as np

from labelcerdas.data.schema import AnnotationRecord, PresenceType, save_annotation
from labelcerdas.data.split import assign_product_splits, write_split_manifest
from labelcerdas.lexicon import Lexicon

_SAFE_FILLERS_ID = [
    "gula",
    "garam",
    "air",
    "minyak nabati",
    "pengembang",
    "perisa vanila",
    "kakao bubuk",
    "bawang putih",
    "lada putih",
    "tepung beras",
    "tepung tapioka",
    "mentega kakao",
    "kacang hijau",
    "santan",
]

_SAFE_FILLERS_EN = [
    "sugar",
    "salt",
    "water",
    "palm oil",
    "corn starch",
    "rice flour",
    "cocoa butter",
    "yeast extract",
    "coconut milk",
    "natural flavor",
]

# Representative terms per category for realistic ID/EN synthetic packaging labels.
_CATEGORY_TERMS: dict[str, tuple[list[str], list[str]]] = {
    "susu": (
        ["susu bubuk", "susu skim", "whey", "keju", "mentega", "laktosa"],
        ["milk powder", "whey protein", "butter", "cheese"],
    ),
    "telur": (
        ["telur", "putih telur", "bubuk telur", "mayones"],
        ["egg powder", "egg white", "mayonnaise"],
    ),
    "ikan": (
        ["ikan teri", "ekstrak ikan", "saus ikan", "tuna"],
        ["fish sauce", "salmon", "fish oil"],
    ),
    "krustasea": (["udang", "terasi", "ebi", "kaldu udang"], ["shrimp", "prawn", "shrimp paste"]),
    "kacang_tanah": (
        ["kacang tanah", "selai kacang", "mentega kacang"],
        ["peanut", "peanut butter", "peanut oil"],
    ),
    "kacang_pohon": (
        ["kacang almond", "kacang mete", "kenari", "hazelnut"],
        ["almond", "cashew", "walnut", "hazelnut"],
    ),
    "kedelai": (
        ["lesitin kedelai", "kecap manis", "susu kedelai", "protein kedelai"],
        ["soy lecithin", "soy sauce", "soybean oil"],
    ),
    "gluten": (
        ["tepung terigu", "gandum", "ekstrak malt", "havermut"],
        ["wheat flour", "barley malt", "oats", "wheat starch"],
    ),
    "sulfit": (
        ["natrium metabisulfit", "ins 223", "sulfit", "e224"],
        ["sodium metabisulfite", "sulfite", "e220"],
    ),
}


def _build_label_spec(
    idx: int, rng: random.Random, cats: list[str]
) -> tuple[list[str], str, dict[str, PresenceType], list[str], str]:
    """Return (all_lines, roi_text_gt, allergens_gt, languages, packaging)."""
    is_en = rng.random() < 0.30
    langs = ["en"] if is_en else (["id", "en"] if rng.random() < 0.25 else ["id"])
    packaging = "flexible" if rng.random() < 0.65 else "rigid"

    # Guarantee balanced coverage across all 9 categories + ~15% clean no-allergen labels.
    allergens_gt: dict[str, PresenceType] = {}
    chosen_contains: list[str] = []
    chosen_traces: list[str] = []
    fillers = _SAFE_FILLERS_EN if is_en else _SAFE_FILLERS_ID
    ingredients = rng.sample(fillers, k=rng.randint(3, 5))

    if idx % 7 != 0:
        primary_cat = cats[idx % len(cats)]
        n_extra = rng.choice([0, 1, 1, 2])
        other_cats = rng.sample([c for c in cats if c != primary_cat], k=n_extra)
        for c in [primary_cat, *other_cats]:
            id_t, en_t = _CATEGORY_TERMS[c]
            term = rng.choice(en_t if is_en else id_t)
            if rng.random() < 0.22 and c != primary_cat:
                chosen_traces.append(term)
                allergens_gt[c] = "may_contain"
            else:
                chosen_contains.append(term)
                allergens_gt[c] = "contains"
    ingredients = chosen_contains + ingredients
    rng.shuffle(ingredients)

    header = "Ingredients:" if is_en else rng.choice(["Komposisi:", "Daftar Bahan:"])
    ing_text = f"{header} {', '.join(ingredients)}."

    # Wrap ingredient text to ~44 chars per line.
    roi_lines: list[str] = []
    words = ing_text.split()
    cur = ""
    for w in words:
        if len(cur) + len(w) + 1 > 44 and cur:
            roi_lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        roi_lines.append(cur)

    trace_line = ""
    if chosen_traces:
        prefix = "May contain" if is_en else "Dapat mengandung"
        conj = " and " if is_en else " dan "
        trace_line = f"{prefix} {conj.join(chosen_traces)}."

    all_lines = [
        f"PRODUK SINTETIS #{idx + 1:03d}",
        *roi_lines,
        "Diproduksi oleh PT Simulasi Pangan" if not is_en else "Produced by Demo Foods Ltd",
        "BPOM RI MD 1234567890" if not is_en else "Net Weight 120g",
    ]
    if trace_line:
        all_lines.append(trace_line)

    gt_lines = [*roi_lines, trace_line] if trace_line else list(roi_lines)
    roi_text_gt = " ".join(gt_lines)
    return all_lines, roi_text_gt, allergens_gt, langs, packaging


def _render_and_augment(
    lines: list[str], rng: random.Random, packaging: str
) -> tuple[np.ndarray, list[str]]:
    """Render lines on a synthetic packaging patch and apply visual augmentations."""
    conditions: list[str] = []
    small_text = rng.random() < 0.30
    font_scale = 0.58 if small_text else rng.uniform(0.72, 0.90)
    if small_text:
        conditions.append("small_text")
    thickness = 1 if small_text else 2
    line_h = int(42 * font_scale + 16)
    h = max(240, 60 + line_h * len(lines))
    w = 780

    low_contrast = rng.random() < 0.25
    bg_base = rng.randint(155, 195) if low_contrast else rng.randint(225, 250)
    fg_base = rng.randint(95, 125) if low_contrast else rng.randint(10, 40)
    if low_contrast:
        conditions.append("low_contrast")

    bg_color = (
        int(np.clip(bg_base + rng.randint(-15, 10), 0, 255)),
        int(np.clip(bg_base + rng.randint(-10, 10), 0, 255)),
        int(np.clip(bg_base + rng.randint(-10, 15), 0, 255)),
    )
    img: np.ndarray = np.full((h, w, 3), bg_color, dtype=np.uint8)
    y = 44
    for i, text in enumerate(lines):
        scale = font_scale * (1.05 if i == 0 else 1.0)
        cv2.putText(
            img,
            text,
            (28, y),
            cv2.FONT_HERSHEY_SIMPLEX,
            scale,
            (fg_base, fg_base, fg_base),
            thickness,
            cv2.LINE_AA,
        )
        y += line_h

    # Mild skew
    if rng.random() < 0.45:
        angle = rng.uniform(-7.0, 7.0)
        if abs(angle) >= 1.5:
            mat = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
            img = cv2.warpAffine(img, mat, (w, h), borderMode=cv2.BORDER_REPLICATE)
            conditions.append("skew")

    # Mild perspective warp (simulates flexible curved pouch)
    if packaging == "flexible" and rng.random() < 0.35:
        d = int(rng.uniform(8, 22))
        src = np.array([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]], dtype=np.float32)
        dst = np.array(
            [[d, 0], [w - 1 - d, d // 2], [w - 1, h - 1], [0, h - 1 - d // 2]], dtype=np.float32
        )
        img = cv2.warpPerspective(
            img, cv2.getPerspectiveTransform(src, dst), (w, h), borderMode=cv2.BORDER_REPLICATE
        )
        conditions.append("curved")

    # Specular glare blob
    if rng.random() < 0.35:
        gx = rng.randint(w // 4, 3 * w // 4)
        gy = rng.randint(h // 4, 3 * h // 4)
        rad = rng.randint(35, 80)
        yy, xx = np.ogrid[:h, :w]
        dist = np.sqrt((xx - gx) ** 2 + (yy - gy) ** 2)
        blob = np.clip(1.0 - dist / max(1, rad), 0.0, 1.0) ** 2
        img = np.clip(img.astype(np.float32) + blob[:, :, None] * 140.0, 0, 255).astype(np.uint8)
        conditions.append("glare")

    # Mild blur
    if rng.random() < 0.25:
        img = cv2.GaussianBlur(img, (3, 3), 0)
        conditions.append("blur")

    # Low light
    if rng.random() < 0.20:
        img = np.clip(img.astype(np.float32) * 0.55, 0, 255).astype(np.uint8)
        conditions.append("low_light")

    # Sensor noise
    np_rng = np.random.default_rng(rng.randint(0, 2**31 - 1))
    sigma = rng.uniform(2.0, 7.0)
    noise = np_rng.normal(0.0, sigma, img.shape)
    img = np.clip(img.astype(np.float32) + noise, 0, 255).astype(np.uint8)

    # JPEG compression artifact roundtrip
    quality = rng.randint(55, 90)
    ok, buf = cv2.imencode(".jpg", img, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
    if ok:
        decoded = cv2.imdecode(buf, cv2.IMREAD_COLOR)
        if decoded is not None:
            img = decoded

    return img, sorted(set(conditions))


def generate_synthetic_dataset(
    out_dir: str | Path,
    *,
    n: int = 200,
    seed: int = 42,
    val_ratio: float = 0.4,
    lexicon: Lexicon | None = None,
) -> list[AnnotationRecord]:
    """Generate `n` synthetic label images + annotations + product-grouped val/test split."""
    lex = lexicon or Lexicon.load()
    root = Path(out_dir)
    img_dir = root / "images"
    ann_dir = root / "annotations"
    img_dir.mkdir(parents=True, exist_ok=True)
    ann_dir.mkdir(parents=True, exist_ok=True)

    rng = random.Random(seed)
    records: list[AnnotationRecord] = []
    # Group every 1-2 images into the same product_id to exercise product-level splitting.
    prod_counter = 0
    for i in range(n):
        if i == 0 or rng.random() < 0.70:
            prod_counter += 1
        pid = f"syn_prod_{prod_counter:04d}"
        iid = f"syn_{i + 1:04d}"
        lines, roi_gt, allergens_gt, langs, pkg = _build_label_spec(i, rng, lex.order)
        img, conditions = _render_and_augment(lines, rng, pkg)
        img_path = img_dir / f"{iid}.jpg"
        cv2.imwrite(str(img_path), img, [int(cv2.IMWRITE_JPEG_QUALITY), 88])
        rec = AnnotationRecord(
            image_id=iid,
            product_id=pid,
            source="synthetic",
            source_ref=None,
            license="synthetic",
            packaging="flexible" if pkg == "flexible" else "rigid",
            language=langs,
            conditions=conditions,
            roi_text_gt=roi_gt,
            allergens_gt=allergens_gt,
            split="dev",
            annotator="synth_gen",
            notes=f"synthetic seed={seed} — BUKAN DATA NYATA",
        )
        records.append(rec)

    if len({r.product_id for r in records}) >= 2 and 0.0 < val_ratio < 1.0:
        assignment = assign_product_splits(records, val_ratio=val_ratio, seed=seed)
        for rec in records:
            rec.split = assignment[rec.image_id]
        write_split_manifest(
            assignment,
            records,
            root / "splits.json",
            seed=seed,
            val_ratio=val_ratio,
        )

    for rec in records:
        save_annotation(rec, ann_dir / f"{rec.image_id}.json")

    # Keep deterministic math import used if needed in future curve warp
    _ = math.pi
    return records
