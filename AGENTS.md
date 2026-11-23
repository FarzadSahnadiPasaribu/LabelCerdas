# AGENTS.md — LabelCerdas
Baca docs/PRD.md sebelum bekerja. PRD adalah sumber kebenaran.

## Aturan
- Rencanakan dulu (Implementation Plan), kerjakan satu fase PRD §13 per sesi, berhenti di gerbang manusia.
- Inti domain (normalize, lexicon, match, eval) = Python murni, tanpa import OCR/GPU.
- Jangan pernah menulis keluaran/UI yang menyatakan produk "aman" atau "bebas alergen" (PRD §3.2).
- Semua ambang di configs/, bukan di kode. Semua random pakai seed dari config.
- Versi dependensi dipin; verifikasi dokumentasi resmi PaddleOCR/EasyOCR sebelum memakai API.
- Setiap perubahan: tes + `make check` hijau + update CHANGELOG.md.
- Jangan menyimpan gambar pengguna, jangan commit data besar/rahasia.
- Hal ambigu → catat di docs/OPEN_QUESTIONS.md, pakai asumsi default PRD §16, lanjut.
- Kode/commit dalam bahasa Inggris (Conventional Commits). UI dalam bahasa Indonesia.
- Dilarang mencampur data sintetis ke metrik utama laporan.
