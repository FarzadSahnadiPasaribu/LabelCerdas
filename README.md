# LabelCerdas

Prototipe penapis awal (*screening assistant*) informasi alergen pada kemasan makanan berbasis OCR *deep learning* (PaddleOCR & EasyOCR) dan *fuzzy string matching* berbasis kamus BPOM. Lihat [docs/PRD.md](docs/PRD.md).

> LabelCerdas hanyalah alat bantu penapis awal, bukan jaminan produk bebas alergen. Sistem dapat keliru akibat derau visual, teks terpotong, kesalahan baca OCR, atau istilah yang belum ada di kamus, dan tidak dapat mendeteksi risiko kontaminasi silang yang tidak tertulis di label. Pengguna dengan alergi serius wajib membaca label asli dan berkonsultasi dengan tenaga medis.

## Instalasi & Verifikasi (Windows / Linux)
```powershell
pip install uv
python tasks.py setup
python tasks.py check
```
Linux/Docker juga dapat memakai `make setup && make check`.

Ekstra OCR opsional (inferensi lokal CPU):
```powershell
uv sync --extra dev --extra app --extra paddle --extra easyocr
python tasks.py test-ocr
```
*(Bila drive `C:` penuh di Windows, arahkan cache ke drive lain: `UV_CACHE_DIR`, `PADDLE_PDX_CACHE_HOME`, `EASYOCR_MODULE_PATH`, `TORCH_HOME` — lihat [docs/DECISIONS.md](docs/DECISIONS.md).)*

## Menjalankan Aplikasi Demo (Streamlit)
```powershell
python tasks.py app
```
Fitur demo:
- Ambil foto lewat kamera ponsel, unggah JPG/PNG/WebP (maks. 15 MB), atau pilih contoh demo bawaan.
- Semua citra diproses di memori dan **tidak pernah disimpan ke disk**.
- Profil alergen pengguna (hanya aktif di sesi browser), sorotan citra aksesibel (ikon + teks + warna), tabel bukti, unduh JSON, dan disclaimer permanen.

## Penggunaan CLI
```powershell
# Analisis satu foto label
uv run labelcerdas analyze foto_label.jpg --engine paddle --preproc D --out result.json --vis highlight.png

# Validasi kamus alergen & dataset
uv run labelcerdas lexicon check
python tasks.py data-validate

# Data sintetis & eksperimen reproduktif
python tasks.py synth
python tasks.py experiments

# Pengambil kandidat Open Food Facts (weak label — wajib verifikasi manual)
uv run labelcerdas data fetch-off --limit 50 --out data
```

## Dokumentasi
- [docs/PRD.md](docs/PRD.md) — Product Requirements Document
- [docs/DECISIONS.md](docs/DECISIONS.md) — Catatan keputusan teknis (ADR)
- [docs/ANNOTATION_GUIDE.md](docs/ANNOTATION_GUIDE.md) — Panduan anotasi *ground truth* & Cohen's kappa
- [docs/OPEN_QUESTIONS.md](docs/OPEN_QUESTIONS.md) — Pertanyaan terbuka
- [docs/LICENSES.md](docs/LICENSES.md) — Lisensi dependensi & data

## Status
Fase 0–5 selesai. Menunggu dataset nyata beranotasi dari tim untuk **Fase 6 (Eksperimen nyata dan finalisasi)**. Lihat [CHANGELOG.md](CHANGELOG.md).
