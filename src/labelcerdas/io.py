"""Image loading, validation, EXIF fix, resize and light quality estimation (FR-IMG)."""

from __future__ import annotations

import io
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from labelcerdas.config import QualityConfig
from labelcerdas.models import ImageQuality

MAX_BYTES = 15 * 1024 * 1024
ALLOWED_FORMATS = frozenset({"JPEG", "PNG", "WEBP"})


class ImageError(Exception):
    """Raised for unusable input images. The message is user-facing (Indonesian)."""


def load_image(source: bytes | str | Path, max_side: int = 2000) -> np.ndarray:
    """Return an RGB-to-BGR uint8 array (H, W, 3), EXIF-oriented, longest side <= max_side."""
    if isinstance(source, (str, Path)):
        try:
            p = Path(source)
            if p.stat().st_size > MAX_BYTES:
                raise ImageError("Berkas terlalu besar (maksimal 15 MB).")
            data = p.read_bytes()
        except OSError as exc:
            raise ImageError("Berkas tidak dapat dibaca.") from exc
    else:
        data = source
    if len(data) == 0:
        raise ImageError("Berkas kosong.")
    if len(data) > MAX_BYTES:
        raise ImageError("Berkas terlalu besar (maksimal 15 MB).")
    try:
        with Image.open(io.BytesIO(data)) as im:
            fmt = im.format
            if fmt not in ALLOWED_FORMATS:
                raise ImageError("Format gambar tidak didukung. Gunakan JPG, PNG, atau WebP.")
            im.load()
            oriented = ImageOps.exif_transpose(im)
            rgb = oriented.convert("RGB")
    except ImageError:
        raise
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as exc:
        raise ImageError("Berkas bukan gambar yang valid atau rusak.") from exc
    arr = np.asarray(rgb, dtype=np.uint8)[:, :, ::-1]
    return resize_max_side(np.ascontiguousarray(arr), max_side)


def resize_max_side(img: np.ndarray, max_side: int) -> np.ndarray:
    h, w = img.shape[:2]
    longest = max(h, w)
    if longest <= max_side:
        return img
    scale = max_side / longest
    new_size = (max(1, round(w * scale)), max(1, round(h * scale)))
    out: np.ndarray = cv2.resize(img, new_size, interpolation=cv2.INTER_AREA)
    return out


def estimate_quality(img: np.ndarray, cfg: QualityConfig | None = None) -> ImageQuality:
    """Blur (Laplacian variance), brightness (mean gray), glare (saturated pixel fraction)."""
    cfg = cfg or QualityConfig()
    gray = img if img.ndim == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    blur = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    brightness = float(gray.mean())
    saturated = float((gray >= cfg.saturated_level).mean())
    warnings: list[str] = []
    if blur < cfg.blur_min:
        warnings.append("Gambar tampak buram. Coba potret ulang dengan fokus yang lebih tajam.")
    if brightness < cfg.dark_max:
        warnings.append("Gambar terlalu gelap. Coba potret ulang dengan cahaya yang lebih terang.")
    if saturated > cfg.saturated_max:
        warnings.append("Terdapat pantulan cahaya (glare). Coba ubah sudut pemotretan.")
    return ImageQuality(
        blur_score=blur, brightness=brightness, saturated_fraction=saturated, warnings=warnings
    )
