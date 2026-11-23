from __future__ import annotations

import io
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from labelcerdas.config import QualityConfig
from labelcerdas.io import MAX_BYTES, ImageError, estimate_quality, load_image


def _png_bytes(
    size: tuple[int, int] = (40, 30), color: tuple[int, int, int] = (200, 10, 10)
) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, format="PNG")
    return buf.getvalue()


def test_load_png_bytes_returns_bgr() -> None:
    img = load_image(_png_bytes())
    assert img.shape == (30, 40, 3) and img.dtype == np.uint8
    assert tuple(img[0, 0]) == (10, 10, 200)  # BGR


@pytest.mark.parametrize("fmt", ["JPEG", "WEBP"])
def test_other_formats(fmt: str) -> None:
    buf = io.BytesIO()
    Image.new("RGB", (20, 20), (1, 2, 3)).save(buf, format=fmt)
    assert load_image(buf.getvalue()).shape == (20, 20, 3)


def test_resize_keeps_aspect_ratio() -> None:
    img = load_image(_png_bytes((400, 200)), max_side=100)
    assert img.shape[:2] == (50, 100)


def test_no_upscale() -> None:
    assert load_image(_png_bytes((40, 20)), max_side=2000).shape[:2] == (20, 40)


def test_exif_orientation_applied() -> None:
    im = Image.new("RGB", (40, 20), (0, 0, 0))
    exif = Image.Exif()
    exif[0x0112] = 6  # rotate 90 CW when displayed
    buf = io.BytesIO()
    im.save(buf, format="JPEG", exif=exif)
    assert load_image(buf.getvalue()).shape[:2] == (40, 20)


@pytest.mark.parametrize(
    "data",
    [b"", b"not an image", b"\x89PNG\r\n\x1a\n garbage", _png_bytes()[:30]],
)
def test_bad_input_gives_indonesian_error(data: bytes) -> None:
    with pytest.raises(ImageError) as exc:
        load_image(data)
    assert str(exc.value)


def test_too_large() -> None:
    with pytest.raises(ImageError, match="terlalu besar"):
        load_image(b"0" * (MAX_BYTES + 1))


def test_unsupported_format() -> None:
    buf = io.BytesIO()
    Image.new("RGB", (10, 10)).save(buf, format="BMP")
    with pytest.raises(ImageError, match="tidak didukung"):
        load_image(buf.getvalue())


def test_missing_file(tmp_path: Path) -> None:
    with pytest.raises(ImageError):
        load_image(tmp_path / "nope.png")


def test_load_from_path(tmp_path: Path) -> None:
    p = tmp_path / "a.png"
    p.write_bytes(_png_bytes())
    assert load_image(p).shape == (30, 40, 3)


def test_quality_flags() -> None:
    rng = np.random.default_rng(0)
    sharp = rng.integers(60, 200, (100, 100), dtype=np.uint8)
    q = estimate_quality(sharp)
    assert not q.warnings
    blurry = np.full((100, 100), 128, np.uint8)
    assert any("buram" in w for w in estimate_quality(blurry).warnings)
    dark = np.zeros((100, 100), np.uint8)
    assert any("gelap" in w for w in estimate_quality(dark).warnings)
    glare = np.full((100, 100), 255, np.uint8)
    q = estimate_quality(glare, QualityConfig())
    assert q.saturated_fraction == 1.0 and any("glare" in w for w in q.warnings)


def test_quality_warnings_never_claim_safety() -> None:
    q = estimate_quality(np.zeros((10, 10, 3), np.uint8))
    for w in q.warnings:
        assert "aman" not in w.lower().split()
