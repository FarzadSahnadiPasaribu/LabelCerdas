"""Deterministic synthetic sample gallery & SVG photo guide for `/pindai` (Step I3: A1).

Generates 4 realistic synthetic label PNGs (clearly marked 'CONTOH FIKTIF') into
`app/static/samples/` and `static/samples/`, plus a geometric 'Lakukan / Hindari'
SVG diagram at `app/static/icons/photo-guide.svg`.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np


@dataclass(frozen=True)
class SampleSpec:
    id: str
    filename: str
    title: str
    badge: str
    demonstrates: str
    lines: tuple[str, ...]


GALLERY_SAMPLES: tuple[SampleSpec, ...] = (
    SampleSpec(
        id="1",
        filename="sample_1_standar.png",
        title="Biskuit Vanila",
        badge="Label jelas",
        demonstrates=(
            "Komposisi jelas + keterangan jejak fasilitas bersama "
            "(gluten, susu, kedelai, kacang, telur)."
        ),
        lines=(
            "BISKUIT VANILA (CONTOH FIKTIF)",
            "Komposisi: tepung terigu, gula, susu bubuk,",
            "minyak nabati, lesitin kedelai, garam.",
            "Diproduksi oleh PT Simulasi Pangan",
            "Dapat mengandung kacang tanah dan telur.",
        ),
    ),
    SampleSpec(
        id="2",
        filename="sample_2_pantulan.png",
        title="Saus Bumbu Kemasan Kilap",
        badge="Pantulan cahaya",
        demonstrates="Plastik berkilap dengan pantulan terang di tengah teks + sulfit (INS 223).",
        lines=(
            "SAUS BUMBU (CONTOH FIKTIF)",
            "Komposisi: kecap manis, air, gula, terasi,",
            "bawang putih, natrium metabisulfit (INS 223).",
            "Simpan di tempat sejuk.",
        ),
    ),
    SampleSpec(
        id="3",
        filename="sample_3_miring.png",
        title="Sereal Kantong Melengkung",
        badge="Miring 4 derajat",
        demonstrates=(
            "Kemasan fleksibel agak miring dan melengkung (havermut/gluten, susu skim, almond)."
        ),
        lines=(
            "SEREAL OAT (CONTOH FIKTIF)",
            "Komposisi: havermut (oat), susu skim, gula,",
            "potongan kacang almond, garam.",
            "Diproses di fasilitas yang juga mengolah gandum.",
        ),
    ),
    SampleSpec(
        id="4",
        filename="sample_4_kecil.png",
        title="Krimer Minuman Teks Kecil",
        badge="Teks kecil & ambigu",
        demonstrates="Ukuran huruf kecil + istilah ambigu (krimer, lesitin -> Perlu dicek).",
        lines=(
            "KRIMER MINUMAN (CONTOH FIKTIF)",
            "Komposisi: sirup glukosa, minyak nabati, krimer,",
            "lesitin, perisa vanila, garam.",
            "Tidak mengandung telur.",
        ),
    ),
)


PHOTO_GUIDE_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 156" '
    'width="560" height="156" fill="none">\n'
    '  <rect x="2" y="2" width="268" height="152" rx="6" '
    'fill="#FCFCF9" stroke="#13201B" stroke-width="1.5"/>\n'
    '  <rect x="14" y="14" width="74" height="22" rx="3" '
    'fill="#E4E9FB" stroke="#2340C7" stroke-width="1.2"/>\n'
    '  <text x="51" y="29" text-anchor="middle" font-family="sans-serif" '
    'font-size="11" font-weight="700" fill="#2340C7">LAKUKAN</text>\n'
    '  <rect x="24" y="48" width="124" height="84" rx="3" '
    'fill="#F1F3EE" stroke="#13201B" stroke-width="1.5"/>\n'
    '  <line x1="34" y1="64" x2="134" y2="64" stroke="#13201B" stroke-width="2.5"/>\n'
    '  <line x1="34" y1="78" x2="138" y2="78" stroke="#44514B" stroke-width="2"/>\n'
    '  <line x1="34" y1="90" x2="128" y2="90" stroke="#44514B" stroke-width="2"/>\n'
    '  <line x1="34" y1="102" x2="136" y2="102" stroke="#2340C7" stroke-width="2"/>\n'
    '  <path d="M18 56V44H30M154 56V44H142M18 124V136H30M154 124V136H142" '
    'stroke="#2340C7" stroke-width="2"/>\n'
    '  <text x="164" y="68" font-family="sans-serif" font-size="11.5" '
    'font-weight="600" fill="#13201B">Tegak lurus</text>\n'
    '  <text x="164" y="88" font-family="sans-serif" font-size="11.5" '
    'fill="#44514B">Cahaya merata</text>\n'
    '  <text x="164" y="108" font-family="sans-serif" font-size="11.5" '
    'fill="#44514B">Dekat komposisi</text>\n'
    '  <rect x="290" y="2" width="268" height="152" rx="6" '
    'fill="#FCFCF9" stroke="#6E7A73" stroke-width="1.5"/>\n'
    '  <rect x="302" y="14" width="74" height="22" rx="3" '
    'fill="#FFD3C8" stroke="#B3261A" stroke-width="1.2"/>\n'
    '  <text x="339" y="29" text-anchor="middle" font-family="sans-serif" '
    'font-size="11" font-weight="700" fill="#B3261A">HINDARI</text>\n'
    '  <g transform="translate(376,90) rotate(-11) translate(-62,-42)">\n'
    '    <rect x="0" y="0" width="124" height="84" rx="3" '
    'fill="#E6EAE2" stroke="#6E7A73" stroke-width="1.5"/>\n'
    '    <line x1="12" y1="20" x2="110" y2="20" stroke="#55605A" stroke-width="2"/>\n'
    '    <line x1="12" y1="36" x2="112" y2="36" stroke="#55605A" stroke-width="2"/>\n'
    '    <line x1="12" y1="52" x2="104" y2="52" stroke="#55605A" stroke-width="2"/>\n'
    '    <circle cx="66" cy="40" r="24" fill="#FCFCF9" fill-opacity="0.92"/>\n'
    "  </g>\n"
    '  <text x="452" y="68" font-family="sans-serif" font-size="11.5" '
    'font-weight="600" fill="#B3261A">Kilap lampu</text>\n'
    '  <text x="452" y="88" font-family="sans-serif" font-size="11.5" '
    'fill="#44514B">Miring tajam</text>\n'
    '  <text x="452" y="108" font-family="sans-serif" font-size="11.5" '
    'fill="#44514B">Terpotong tepi</text>\n'
    "</svg>\n"
)


def render_gallery_sample_bgr(sample_id: str) -> np.ndarray:
    """Deterministically render one of the 4 synthetic gallery sample images in BGR."""
    spec = next((s for s in GALLERY_SAMPLES if s.id == sample_id), GALLERY_SAMPLES[0])
    small = sample_id == "4"
    scale_base = 0.56 if small else 0.72
    thick = 1 if small else 2
    line_h = 36 if small else 48
    w = 820
    h = max(250, 72 + line_h * len(spec.lines))

    bg = (242, 244, 240) if sample_id != "2" else (234, 236, 232)
    img: np.ndarray = np.full((h, w, 3), bg, dtype=np.uint8)

    # Subtle label border so synthetic card looks like a printed packaging panel
    cv2.rectangle(img, (14, 14), (w - 15, h - 15), (60, 68, 64), 2)

    y = 54
    for idx, line in enumerate(spec.lines):
        sc = scale_base * (1.08 if idx == 0 else 1.0)
        color = (22, 28, 25)
        cv2.putText(img, line, (34, y), cv2.FONT_HERSHEY_SIMPLEX, sc, color, thick, cv2.LINE_AA)
        y += line_h

    if sample_id == "2":
        # Specular glare band over middle area while leaving text readable for CLAHE/OCR
        yy, xx = np.ogrid[:h, :w]
        dist = np.sqrt(((xx - 540) / 1.4) ** 2 + ((yy - 110) / 0.85) ** 2)
        blob = np.clip(1.0 - dist / 95.0, 0.0, 1.0) ** 2
        img = np.clip(img.astype(np.float32) + blob[:, :, None] * 118.0, 0, 255).astype(np.uint8)

    elif sample_id == "3":
        # Mild skew (-3.8 deg) + subtle flexible pouch perspective
        mat = cv2.getRotationMatrix2D((w / 2.0, h / 2.0), -3.8, 1.0)
        img = cv2.warpAffine(img, mat, (w, h), borderMode=cv2.BORDER_REPLICATE)
        d = 12.0
        src = np.array([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]], dtype=np.float32)
        dst = np.array(
            [[d, 0], [w - 1 - d, 5], [w - 1, h - 1], [0, h - 6]],
            dtype=np.float32,
        )
        img = cv2.warpPerspective(
            img, cv2.getPerspectiveTransform(src, dst), (w, h), borderMode=cv2.BORDER_REPLICATE
        )

    return img


def render_gallery_sample_png(sample_id: str) -> bytes:
    """Encode a gallery sample as PNG bytes (reads prebuilt static file if present)."""
    spec = next((s for s in GALLERY_SAMPLES if s.id == sample_id), None)
    if spec is None:
        raise ValueError(f"Contoh galeri tidak dikenal: {sample_id}")
    static_path = Path(__file__).resolve().parents[1] / "static" / "samples" / spec.filename
    if static_path.is_file():
        return static_path.read_bytes()
    img = render_gallery_sample_bgr(sample_id)
    ok, buf = cv2.imencode(".png", img)
    if not ok:
        raise RuntimeError("Gagal membuat PNG contoh galeri.")
    return bytes(buf.tobytes())


def write_sample_assets(repo_root: Path) -> list[Path]:
    """Write the 4 synthetic sample PNGs and `photo-guide.svg` into static folders."""
    written: list[Path] = []
    for base in (repo_root / "app" / "static" / "samples", repo_root / "static" / "samples"):
        base.mkdir(parents=True, exist_ok=True)
        for spec in GALLERY_SAMPLES:
            img = render_gallery_sample_bgr(spec.id)
            ok, buf = cv2.imencode(".png", img)
            if not ok:
                raise RuntimeError(f"Failed encoding {spec.filename}")
            out = base / spec.filename
            out.write_bytes(bytes(buf.tobytes()))
            if "app" in base.parts:
                written.append(out)

    for icon_dir in (repo_root / "app" / "static" / "icons", repo_root / "static" / "icons"):
        icon_dir.mkdir(parents=True, exist_ok=True)
        (icon_dir / "photo-guide.svg").write_text(PHOTO_GUIDE_SVG, encoding="utf-8")

    return written
