# LabelCerdas

Penapis awal alergen pada label kemasan pangan (OCR + string matching). Lihat [docs/PRD.md](docs/PRD.md).

> LabelCerdas hanyalah alat bantu penapis awal, bukan jaminan produk bebas alergen. Sistem dapat keliru akibat derau visual, teks terpotong, kesalahan baca OCR, atau istilah yang belum ada di kamus, dan tidak dapat mendeteksi risiko kontaminasi silang yang tidak tertulis di label. Pengguna dengan alergi serius wajib membaca label asli dan berkonsultasi dengan tenaga medis.

## Setup (Windows / Linux)
```
pip install uv
python tasks.py setup
python tasks.py check
```
Linux/Docker juga dapat memakai `make setup && make check`.

Ekstra OCR opsional: `uv sync --extra paddle` atau `--extra easyocr` (pasang di lingkungan terpisah bila konflik).

## Status
Fase 0 (Fondasi). Lihat CHANGELOG.md.
