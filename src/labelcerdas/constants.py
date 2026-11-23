"""User-facing safety constants and forbidden-claim checks (PRD §3.2, FR-OUT-03/04)."""

from __future__ import annotations

import re

# Verbatim disclaimer from PRD FR-OUT-03 — do NOT alter without human approval.
DISCLAIMER_TEXT = (
    "LabelCerdas hanyalah alat bantu penapis awal, bukan jaminan produk bebas alergen. "
    "Sistem dapat keliru akibat derau visual, teks terpotong, kesalahan baca OCR, atau "
    "istilah yang belum ada di kamus, dan tidak dapat mendeteksi risiko kontaminasi silang "
    "yang tidak tertulis di label. Pengguna dengan alergi serius wajib membaca label asli "
    "dan berkonsultasi dengan tenaga medis."
)

# Verbatim empty-detection message from PRD §3.2 S1.
NO_ALLERGEN_MESSAGE = (
    "Tidak ditemukan istilah alergen pada teks yang berhasil dibaca. "
    "Ini bukan jaminan produk bebas alergen."
)

EMPTY_TEXT_WARNING = (
    "Tidak ada teks yang berhasil dibaca dari gambar. "
    "Coba potret ulang bagian komposisi dengan jarak lebih dekat dan pencahayaan cukup."
)

ROI_NOT_FOUND_WARNING = (
    "Bagian komposisi tidak ditemukan secara eksplisit; seluruh teks pada gambar diproses. "
    "Harap periksa label asli dengan teliti."
)

LOW_OCR_CONF_WARNING = (
    "Sebagian teks terbaca dengan tingkat kepercayaan OCR rendah. "
    "Disarankan memotret ulang label agar lebih jelas."
)

TIER_LABELS: dict[str, str] = {
    "DETECTED": "[!] TERDETEKSI",
    "REVIEW": "[?] PERLU DICEK",
    "NOT_FOUND": "[-] TIDAK DITEMUKAN",
}

STATEMENT_LABELS: dict[str, str] = {
    "CONTAINS": "Mengandung",
    "MAY_CONTAIN": "Dapat mengandung / jejak",
    "FREE_FROM": "Label menyatakan bebas (tetap verifikasi)",
}

# Approved verbatim phrases that explicitly negate safety guarantees (S1, FR-OUT-03).
_APPROVED_NEGATIONS: tuple[str, ...] = (
    DISCLAIMER_TEXT.lower(),
    NO_ALLERGEN_MESSAGE.lower(),
    "bukan jaminan produk bebas alergen",
)

# FR-OUT-04: forbidden safety conclusions in system UI/outputs.
_FORBIDDEN_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\baman\b", re.IGNORECASE),
    re.compile(r"\bbebas\s+alergen\b", re.IGNORECASE),
    re.compile(r"\btidak\s+mengandung\s+alergen\b", re.IGNORECASE),
)


def find_forbidden_claims(text: str) -> list[str]:
    """Return forbidden safety phrases found in `text` outside approved disclaimers (FR-OUT-04)."""
    scrubbed = text.lower()
    for ok in _APPROVED_NEGATIONS:
        scrubbed = scrubbed.replace(ok, " ")
    hits: list[str] = []
    for pat in _FORBIDDEN_PATTERNS:
        for m in pat.finditer(scrubbed):
            hits.append(m.group(0))
    return hits
