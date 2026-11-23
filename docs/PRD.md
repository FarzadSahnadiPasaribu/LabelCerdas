# PRD — LabelCerdas

**Pengenalan dan Penandaan Informasi Alergen pada Kemasan Makanan Berbasis OCR dan String Matching**

| Atribut | Isi |
|---|---|
| Versi / Status | v1.0 — Draf siap eksekusi oleh agen (Google Antigravity) |
| Tanggal | 23 November 2026 |
| Pemilik produk | Kelompok 2, Prodi Ilmu Komputer, FMIPA, Universitas Negeri Medan |
| Dosen pengampu | Dr. Hermawan Syahputra, S.Si., M.Si |
| Sumber kebenaran | Proposal Project LabelCerdas (BAB I–III). Bila PRD dan proposal berbeda, PRD ini yang berlaku, dan perbedaannya dicatat di §16 |
| Bahasa | Dokumen: Indonesia. Kode, nama variabel, komentar, commit: Inggris. Teks antarmuka pengguna: Indonesia |

---

## 0. Instruksi untuk Agen Pengembang (WAJIB DIBACA PERTAMA)

Kamu adalah agen pengembang untuk proyek ini. Aturan kerja:

1. **Baca seluruh dokumen ini sebelum menulis kode.** Setelah itu hasilkan *Implementation Plan* per fase (§13) dan tunggu persetujuan manusia sebelum mengerjakan fase berikutnya.
2. **Jangan mengarang persyaratan.** Jika ada hal yang tidak tercantum atau ambigu, catat di `docs/OPEN_QUESTIONS.md` dan lanjutkan dengan asumsi default yang tertulis di §16. Jangan berhenti hanya karena ambigu kecil.
3. **Urutan prioritas keputusan:** (1) keselamatan pengguna (§3.2), (2) validitas ilmiah evaluasi (§9), (3) reproduktibilitas, (4) kesederhanaan, (5) kecepatan.
4. **Inti domain (normalizer, lexicon, matcher, evaluasi) harus murni Python tanpa dependensi OCR/GPU** agar bisa diuji dengan cepat. Mesin OCR ada di balik antarmuka (§6.3).
5. **Versi pustaka:** pada fase 0, resolusikan versi stabil terbaru yang saling kompatibel untuk setiap dependensi, pin di `uv.lock`/`requirements.lock`, dan catat di `docs/DECISIONS.md`. Verifikasi dokumentasi resmi PaddleOCR 3.x dan EasyOCR saat ini; jangan mengandalkan memori API lama.
6. **Setiap fitur selesai hanya jika:** ada tes otomatis, `make check` hijau, dan acceptance criteria terkait (§7) terpenuhi.
7. **Jangan pernah** menghasilkan teks antarmuka atau keluaran yang menyatakan produk "aman", "bebas alergen", atau "tidak mengandung alergen" (§3.2).
8. **Jangan menyimpan** gambar pengguna ke disk secara default, jangan menaruh kunci/rahasia di repo, jangan mengunduh data dengan melanggar lisensi (§8.5).
9. **Fase 4 dan seterusnya membutuhkan data nyata dari tim.** Sebelum dataset tersedia, gunakan data sintetis (FR-SYN) hanya untuk uji asap (*smoke test*), dan tandai jelas bahwa angkanya bukan hasil penelitian.
10. Tiap fase: perbarui `CHANGELOG.md`, commit kecil dan bermakna (Conventional Commits), dan hasilkan *Walkthrough* ringkas apa yang diubah dan cara menjalankannya.

---

## 1. Ringkasan Eksekutif

LabelCerdas adalah **prototipe penapis awal (*screening assistant*)** yang menerima foto label kemasan pangan olahan, mengekstrak teks komposisi/alergen dengan OCR *deep learning* (PaddleOCR dan EasyOCR), lalu menandai istilah alergen berbasis kamus BPOM yang diperluas dan *fuzzy matching* (Levenshtein), dengan prioritas pada ***Recall***.

Produk ini punya **dua luaran yang setara pentingnya**:

1. **Mesin penelitian**: *pipeline* + harness eksperimen yang menjawab Rumusan Masalah 1–4 secara terukur (CER/WER antar mesin OCR dan konfigurasi pra-pengolahan; Precision/Recall/F1 penandaan alergen).
2. **Aplikasi demo**: antarmuka web ramah ponsel untuk memindai/mengunggah foto label dan melihat penandaan alergen beserta disclaimer.

**Bukan** produk medis, bukan produk siap rilis, dan tidak menggantikan membaca label asli.

---

## 2. Latar Belakang dan Catatan Analisis

### 2.1 Masalah
Informasi alergen sudah wajib dicantumkan (Peraturan BPOM No. 31 Tahun 2018), tetapi sulit dibaca: huruf kecil, kontras rendah, kemasan fleksibel yang mengilap dan melengkung, serta satu alergen yang punya banyak nama turunan (mis. kasein, whey, laktosa untuk susu).

### 2.2 Pendekatan dua tahap pengenalan pola
(1) *Scene text recognition* pada citra berderau → (2) pengenalan istilah alergen pada teks hasil OCR yang mengandung kesalahan.

### 2.3 Hasil telaah proposal yang memengaruhi desain (wajib dipahami agen)

| # | Temuan | Konsekuensi pada PRD |
|---|---|---|
| A1 | Contoh proposal "susu" terbaca "sosu" memiliki sim = 1 − 1/4 = **0,75**, di bawah ambang contoh 0,8, dan istilah < 5 karakter diminta lebih ketat. Jadi Levenshtein polos **gagal pada contoh proposal sendiri**. | Tambahkan jarak Levenshtein **berbobot kebingungan OCR** (FR-MATCH-05) dan evaluasi sebagai ablasi terhadap Levenshtein polos. |
| A2 | Binarisasi (Otsu/Sauvola) sebelum OCR *deep learning* sering **menurunkan** akurasi karena detektor/pengenal dilatih pada citra berwarna/abu-abu. | Konfigurasi A–E tetap dijalankan sebagai eksperimen. Jangan berasumsi binarisasi membantu. Hasilnya adalah temuan penelitian. |
| A3 | Model PP-OCRv5 bawaan fokus pada Mandarin/Inggris. Bahasa Indonesia didukung oleh model **Latin** (`latin_PP-OCRv5_mobile_rec`). | Pastikan engine memuat model Latin untuk Indonesia, dan log nama model yang benar-benar dimuat. |
| A4 | Dataset target 50–100 citra lokal sangat kecil. Beberapa kategori (sulfit, ikan, krustasea) akan punya sangat sedikit contoh positif sehingga macro-F1 tidak stabil. | Laporkan jumlah positif per kategori, interval kepercayaan bootstrap, dan target dataset ≥ 200 citra (§8). |
| A5 | Pembagian validasi/uji per citra menyebabkan **kebocoran data** bila satu produk difoto berkali-kali. | Pembagian wajib **per produk** (*group split*). |
| A6 | Kamus proposal kurang istilah Indonesia penting: *terigu*, *kecap*, *terasi*, *mayones*, *putih/kuning telur*, *mete*, *kenari*, *tempe/tahu*, kode INS sulfit. Juga tidak menangani **negasi** ("bebas gluten", "tidak mengandung susu") dan **pernyataan jejak** ("dapat mengandung…", "diproduksi di fasilitas yang juga mengolah…"). | Lexicon seed (Lampiran B) lebih luas, serta klasifikasi jenis pernyataan (FR-STMT). |
| A7 | Istilah ambigu: "kacang" (tanpa kata penjelas), "krimer", "lesitin" (kedelai atau bunga matahari), "tepung" (terigu atau bukan), "mentega kacang" (kacang tanah, bukan susu), "susu kedelai" (kedelai, bukan susu). | Aturan *longest-match-wins* + daftar pengecualian + tingkat "perlu dicek manual" untuk istilah ambigu. |
| A8 | Anotasi *ground truth* transkripsi (untuk CER/WER) sangat memakan waktu. | Alur semi-otomatis: pra-isi dengan keluaran OCR lalu koreksi manual, dan catat potensi bias penjangkaran di laporan. |
| A9 | Proposal menyebut "kamera atau galeri" tetapi juga "prototipe offline pada dataset", tanpa platform. | Asumsi: **aplikasi web (Streamlit)** yang bisa dibuka dari ponsel + CLI penelitian. Android native adalah di luar cakupan. |
| A10 | OCR mahal dijalankan berulang pada grid eksperimen (2 engine × 5 konfigurasi × N citra). | **Cache keluaran OCR** ke disk, sehingga penyetelan ambang dan ablasi *matching* tidak mengulang OCR (FR-EVAL-06). |

---

## 3. Tujuan, Non-Tujuan, dan Prinsip Keselamatan

### 3.1 Tujuan (dipetakan ke proposal)

| ID | Tujuan | Rumusan Masalah | Tujuan Penelitian |
|---|---|---|---|
| G1 | *Pipeline* pengenalan teks label yang tahan *glare*, kemiringan, dan lengkungan ringan | RM1 | TP1 |
| G2 | Mengukur CER/WER PaddleOCR vs EasyOCR, dengan/tanpa pra-pengolahan | RM2 | TP2 |
| G3 | Lexicon alergen berbasis BPOM + *fuzzy matching* untuk penandaan | RM3 | TP3 |
| G4 | Evaluasi menyeluruh Precision/Recall/F1, termasuk analisis kasus gagal | RM4 | TP4 |
| G5 | Aplikasi demo yang jelas, aman, dan mudah dipakai | (Manfaat praktis) | (Manfaat praktis) |

### 3.2 Prinsip Keselamatan (tidak dapat ditawar)

- **S1. Tidak pernah menyatakan aman.** Jika tidak ada alergen yang ditemukan, teks yang boleh tampil: *"Tidak ditemukan istilah alergen pada teks yang berhasil dibaca. Ini bukan jaminan produk bebas alergen."*
- **S2. Recall di atas Precision.** Keputusan desain yang ragu diarahkan ke "perlu dicek manual", bukan ke "tidak ditemukan".
- **S3. Disclaimer** (teks baku di §7.9) tampil permanen di aplikasi dan di semua ekspor/laporan.
- **S4. Kualitas input rendah harus terlihat.** Jika OCR berkepercayaan rendah atau ROI tidak ditemukan, tampilkan peringatan dan sarankan memotret ulang.
- **S5. Tidak ada klaim kontaminasi silang** di luar yang tertulis eksplisit di label.
- **S6. Privasi.** Gambar diproses di memori, tidak disimpan, tidak dikirim ke layanan pihak ketiga. Semua inferensi lokal.

### 3.3 Non-Tujuan (Won't)
Deteksi kontaminasi silang yang tidak tertulis di label; saran medis/diagnosis; membaca tabel nilai gizi; verifikasi kadar (mis. ambang sulfit) dari angka; akun pengguna, basis data cloud, atau penyimpanan riwayat pemindaian; aplikasi Android/iOS native; pelatihan ulang model OCR dari nol; pemindaian barcode sebagai sumber kebenaran.

---

## 4. Persona dan Cerita Pengguna

| Persona | Kebutuhan | Cerita pengguna |
|---|---|---|
| **Bu Rina** — orang tua anak alergi susu/telur, berbelanja terburu-buru | Penyaringan cepat | Sebagai orang tua, saya memotret label dan langsung melihat alergen yang disorot, agar saya tahu bagian mana yang harus saya baca teliti. |
| **Pak Joko** — lansia, penglihatan menurun | Teks besar, kontras tinggi | Sebagai lansia, saya ingin hasil ditampilkan dengan huruf besar dan jelas, bukan hanya warna. |
| **Dina** — mahasiswa peneliti (tim) | Eksperimen terulang | Sebagai peneliti, saya menjalankan satu perintah untuk menghasilkan tabel CER/WER dan P/R/F1 siap masuk laporan. |
| **Dosen penilai** | Validitas | Sebagai penilai, saya ingin melihat bahwa pembagian data, penyetelan ambang, dan analisis kesalahan dilakukan dengan benar. |

---

## 5. Cakupan (MoSCoW)

| Prioritas | Fitur |
|---|---|
| **Must** | Pra-pengolahan terkonfigurasi (A–E); adaptor PaddleOCR dan EasyOCR; segmentasi ROI berbasis kata kunci; normalisasi string; lexicon BPOM + turunan (ID/EN); *exact* lalu *fuzzy matching*; keluaran tiga tingkat (Terdeteksi / Perlu dicek / Tidak ditemukan); sorotan pada citra; disclaimer; harness evaluasi (CER, WER, P/R/F1, micro/macro, per kategori); penyetelan ambang di data validasi; analisis kesalahan; aplikasi demo Streamlit; CLI; tes otomatis |
| **Should** | Levenshtein berbobot kebingungan OCR (A1); klasifikasi pernyataan CONTAINS/MAY_CONTAIN/FREE_FROM (A6); profil alergen pengguna (sorot hanya alergen pilihan, sisanya tetap tampil sekunder); generator data sintetis; skrip pengambil data Open Food Facts; *validator* dataset; cache OCR; interval kepercayaan bootstrap; Dockerfile |
| **Could** | Gabung hasil beberapa foto untuk satu produk; alat anotasi sederhana (Streamlit); NER alergen sebagai eksperimen lanjutan; *fine-tuning* pengenal teks bila waktu cukup; ekspor laporan PDF |
| **Won't** | Lihat §3.3 |

---

## 6. Arsitektur

### 6.1 Keputusan teknis (ADR ringkas)

| Aspek | Keputusan | Alasan |
|---|---|---|
| Bahasa | Python 3.11 (turunkan/naikkan hanya bila dependensi OCR mewajibkan, catat di DECISIONS.md) | Ekosistem OCR/CV |
| Manajer paket | `uv` (fallback: `pip` + `requirements.lock`) | Reproduktibilitas |
| Citra | OpenCV (`opencv-python-headless`), NumPy, Pillow | Sesuai proposal |
| OCR | PaddleOCR 3.x (PP-OCRv5, model Latin untuk id/en) dan EasyOCR (`['id','en']`), keduanya CPU-first, opsional ekstra `[paddle]`, `[easyocr]` | Sesuai proposal. Ekstra opsional menjaga tes inti ringan |
| Pembanding klasik | Tesseract (opsional, hanya bila diminta dosen) | Proposal: "jika diperlukan" |
| String matching | `rapidfuzz` (`Levenshtein.normalized_similarity` setara persis dengan rumus proposal) + implementasi DP sendiri untuk jarak berbobot | Cepat dan terverifikasi |
| Model data | `pydantic` v2 | Kontrak data tervalidasi |
| CLI | `typer` | Satu pintu eksperimen |
| UI demo | `streamlit` (`st.camera_input` dan `st.file_uploader`) | Cepat, ramah ponsel |
| Evaluasi/laporan | `pandas`, `matplotlib`, `jiwer` hanya untuk verifikasi silang implementasi CER/WER | Validasi |
| Kualitas | `pytest`, `pytest-cov`, `ruff`, `mypy` (atau `pyright`) | `make check` |
| Konfigurasi | YAML di `configs/` | Eksperimen terkonfigurasi, bukan hard-coded |
| Kontainer | `Dockerfile` CPU | Menghindari "jalan di laptop saya" |

> **Fallback instalasi.** Jika PaddlePaddle dan EasyOCR/PyTorch konflik dalam satu lingkungan, pisahkan menjadi dua lingkungan/kontainer. Karena OCR di-cache sebagai JSON (FR-EVAL-06), harness evaluasi tidak perlu keduanya hidup bersamaan.

### 6.2 Alur sistem

```mermaid
flowchart LR
  A[Input citra] --> B[Validasi + koreksi EXIF + resize]
  B --> C[Pra-pengolahan terkonfigurasi]
  C --> D[Deteksi + pengenalan teks OCR]
  D --> E[Rekonstruksi urutan baca + segmentasi ROI]
  E --> F[Normalisasi + tokenisasi frasa]
  F --> G[Matching: exact, lalu fuzzy]
  G --> H[Klasifikasi pernyataan + tingkat kepercayaan]
  H --> I[Hasil terstruktur JSON + sorotan citra + disclaimer]
```

### 6.3 Antarmuka kunci (kontrak lengkap di Lampiran A)

- `Preprocessor`: `(np.ndarray, PreprocConfig) -> PreprocResult(image, debug_images, steps_applied)`
- `OcrEngine` (Protocol): `run(image) -> OcrResult(lines: list[OcrLine], engine, model_name, version, elapsed_s)`; `OcrLine(text, box[4 titik], conf)`
- `RoiSegmenter`: `(OcrResult) -> Roi(lines, found: bool, anchors_hit, stop_hit)`
- `Normalizer`: `str -> NormalizedText(phrases: list[Phrase])`
- `Lexicon`: dimuat dari YAML, memvalidasi skema, menyediakan indeks istilah, pengecualian, dan istilah ambigu
- `Matcher`: `(NormalizedText, Lexicon, MatchConfig) -> list[Evidence]`
- `Analyzer` (fasad): menyatukan semuanya, `analyze(image, config) -> AnalysisResult`

### 6.4 Struktur repositori

```
labelcerdas/
├─ AGENTS.md                  # aturan agen (Lampiran E)
├─ README.md  CHANGELOG.md  Makefile  Dockerfile  pyproject.toml
├─ configs/
│  ├─ default.yaml            # engine, ambang, path
│  ├─ preproc/{A_none,B_gray_otsu,C_gray_adaptive,D_clahe_deglare_deskew,E_best}.yaml
│  └─ experiments.yaml        # grid eksperimen
├─ data/
│  ├─ lexicon/allergens.yaml  # sumber tunggal kamus (Lampiran B)
│  ├─ raw/  annotations/  splits/   # tidak di-commit bila besar (gunakan .gitignore + DVC opsional)
│  └─ synthetic/              # keluaran generator sintetis
├─ src/labelcerdas/
│  ├─ models.py               # pydantic
│  ├─ io.py  preprocess/  ocr/{base,paddle,easyocr}.py
│  ├─ roi.py  normalize.py  lexicon.py  match/{exact,fuzzy,weighted,statement}.py
│  ├─ analyze.py  visualize.py
│  ├─ eval/{metrics,ocr_eval,allergen_eval,tuning,bootstrap,error_analysis,report}.py
│  ├─ data/{schema,validate,openfoodfacts,synth,split}.py
│  └─ cli.py
├─ app/main.py                # Streamlit
├─ tests/{unit,integration,golden}/
├─ reports/                   # keluaran eksperimen (CSV, PNG, Markdown)
└─ docs/{PRD.md,DECISIONS.md,OPEN_QUESTIONS.md,ANNOTATION_GUIDE.md}
```

---

## 7. Persyaratan Fungsional

Format: **ID — Persyaratan.** *AC* = kriteria penerimaan yang dapat diuji.

### 7.1 Input dan Citra (FR-IMG)
- **FR-IMG-01** — Menerima JPG/PNG/WebP (HEIC opsional) hingga 15 MB; menerapkan koreksi orientasi EXIF; mengubah ukuran sehingga sisi terpanjang ≤ `max_side` (default 2000 px) tanpa merusak rasio.
  *AC:* file korup, bukan gambar, atau terlalu besar menghasilkan galat bahasa Indonesia yang jelas, tanpa *crash*.
- **FR-IMG-02** — Estimasi kualitas ringan: kabur (varians Laplacian), terlalu gelap, dan fraksi piksel jenuh (*glare*). Hasil disertakan di `AnalysisResult.quality` dan memicu peringatan S4 bila di bawah ambang.

### 7.2 Pra-Pengolahan (FR-PRE)
- **FR-PRE-01** — Langkah modular dan dapat dikomposisi lewat YAML: `resize`, `grayscale`, `glare_reduction` (deteksi piksel jenuh + *inpainting* **atau** CLAHE pada kanal L), `deskew` (Hough atau `minAreaRect`), `perspective_roi` (opsional), `otsu`, `sauvola`/`adaptive`, `denoise`.
- **FR-PRE-02** — Konfigurasi eksperimen baku, persis seperti proposal §3.3: **A** tanpa pra-pengolahan; **B** grayscale + Otsu; **C** grayscale + *adaptive threshold*; **D** CLAHE/reduksi glare + deskew **tanpa binarisasi**; **E** kombinasi terbaik (dipilih otomatis oleh skrip dari hasil A–D berdasarkan CER terendah, ditulis ke `configs/preproc/E_best.yaml`).
- **FR-PRE-03** — Mode *debug* menyimpan citra antara tiap langkah (hanya di memori/aplikasi dan folder eksperimen, bukan data pengguna).
  *AC:* tes unit membuktikan tiap langkah menjaga dimensi/tipe data yang diharapkan dan bersifat deterministik.

### 7.3 OCR (FR-OCR)
- **FR-OCR-01** — Adaptor `PaddleOcrEngine` dan `EasyOcrEngine` di balik protokol yang sama. Model dimuat malas (*lazy*) dan di-*cache* di memori proses.
- **FR-OCR-02** — Paddle: gunakan model pengenal **Latin** untuk Indonesia/Inggris; EasyOCR: bahasa `id` dan `en`. Hasil log mencantumkan nama model, versi pustaka, dan perangkat (CPU/GPU).
- **FR-OCR-03** — Keluaran seragam: teks, *bounding box* 4 titik, skor kepercayaan 0–1 per baris.
- **FR-OCR-04** — Modul orientasi/*unwarping* bawaan PaddleOCR (mis. klasifikasi orientasi dokumen/baris, *doc unwarping*) diekspos sebagai **opsi eksperimen** (default mati), bukan asumsi bermanfaat.
  *AC:* tes integrasi (ditandai `@pytest.mark.ocr`, dilewati otomatis bila ekstra tidak terpasang) menjalankan kedua engine pada citra sintetis dan menghasilkan ≥ 1 baris teks.

### 7.4 Segmentasi ROI (FR-ROI)
- **FR-ROI-01** — Rekonstruksi urutan baca: kelompokkan kotak ke baris menurut kedekatan sumbu-y, urutkan kiri→kanan, lalu atas→bawah; tangani dua kolom sederhana.
- **FR-ROI-02** — ROI dimulai pada baris yang memuat jangkar awal (regex, tidak peka huruf besar/kecil): `komposisi|bahan|ingredients?|daftar bahan`, dan berakhir sebelum jangkar akhir: `informasi nilai gizi|nutrition (facts|information)|diproduksi oleh|produced by|didistribusikan|net(to)?|exp|kedaluwarsa|simpan|storage|BPOM|MD \d+|ML \d+`.
- **FR-ROI-03** — Baris **pernyataan alergen** (`mengandung|contains|alergen|allergen|dapat mengandung|may contain`) selalu ikut diproses di mana pun posisinya, karena sering berada di kotak terpisah.
- **FR-ROI-04** — Jika tidak ada jangkar sama sekali: gunakan seluruh teks (lebih baik *false positive* daripada *false negative*), set `roi.found = false`, dan tampilkan peringatan.
  *AC:* golden test untuk ≥ 6 pola tata letak sintetis (komposisi di tengah, di bawah, dua bahasa, tanpa jangkar, dua kolom, alergen di kotak terpisah).

### 7.5 Normalisasi (FR-NORM)
Urutan baku:
1. Unicode NFKC, *lowercase*.
2. Gabung kata terpotong tanda hubung akhir baris (`ter-\npotong` → `terpotong`) dan spasi sisipan (`gand um` → `gandum`) **hanya** bila hasil gabungan cocok/mendekati istilah lexicon (bukan penggabungan buta).
3. Koreksi kebingungan karakter kontekstual (0↔o, 1↔l/i, 5↔s, 8↔b, rn↔m, vv↔w) **hanya di dalam kata beralfabet** yang mengandung digit. **Lindungi** pola numerik: angka, persen, satuan (`mg/kg`), kode `E###`/`INS ###` (kode INS ditangani sebagai token tersendiri untuk sulfit).
4. Hapus tanda baca yang tidak perlu, rapikan spasi.
5. Pecah menjadi **frasa** berdasarkan `, ; : . ( ) [ ] /` serta kata sambung (`dan`, `and`, `&`).
6. Hasil tetap menyimpan pemetaan ke baris/kotak OCR asal (untuk sorotan).
   *AC:* tabel kasus uji ≥ 40 baris (Lampiran G) lulus.

### 7.6 Lexicon (FR-LEX)
- **FR-LEX-01** — Satu berkas YAML sumber tunggal (`data/lexicon/allergens.yaml`), skema divalidasi pydantic: `categories[*].{display, terms, ambiguous}`, `exclusions`, `cues`.
- **FR-LEX-02** — 9 kategori akar mengikuti proposal §2.5: **gluten** (serealia mengandung gluten), **krustasea**, **telur**, **ikan**, **kacang_tanah**, **kedelai**, **susu**, **kacang_pohon**, **sulfit**. Tim memverifikasi daftar akhir terhadap teks resmi Peraturan BPOM No. 31/2018.
- **FR-LEX-03** — `terms`: istilah pasti (Indonesia + Inggris + turunan teknis). `ambiguous`: istilah yang selalu masuk tingkat "perlu dicek". `exclusions`: frasa yang **mengonsumsi** rentang teks tanpa menandai alergen (mis. "mentega kakao", "kacang hijau", "tepung beras").
- **FR-LEX-04** — Skrip `labelcerdas lexicon check` memvalidasi: tidak ada istilah ganda lintas kategori tanpa sengaja, tidak ada istilah kosong, semua istilah huruf kecil terormalisasi, dan melaporkan cakupan.
- **FR-LEX-05** — Setiap penambahan istilah baru dari analisis kesalahan dicatat dengan sumbernya (mis. `# dari label produk X`).

### 7.7 Matching (FR-MATCH)
- **FR-MATCH-01 (exact)** — Cocokkan frasa/n-gram (1–4 token) pada batas kata terhadap `terms`. Berlaku ***longest-match-wins*** dan rentang yang sudah terpakai tidak boleh dicocokkan ulang. Dengan begitu "susu kedelai" (terdaftar di kedelai) mengalahkan "susu", dan "mentega kacang" mengalahkan "mentega".
- **FR-MATCH-02 (fuzzy)** — Bila tidak ada kecocokan persis, hitung `sim(a,b) = 1 − Lev(a,b)/max(|a|,|b|)` terhadap semua istilah (pra-filter panjang ±2 untuk efisiensi). Terima kecocokan terbaik bila `sim ≥ t` (default **0,80**, disetel di validasi).
- **FR-MATCH-03 (istilah pendek)** — Istilah < 5 karakter memakai ambang lebih ketat. Pada Levenshtein polos: `t_short` (default **0,90**, praktis hanya persis, karena satu edit pada 4 karakter sudah menghasilkan sim 0,75). Pada jarak berbobot (FR-MATCH-05): `t_short_weighted` (default **0,85**). Karena `t_high` = 0,90, kecocokan istilah pendek yang bukan persis otomatis berstatus `REVIEW`, bukan `DETECTED`.
- **FR-MATCH-04 (tingkat hasil)** —
  - `DETECTED`: *exact*, atau *fuzzy* dengan `sim ≥ t_high` (default 0,90) **dan** kepercayaan OCR baris ≥ `ocr_conf_low` (default 0,60).
  - `REVIEW` ("perlu dicek manual"): *fuzzy* dengan `t ≤ sim < t_high`, atau kepercayaan OCR rendah, atau istilah dari daftar `ambiguous`, atau ROI tidak ditemukan.
  - `NOT_FOUND`: selain itu.
  Hasil per kategori = status tertinggi dari semua bukti.
- **FR-MATCH-05 (Should)** — Jarak edit **berbobot**: substitusi antar pasangan mirip-visual (o↔u, o↔0, i↔l↔1, s↔5, b↔8, c↔e, rn↔m, cl↔d, vv↔w, h↔b, n↔u) berbiaya 0,5; sisip/hapus/substitusi lain berbiaya 1. Contoh wajib lulus: `sosu`→`susu` (biaya 0,5; sim = 1 − 0,5/4 = 0,875 ≥ `t_short_weighted` 0,85, tetapi < `t_high` 0,90, sehingga hasilnya **`REVIEW`**; dengan Levenshtein polos hasilnya `NOT_FOUND` karena sim 0,75). Perbedaan ini adalah inti ablasi (b) di FR-EVAL-05. Implementasi DP sendiri; mode dipilih lewat konfigurasi agar bisa diablasi terhadap Levenshtein polos.
- **FR-MATCH-06** — Semua ambang (`t`, `t_high`, `t_short`, `t_short_weighted`, `ocr_conf_low`) berada di `configs/default.yaml`, bukan konstanta tersembunyi.

### 7.8 Klasifikasi Pernyataan (FR-STMT, Should)
Untuk tiap bukti, tentukan jenis pernyataan dari kalimat/klausa yang memuatnya:
- `CONTAINS` (default; juga cue "mengandung", "contains", komposisi biasa)
- `MAY_CONTAIN` (cue: "dapat/mungkin/bisa mengandung", "jejak", "diproduksi di fasilitas yang juga mengolah", "may contain", "traces of", "processed in a facility…")
- `FREE_FROM` (cue: "bebas", "tanpa", "tidak mengandung", "free from/of", "-free"): tidak dihitung sebagai deteksi, tetapi ditampilkan informatif ("label menyatakan bebas X, tetap verifikasi").
  *AC:* "tidak mengandung susu" tidak menandai susu sebagai `CONTAINS`; "dapat mengandung kacang tanah" menandai kacang_tanah sebagai `MAY_CONTAIN` dan tetap tampil menonjol.

### 7.9 Keluaran dan Disclaimer (FR-OUT)
- **FR-OUT-01** — `AnalysisResult` (JSON, Lampiran A): teks terbaca, ROI, bukti per kategori (istilah lexicon, teks yang cocok, similarity, jenis kecocokan, jenis pernyataan, kotak, kepercayaan OCR), status per kategori, kualitas citra, peringatan, metadata engine/konfigurasi, durasi.
- **FR-OUT-02** — Sorotan pada citra asli: kotak berwarna **dan** ikon/teks tingkat (Terdeteksi, Perlu dicek). Tidak mengandalkan warna saja (aksesibilitas).
- **FR-OUT-03** — **Teks disclaimer baku** (tidak boleh diubah tanpa persetujuan manusia):
  > *"LabelCerdas hanyalah alat bantu penapis awal, bukan jaminan produk bebas alergen. Sistem dapat keliru akibat derau visual, teks terpotong, kesalahan baca OCR, atau istilah yang belum ada di kamus, dan tidak dapat mendeteksi risiko kontaminasi silang yang tidak tertulis di label. Pengguna dengan alergi serius wajib membaca label asli dan berkonsultasi dengan tenaga medis."*
- **FR-OUT-04** — Kata-kata terlarang di keluaran: "aman", "bebas alergen", "tidak mengandung alergen" sebagai kesimpulan sistem. Tes otomatis memindai seluruh string UI dan keluaran untuk memastikan ini (kecuali kutipan label dengan jenis `FREE_FROM`).

### 7.10 Aplikasi Demo (FR-APP)
Streamlit, mobile-first, bahasa Indonesia:
- **FR-APP-01** — Masukan: ambil foto (`camera_input`) atau unggah; contoh gambar bawaan untuk demo.
- **FR-APP-02** — Panel pengaturan (sidebar, tersembunyi secara default): engine OCR, konfigurasi pra-pengolahan, ambang `t`, mode Levenshtein polos/berbobot.
- **FR-APP-03** — Tampilan hasil berurutan: (1) ringkasan status per kategori dengan ikon + teks, (2) citra tersorot, (3) teks terbaca (dapat dibuka), (4) tabel bukti, (5) peringatan kualitas, (6) disclaimer permanen di bagian atas dan bawah.
- **FR-APP-04 (Should)** — Profil alergen: pengguna memilih alergen miliknya; kategori tersebut tampil paling atas dan bertanda khusus; kategori lain tetap tampil. Profil hanya di `session_state` (tidak disimpan).
- **FR-APP-05** — Unduh hasil sebagai JSON.
- **FR-APP-06** — Aksesibilitas: ukuran font dasar ≥ 16 px, rasio kontras ≥ WCAG AA, tombol ≥ 44 px, status tidak hanya berbasis warna.
- **FR-APP-07** — Galat ramah (model gagal dimuat, citra tanpa teks, mode offline), tidak menampilkan *stack trace* ke pengguna.
  *AC:* tes UI otomatis (Streamlit `AppTest`) memuat aplikasi, memproses citra contoh, dan menemukan disclaimer di halaman.

### 7.11 Data Sintetis (FR-SYN, Should)
- **FR-SYN-01** — `labelcerdas synth --n 200 --seed 42` merender teks komposisi/alergen (dari templat + lexicon, Indonesia/Inggris) ke latar kemasan dengan augmentasi: kemiringan, warp perspektif/lengkung ringan, *blob glare*, blur, derau, JPEG, kontras rendah, font kecil.
- **FR-SYN-02** — Setiap citra sintetis disertai anotasi (teks ROI + alergen) dengan skema yang sama dengan data nyata.
- **FR-SYN-03** — Hasil sintetis **tidak boleh** dicampur ke metrik utama laporan. Laporan terpisah dan diberi label "sintetis".

### 7.12 Evaluasi (FR-EVAL) — lihat juga §9
- **FR-EVAL-01** — CER = (S+D+I)/N pada karakter, WER pada token, terhadap transkripsi ROI *ground truth*. Implementasi sendiri (berbasis `rapidfuzz`), diverifikasi silang terhadap `jiwer` dalam tes.
- **FR-EVAL-02** — Grid: {PaddleOCR, EasyOCR} × {A, B, C, D, E} pada set uji; keluaran tabel CSV + Markdown + grafik batang CER/WER dengan interval kepercayaan.
- **FR-EVAL-03** — Metrik klasifikasi alergen per (citra × kategori) sebagai keputusan biner: Precision, Recall, F1; dilaporkan **micro**, **macro**, dan **per kategori**, beserta jumlah positif (n) tiap kategori.
- **FR-EVAL-04** — Dua mode pelaporan: **strict** (hanya `DETECTED` dihitung positif) dan **inclusive** (`DETECTED` + `REVIEW` dihitung positif). Laporkan juga **beban peninjauan**: persentase citra dengan ≥ 1 item `REVIEW`, dan rerata item `REVIEW` per citra.
- **FR-EVAL-05** — Ablasi: (a) *exact only* vs *exact+fuzzy*, (b) Levenshtein polos vs berbobot, (c) dengan/tanpa klasifikasi pernyataan, (d) dengan/tanpa pengecualian, (e) dengan/tanpa pra-pengolahan terbaik.
- **FR-EVAL-06** — Cache keluaran OCR (JSON) berkunci `hash(citra) + konfigurasi pra-pengolahan + engine + versi model`. Penyetelan ambang dan ablasi *matching* hanya membaca cache.
- **FR-EVAL-07** — Penyetelan ambang di **set validasi saja** (§9.3). Set uji dibuka sekali di akhir.
- **FR-EVAL-08** — Analisis kesalahan: ekspor semua FN/FP dengan label penyebab: `glare`, `cropped_text`, `ocr_error`, `roi_miss`, `oov_term`, `ambiguous_term`, `fuzzy_collision`, `annotation_error`; ringkasan jumlah per penyebab; lampirkan potongan citra.
- **FR-EVAL-09** — Perintah tunggal `make experiments` menghasilkan seluruh isi `reports/` dengan seed tetap. Tiap laporan memuat versi pustaka, *commit hash*, dan konfigurasi.

---

## 8. Data

### 8.1 Sumber
1. **Data lokal**: foto kemasan di minimarket/toko, kamera ponsel. Variasi disengaja: jarak, sudut, pencahayaan, plastik mengilap, kemasan kaku. Minimum **100**, target **≥ 150**.
2. **Open Food Facts (OFF)**: foto + daftar bahan + `allergens_tags` / `traces_tags` sebagai label awal (*weak label*) yang **wajib diverifikasi manual**. Target ≥ 100, utamakan produk Indonesia dan label berbahasa Indonesia.
Target total ≥ **200 citra**, dengan ≥ 15 contoh positif per kategori bila memungkinkan. Jika tidak tercapai, laporkan apa adanya dengan n per kategori.

### 8.2 Skema anotasi (satu JSON per citra, divalidasi `labelcerdas data validate`)
```json
{
  "image_id": "loc_0001",
  "product_id": "prod_0001",
  "source": "local | off | synthetic",
  "source_ref": "OFF barcode atau null",
  "license": "own | ODbL/CC-BY-SA | synthetic",
  "packaging": "flexible | rigid",
  "language": ["id", "en"],
  "conditions": ["glare", "curved", "small_text", "skew", "low_light", "cropped"],
  "roi_text_gt": "Komposisi: tepung terigu, gula, susu bubuk ...",
  "allergens_gt": {"gluten": "contains", "susu": "contains", "kacang_tanah": "may_contain"},
  "split": "val | test | dev",
  "annotator": "inisial",
  "notes": ""
}
```

### 8.3 Pembagian data
- **Per produk** (`product_id`), tidak pernah per citra (A5). Stratifikasi bila memungkinkan menurut `packaging` dan kehadiran kategori.
- Default: **40% validasi / 60% uji**, *seed* tetap, disimpan di `data/splits/`. Tidak ada set latih karena model OCR pralatih. Bila total < 150 citra, gunakan *grouped k-fold* (k=5) untuk penyetelan ambang dan laporkan metrik gabungan *out-of-fold*, dan jelaskan di laporan.

### 8.4 Panduan anotasi
`docs/ANNOTATION_GUIDE.md` wajib menjelaskan: cara menulis transkripsi ROI (huruf apa adanya, baris digabung, simbol), definisi `contains` vs `may_contain`, perlakuan istilah ambigu, dan prosedur dua anotator pada sampel 20% untuk menghitung kesepakatan (Cohen's kappa) bila memungkinkan. Pra-isi transkripsi dari OCR lalu koreksi manual diperbolehkan, dengan catatan bias di laporan (A8).

### 8.5 Etika dan lisensi
Foto kemasan lokal tidak boleh memuat wajah/orang. Data OFF: cantumkan atribusi dan patuhi lisensi basis data (ODbL) dan citra (umumnya CC BY-SA); verifikasi lisensi terkini di situs OFF. Pengambil data OFF wajib mengirim `User-Agent` yang jelas dan membatasi laju permintaan. Jangan mengunggah dataset penuh ke repositori publik tanpa memeriksa lisensi.

---

## 9. Desain Evaluasi (validitas ilmiah)

### 9.1 Hipotesis yang diuji
- **H1**: Pra-pengolahan yang sesuai menurunkan CER/WER dibanding tanpa pra-pengolahan, **tetapi binarisasi tidak selalu membantu** OCR deep learning (A2).
- **H2**: PaddleOCR (Latin) dan EasyOCR berbeda signifikan pada teks kecil kemasan mengilap (uji berpasangan, mis. Wilcoxon *signed-rank* pada CER per citra).
- **H3**: *Fuzzy matching* menaikkan Recall bermakna dibanding *exact only*, dengan penurunan Precision yang dapat diterima. Jarak berbobot menyempurnakan lebih lanjut.
- **H4**: Sebagian besar *false negative* tersisa disebabkan kegagalan OCR/teks terpotong dan istilah di luar lexicon, bukan kegagalan *matching*.

### 9.2 Metrik dan target awal (hipotesis, tinjau ulang setelah baseline)
| Metrik | Target awal | Catatan |
|---|---|---|
| Recall alergen (mode inclusive, micro) | ≥ 0,95 | Metrik keselamatan utama |
| Precision alergen (mode inclusive, micro) | ≥ 0,80 | Sekunder |
| F1 mode strict | lebih tinggi dari baseline deteksi alergen studi terkait (83,06% pada Rini et al., 2026) | Tidak apple-to-apple: dataset dan definisi metrik berbeda, jelaskan di laporan |
| CER ROI konfigurasi terbaik | ≤ 0,10 (hipotesis) | Ditetapkan ulang setelah baseline A |
| Waktu proses per citra (CPU laptop 8 GB) | median ≤ 10 detik (Paddle mobile) | Diukur, bukan diasumsikan |

### 9.3 Penyetelan ambang
Pencarian grid pada set validasi: `t ∈ [0,60 … 1,00]` langkah 0,02; `t_high ∈ [t … 1,00]`; `ocr_conf_low ∈ {0,4 … 0,8}`. **Fungsi tujuan**: maksimalkan Precision dengan kendala Recall (inclusive) ≥ target (0,95). Bila kendala tak terpenuhi, maksimalkan F2. Hasil ditampilkan sebagai kurva Precision–Recall dan tabel ambang terpilih, lalu **dibekukan** sebelum membuka set uji.

### 9.4 Statistik
Bootstrap 1000 resampel **pada tingkat produk** untuk interval kepercayaan 95% semua metrik utama. Laporkan n positif per kategori. Hindari klaim untuk kategori dengan n < 5 selain deskriptif.

---

## 10. Persyaratan Non-Fungsional

| ID | Persyaratan |
|---|---|
| NFR-01 | **Reproduktibilitas**: seed tetap, versi dipin, konfigurasi YAML, hasil eksperimen menyertakan *commit hash*. `make setup && make experiments` berjalan dari repositori bersih. |
| NFR-02 | **Kinerja**: inferensi CPU saja; model dimuat sekali per proses; target waktu di §9.2. |
| NFR-03 | **Keandalan**: tidak ada *crash* pada input rusak; semua galat dipetakan ke pesan Indonesia. |
| NFR-04 | **Kualitas kode**: *type hints* lengkap, `ruff` dan `mypy` bersih, fungsi murni di inti domain, cakupan tes inti ≥ 85%. |
| NFR-05 | **Privasi**: tidak ada penyimpanan gambar pengguna, tidak ada panggilan jaringan saat inferensi (kecuali unduh model sekali, didokumentasikan). |
| NFR-06 | **Aksesibilitas**: lihat FR-APP-06. |
| NFR-07 | **Dokumentasi**: README (instalasi, penggunaan CLI/aplikasi, cara mereproduksi eksperimen), DECISIONS.md, ANNOTATION_GUIDE.md. |
| NFR-08 | **Lisensi dependensi** dicatat di `docs/LICENSES.md`. |
| NFR-09 | **Observabilitas**: *logging* terstruktur (tingkat dapat diatur), mencatat durasi tiap tahap. |
| NFR-10 | **Portabilitas**: berjalan di Windows 10/11, Linux, dan Docker. Perintah `make` punya padanan skrip lintas platform (`tasks.py`/`justfile`) karena banyak anggota tim memakai Windows. |

---

## 11. Perintah Standar (`Makefile` / skrip padanan)

| Perintah | Fungsi |
|---|---|
| `make setup` | Buat lingkungan, pasang dependensi inti + ekstra |
| `make check` | `ruff` + `mypy` + `pytest` (tanpa tes OCR berat) |
| `make test-ocr` | Tes integrasi OCR (butuh ekstra) |
| `make app` | Jalankan Streamlit |
| `make synth` | Buat data sintetis |
| `make data-validate` | Validasi dataset + lexicon |
| `make experiments` | Grid OCR → penyetelan ambang → evaluasi uji → laporan |
| CLI | `labelcerdas analyze <img> --engine paddle --preproc D --out result.json` · `labelcerdas eval ocr` · `labelcerdas eval allergen` · `labelcerdas tune` · `labelcerdas lexicon check` · `labelcerdas data fetch-off` · `labelcerdas synth` |

---

## 12. Risiko dan Mitigasi

| ID | Risiko | Dampak | Mitigasi |
|---|---|---|---|
| R1 | Instalasi PaddlePaddle/EasyOCR/PyTorch berat atau konflik, terutama di Windows | Pengembangan terhenti | Ekstra opsional, Docker, lingkungan terpisah per engine, cache OCR sebagai JSON |
| R2 | Dataset kecil dan tidak seimbang | Metrik tidak stabil | Target ≥ 200 citra, pembagian per produk, bootstrap, laporan n per kategori |
| R3 | Binarisasi merusak OCR deep learning | Hasil kontra-intuitif | Diperlakukan sebagai temuan, bukan kegagalan; konfigurasi D tanpa binarisasi |
| R4 | Lexicon tidak lengkap (OOV) | *False negative* | Perluas dari analisis kesalahan, `ambiguous`, laporkan OOV sebagai penyebab terpisah |
| R5 | *Fuzzy* menimbulkan tabrakan ("ikan" vs "kain", "susu" vs "sisu") | *False positive* | Ambang ketat untuk istilah pendek, `t_high`, kepercayaan OCR, tingkat REVIEW |
| R6 | Pengguna menafsirkan "tidak ditemukan" sebagai "aman" | Bahaya kesehatan | Prinsip S1–S3, tes otomatis kata terlarang |
| R7 | Label OFF salah atau tidak lengkap | Ground truth bias | Verifikasi manual, tandai `annotation_error` |
| R8 | Lengkungan kemasan tidak tertangani | CER tinggi | Eksperimen *unwarping*/perspektif; laporkan sebagai batasan, bukan disembunyikan |
| R9 | Waktu anotasi membengkak | Jadwal mundur | Pra-isi OCR + koreksi, batasi transkripsi ke ROI, prioritaskan kualitas anotasi alergen |
| R10 | Agen "berhalusinasi" API pustaka | Kode rusak | Aturan §0.5: verifikasi dokumentasi resmi, tes integrasi, versi dipin |
| R11 | Ketergantungan pada kuota model Antigravity | Pekerjaan berhenti di tengah | Kerjakan per fase kecil, simpan status di repositori, gunakan model lebih hemat untuk tugas mekanis |

---

## 13. Rencana Fase (alur kerja agen dengan gerbang persetujuan manusia)

Tiap fase: agen menghasilkan *Implementation Plan* → manusia menyetujui → implementasi → `make check` hijau → *Walkthrough* → gerbang.

| Fase | Isi | Definisi selesai (DoD) | Gerbang manusia |
|---|---|---|---|
| **0 Fondasi** | Struktur repo, `pyproject`, Makefile/padanan Windows, lint/tes, `AGENTS.md`, `DECISIONS.md` (versi terpin), Dockerfile, CI sederhana | `make setup && make check` hijau di mesin bersih | Tim menyetujui keputusan teknis |
| **1 Inti domain** | `models.py`, `normalize.py`, `lexicon.py` + YAML seed, `match/*` (exact, fuzzy, berbobot, statement), simulator derau OCR untuk tes | Semua AC §7.5–7.8 lulus; tes Lampiran G; cakupan ≥ 85% | **Tim memverifikasi isi lexicon** |
| **2 Citra dan OCR** | `io.py`, `preprocess/*` (A–E), adaptor Paddle dan EasyOCR, cache OCR, kualitas citra | AC §7.1–7.3 lulus; kedua engine jalan pada citra sintetis | Tim mencoba di mesin masing-masing |
| **3 ROI dan Analyzer** | `roi.py`, `analyze.py`, `visualize.py`, CLI `analyze` | AC §7.4, §7.9; golden test tata letak | Review keluaran JSON dan sorotan |
| **4 Data dan evaluasi** | Skema + validator data, generator sintetis, pengambil OFF, split per produk, modul metrik, bootstrap, tuning, analisis kesalahan, laporan | AC §7.11–7.12; tes metrik dengan nilai tangan; `make experiments` pada data sintetis menghasilkan `reports/` | **Tim menyerahkan dataset nyata beranotasi** |
| **5 Aplikasi demo** | Streamlit sesuai §7.10 | AC FR-APP lulus, termasuk `AppTest` | Uji coba di ponsel |
| **6 Eksperimen nyata dan finalisasi** | Jalankan grid pada data nyata, pilih konfigurasi E, setel ambang di validasi, evaluasi uji sekali, analisis kesalahan, README, laporan siap masuk makalah | Semua target §9 dilaporkan (tercapai atau tidak), reproduksi dari repo bersih | Tim menafsirkan hasil |

**Paralelisasi di Antigravity (Manager view):** boleh menjalankan agen paralel hanya pada direktori yang tidak saling tumpang tindih, misalnya (a) `match/` + `lexicon` + tes, (b) `data/` + `synth` + validator, (c) `app/`. Hindari dua agen menyunting `models.py` atau `pyproject.toml` bersamaan.

---

## 14. Kriteria Penerimaan Global (Definition of Done proyek)

1. Dari repositori bersih: `make setup && make check && make experiments` berjalan tanpa intervensi manual (pada data yang tersedia).
2. `labelcerdas analyze` dan aplikasi Streamlit menghasilkan keluaran yang memenuhi S1–S6 dan FR-OUT-03/04.
3. Laporan `reports/` memuat: tabel CER/WER (2 engine × A–E) dengan CI; tabel P/R/F1 (strict dan inclusive, micro/macro/per kategori) dengan n dan CI; kurva P–R; ablasi §7.12; analisis kesalahan; beban peninjauan.
4. Pembagian data per produk terbukti oleh tes (`no product in both val and test`).
5. Ambang dibekukan sebelum evaluasi uji, dan konfigurasi tuning tercatat.
6. Cakupan tes inti ≥ 85%; `ruff` dan `mypy` bersih.
7. Dokumentasi lengkap (NFR-07).

---

## 15. Keterlacakan ke Proposal

| Proposal | Dipenuhi oleh |
|---|---|
| RM1 / TP1 — pra-pengolahan tahan glare, miring, lengkung | FR-PRE-01..03, FR-ROI, FR-EVAL-02 |
| RM2 / TP2 — CER/WER PaddleOCR vs EasyOCR, dengan/tanpa pra-pengolahan | FR-OCR, FR-EVAL-01..02, H1, H2 |
| RM3 / TP3 — lexicon BPOM + fuzzy (Levenshtein) | FR-LEX, FR-MATCH, FR-EVAL-05 |
| RM4 / TP4 — Precision/Recall/F1, kasus teks terpotong/salah baca | FR-EVAL-03..08, §9 |
| Batasan 1–5 dan disclaimer medis | §3.2, §3.3, FR-OUT-03 |
| §3.1 diagram alir | §6.2 |
| §3.2 dataset lokal + OFF + anotasi + pembagian val/test | §8 |
| §3.3 konfigurasi A–E | FR-PRE-02 |
| §3.4 normalisasi | FR-NORM |
| §3.5 lexicon + algoritma matching + prioritas Recall + "perlu dicek manual" | FR-LEX, FR-MATCH, S2 |
| §3.6 metrik (CER, WER, P/R/F1, micro/macro) | FR-EVAL-01, 03 |

---

## 16. Asumsi Default dan Pertanyaan Terbuka

Agen memakai asumsi berikut kecuali tim mengubahnya, dan mencatat setiap penyimpangan di `docs/OPEN_QUESTIONS.md`.

| # | Asumsi default | Perlu dikonfirmasi tim |
|---|---|---|
| Q1 | Platform = web demo Streamlit + CLI; Android di luar cakupan | Apakah dosen mengharapkan aplikasi mobile? |
| Q2 | Daftar 9 kategori = daftar proposal; moluska (cumi, kerang) **tidak** termasuk | Cek teks resmi BPOM 31/2018 dan putuskan |
| Q3 | Pembagian 40/60 per produk | Setuju? |
| Q4 | Target dataset ≥ 200 citra | Kapasitas pengumpulan tim? |
| Q5 | Tesseract tidak diimplementasikan | Diminta dosen sebagai pembanding? |
| Q6 | Klasifikasi pernyataan (FR-STMT) dan jarak berbobot masuk lingkup (Should) | Disetujui atau dipotong demi waktu? |
| Q7 | Tenggat dan format luaran akhir (kode, laporan, demo, makalah) | Tanggal pasti dan rubrik penilaian? |
| Q8 | Aplikasi dijalankan lokal/dalam Docker, tidak di-*deploy* publik | Perlu hosting? Bila ya, pertimbangkan privasi dan biaya |

**Perbedaan PRD terhadap proposal (disengaja):** (1) Levenshtein berbobot ditambahkan karena contoh proposal tidak lolos ambangnya sendiri (A1); (2) klasifikasi pernyataan jejak/negasi ditambahkan (A6); (3) tiga tingkat hasil dibakukan; (4) pembagian data per produk dan bootstrap ditambahkan (A4, A5); (5) data sintetis ditambahkan khusus untuk pengembangan.

---

# LAMPIRAN

## Lampiran A — Kontrak Data (titik awal; agen boleh menyempurnakan dengan tetap menjaga semantik)

```python
# src/labelcerdas/models.py
from __future__ import annotations
from enum import Enum
from pydantic import BaseModel, Field

class Tier(str, Enum):
    DETECTED = "DETECTED"
    REVIEW = "REVIEW"
    NOT_FOUND = "NOT_FOUND"

class MatchType(str, Enum):
    EXACT = "EXACT"
    FUZZY = "FUZZY"
    FUZZY_WEIGHTED = "FUZZY_WEIGHTED"
    AMBIGUOUS_TERM = "AMBIGUOUS_TERM"

class Statement(str, Enum):
    CONTAINS = "CONTAINS"
    MAY_CONTAIN = "MAY_CONTAIN"
    FREE_FROM = "FREE_FROM"

Point = tuple[float, float]

class OcrLine(BaseModel):
    text: str
    box: list[Point] = Field(min_length=4, max_length=4)
    conf: float = Field(ge=0, le=1)

class OcrResult(BaseModel):
    engine: str            # "paddleocr" | "easyocr"
    model_name: str        # nama model yang benar-benar dimuat (log, lihat A3)
    lib_version: str
    lines: list[OcrLine]
    elapsed_s: float

class Roi(BaseModel):
    lines: list[OcrLine]
    found: bool
    anchors_hit: list[str] = []
    stop_hit: str | None = None

class Evidence(BaseModel):
    category: str
    lexicon_term: str
    matched_text: str
    similarity: float = Field(ge=0, le=1)
    match_type: MatchType
    statement: Statement = Statement.CONTAINS
    tier: Tier
    ocr_conf: float
    boxes: list[list[Point]] = []

class CategoryResult(BaseModel):
    category: str
    display: str
    tier: Tier
    statement: Statement | None = None
    evidences: list[Evidence] = []

class ImageQuality(BaseModel):
    blur_score: float
    brightness: float
    saturated_fraction: float
    warnings: list[str] = []

class AnalysisResult(BaseModel):
    text_lines: list[str]
    roi: Roi
    categories: list[CategoryResult]       # selalu 9 kategori, urut tetap
    quality: ImageQuality
    warnings: list[str] = []
    meta: dict                              # engine, preproc, ambang, versi, commit
    elapsed_s: float
    disclaimer: str                         # selalu diisi dengan teks baku FR-OUT-03
```

## Lampiran B — Lexicon Seed (`data/lexicon/allergens.yaml`)

> **STATUS: SEED.** Wajib divalidasi dan diperluas tim terhadap label produk nyata dan teks BPOM 31/2018. Semua istilah huruf kecil. Agen mengimplementasikan skema dan memuat berkas ini apa adanya, lalu tim memperluasnya.

```yaml
version: "0.1-seed"
meta:
  source: "Peraturan BPOM No. 31 Tahun 2018 (verifikasi tim) + perluasan manual"
  status: "SEED - wajib divalidasi tim"

categories:
  susu:
    display: "Susu dan produk turunannya"
    terms: [susu, susu bubuk, susu skim, susu murni, susu full cream, protein susu, lemak susu,
            milk, milk powder, skim milk, whole milk, milk protein, milk fat, butterfat,
            laktosa, lactose, kasein, casein, kaseinat, caseinate, natrium kaseinat, sodium caseinate,
            whey, whey protein, protein whey, laktalbumin, laktoglobulin, lactalbumin,
            mentega, butter, ghee, keju, cheese, krim, cream, yoghurt, yogurt, kefir]
    ambiguous: [krimer, krim nabati, non dairy creamer, non-dairy creamer, creamer, perisa susu, flavor susu, milk flavour]

  telur:
    display: "Telur dan produk turunannya"
    terms: [telur, putih telur, kuning telur, bubuk telur, tepung telur, egg, egg white, egg yolk, egg powder,
            albumin, ovalbumin, ovomukoid, lisozim, lysozyme, lesitin telur, egg lecithin,
            mayones, mayonnaise, mayonaise]
    ambiguous: []

  ikan:
    display: "Ikan dan produk turunannya"
    terms: [ikan, fish, tuna, salmon, tongkol, ikan teri, teri, anchovy, sarden, sardine, makarel, mackerel,
            cod, surimi, kaldu ikan, saus ikan, kecap ikan, fish sauce, minyak ikan, fish oil,
            gelatin ikan, fish gelatin, ekstrak ikan]
    ambiguous: []

  krustasea:
    display: "Krustasea dan produk turunannya"
    terms: [krustasea, crustacean, crustaceans, udang, shrimp, prawn, kepiting, crab, rajungan, lobster,
            krill, ebi, udang kering, terasi, belacan, pasta udang, shrimp paste, kaldu udang, ekstrak udang]
    ambiguous: []

  kacang_tanah:
    display: "Kacang tanah dan produk turunannya"
    terms: [kacang tanah, peanut, peanuts, groundnut, minyak kacang tanah, peanut oil, arachis oil,
            mentega kacang, peanut butter, selai kacang, pasta kacang, bumbu kacang]
    ambiguous: [kacang, nuts, nut, kacang-kacangan]

  kacang_pohon:
    display: "Kacang pohon (tree nuts) dan produk turunannya"
    terms: [kacang pohon, tree nut, tree nuts, almond, kacang almond, badam, susu almond, almond milk,
            hazelnut, kacang hazel, walnut, kenari, cashew, kacang mete, mete, jambu mete,
            pistachio, pistasio, macadamia, makadamia, pecan, brazil nut, kacang brazil, marzipan]
    ambiguous: [kemiri, candlenut]

  kedelai:
    display: "Kedelai dan produk turunannya"
    terms: [kedelai, soya, soy, soybean, soybeans, protein kedelai, soy protein, isolat protein kedelai,
            lesitin kedelai, soy lecithin, tepung kedelai, minyak kedelai, soybean oil,
            susu kedelai, soy milk, tempe, tahu, tofu, kecap, kecap manis, kecap asin, soy sauce,
            tauco, miso, edamame]
    ambiguous: [lesitin, lecithin, ins 322, e322, protein nabati, vegetable protein, hydrolyzed vegetable protein, hvp]

  gluten:
    display: "Serealia mengandung gluten dan produk turunannya"
    terms: [gluten, gandum, wheat, tepung terigu, terigu, tepung gandum, wheat flour, gandum utuh, whole wheat,
            rye, gandum hitam, barley, jelai, oat, oats, havermut, malt, malt barley, ekstrak malt, malt extract,
            spelt, semolina, durum, couscous, seitan, bulgur, kamut, triticale, pati gandum, wheat starch,
            protein gandum, wheat protein]
    ambiguous: [tepung, flour, tepung roti, tepung panir, breadcrumb, breadcrumbs, panir]

  sulfit:
    display: "Sulfit (kadar tertentu)"
    terms: [sulfit, sulfite, sulphite, sulfur dioksida, sulfur dioxide, sulphur dioxide, so2,
            natrium sulfit, natrium bisulfit, natrium metabisulfit, kalium metabisulfit, kalium bisulfit,
            kalsium sulfit, sodium metabisulfite, potassium metabisulfite,
            ins 220, ins 221, ins 222, ins 223, ins 224, ins 226, ins 227, ins 228,
            e220, e221, e222, e223, e224, e226, e227, e228]
    ambiguous: []
    note: "Ambang kadar tidak dapat diverifikasi dari teks. Selalu sertakan catatan ini pada keluaran."

# Frasa yang mengonsumsi rentang teks tanpa menandai alergen (longest-match-wins)
exclusions:
  [mentega kakao, cocoa butter, kacang hijau, kacang merah, kacang polong, kacang panjang, kacang hitam,
   tepung beras, tepung ketan, tepung tapioka, tepung jagung, tepung sagu, tepung kentang, rice flour,
   pati jagung, pati singkong, pati tapioka, corn starch, tapioca starch, potato starch,
   kelapa, santan, coconut, coconut milk, minyak kelapa]

# Penanda jenis pernyataan (FR-STMT)
cues:
  may_contain: [dapat mengandung, mungkin mengandung, bisa mengandung, mengandung jejak, jejak,
                diproduksi di fasilitas yang juga mengolah, diproduksi pada lini yang sama,
                diproses di fasilitas, may contain, might contain, traces of,
                produced in a facility, processed in a facility that also, manufactured on shared equipment]
  free_from:   [bebas, tanpa, tidak mengandung, free from, free of, "-free", gluten free, dairy free]
  contains:    [mengandung, contains, informasi alergen, allergen information, peringatan alergi]
```

## Lampiran C — Pemetaan Kebingungan OCR (untuk FR-NORM dan FR-MATCH-05)

| Pasangan | Biaya substitusi berbobot | Catatan |
|---|---|---|
| o ↔ 0, o ↔ u, c ↔ e | 0,5 | |
| i ↔ l, i ↔ 1, l ↔ 1 | 0,5 | |
| s ↔ 5, b ↔ 8, g ↔ 9, z ↔ 2 | 0,5 | |
| n ↔ u, h ↔ b, a ↔ o | 0,5 | |
| rn ↔ m, cl ↔ d, vv ↔ w | 0,5 untuk dua karakter ↔ satu karakter | |
| lainnya | 1,0 | sisip/hapus selalu 1,0 |

## Lampiran D — Contoh Konfigurasi

```yaml
# configs/default.yaml
engine: paddle            # paddle | easyocr
preproc: D_clahe_deglare_deskew
max_side: 2000
match:
  distance: weighted      # plain | weighted
  t: 0.80
  t_high: 0.90
  t_short: 0.90            # istilah < short_len, Levenshtein polos
  t_short_weighted: 0.85   # istilah < short_len, jarak berbobot
  short_len: 5
  ocr_conf_low: 0.60
  use_statement: true
  use_exclusions: true
eval:
  seed: 42
  bootstrap_n: 1000
  recall_target: 0.95
  split: {val: 0.4, test: 0.6, group_by: product_id}
```

```yaml
# configs/preproc/D_clahe_deglare_deskew.yaml
steps:
  - {name: glare_reduction, method: clahe_L, clip_limit: 2.0, tile: [8, 8], saturated_thresh: 245}
  - {name: deskew, method: min_area_rect, max_angle: 20}
  - {name: denoise, method: none}
binarize: none
```

## Lampiran E — `AGENTS.md` (salin ke akar repositori)

```markdown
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
```

## Lampiran F — Prompt Kickoff per Fase (tempel ke panel agen Antigravity)

**Fase 0:**
> Baca `docs/PRD.md` dan `AGENTS.md` sepenuhnya. Kerjakan **Fase 0 (Fondasi)** pada PRD §13. Mulai dengan menghasilkan Implementation Plan dan daftar pertanyaan terbuka; jangan menulis kode sebelum saya menyetujui plan. Resolusikan dan pin versi dependensi stabil terbaru yang kompatibel (verifikasi dokumentasi resmi), catat di `docs/DECISIONS.md`. Pastikan `make setup && make check` hijau, dan sediakan padanan Windows untuk Makefile.

**Fase 1:**
> Lanjutkan ke **Fase 1 (Inti domain)**. Implementasikan FR-NORM, FR-LEX, FR-MATCH, FR-STMT sesuai PRD §7.5–7.8 dan Lampiran A–C. Tulis tes terlebih dahulu dari tabel kasus di Lampiran G, termasuk contoh `sosu`→`susu` (REVIEW pada mode berbobot, NOT_FOUND pada mode polos), `gand um`→`gandum`, `mentega kacang`, `susu kedelai`, `tidak mengandung susu`. Jangan mengimpor pustaka OCR. Hasilkan Walkthrough dan tandai jelas asumsi yang kamu buat.

**Fase 2:**
> Lanjutkan ke **Fase 2 (Citra dan OCR)**. Implementasikan FR-IMG, FR-PRE (konfigurasi A–E), FR-OCR (PaddleOCR model Latin, EasyOCR `id,en`), dan cache OCR. Verifikasi di dokumentasi resmi bagaimana memilih model Latin pada PaddleOCR 3.x dan log nama model yang benar-benar dimuat. Tes integrasi ditandai `@pytest.mark.ocr` dan dilewati bila ekstra tidak terpasang.

**Fase 3:**
> Lanjutkan ke **Fase 3 (ROI dan Analyzer)**. Implementasikan FR-ROI, `Analyzer`, `visualize`, dan CLI `analyze` dengan keluaran `AnalysisResult` JSON. Buat golden test untuk ≥ 6 pola tata letak. Pastikan disclaimer baku selalu ada dan tes pemindai kata terlarang (FR-OUT-04) lulus.

**Fase 4:**
> Lanjutkan ke **Fase 4 (Data dan evaluasi)**. Implementasikan skema + validator data, generator sintetis, pengambil Open Food Facts (patuhi lisensi dan laju permintaan), pembagian per produk, metrik CER/WER/P/R/F1 (strict dan inclusive, micro/macro/per kategori), bootstrap per produk, penyetelan ambang di validasi, analisis kesalahan, dan `make experiments`. Verifikasi implementasi CER/WER terhadap `jiwer`. Jalankan hanya pada data sintetis dan beri label jelas pada laporan.

**Fase 5:**
> Lanjutkan ke **Fase 5 (Aplikasi demo)**. Implementasikan Streamlit sesuai FR-APP (mobile-first, aksesibel, bahasa Indonesia, disclaimer permanen) dan tes `AppTest`. Jangan menyimpan gambar pengguna.

**Fase 6:**
> Data nyata sudah tersedia di `data/`. Jalankan validator, lalu **Fase 6**: grid eksperimen, pilih konfigurasi E dari hasil A–D, setel ambang pada validasi, bekukan, evaluasi uji **sekali**, hasilkan laporan lengkap sesuai PRD §14. Jangan mengubah ambang setelah melihat hasil uji. Tandai semua temuan yang kontra-intuitif secara jujur.

## Lampiran G — Tabel Kasus Uji Awal (diperluas agen hingga ≥ 40 baris)

| # | Input (hasil OCR) | Harapan |
|---|---|---|
| 1 | `komposisi: tepung terigu, gula, susu bubuk` | gluten=DETECTED, susu=DETECTED |
| 2 | `sosu skim` | mode berbobot: susu=REVIEW. Mode polos: susu=NOT_FOUND (didokumentasikan sebagai kelemahan yang diukur di ablasi) |
| 3 | `gand um` (terpisah) | gluten=DETECTED via penggabungan kontekstual |
| 4 | `mentega kacang` | kacang_tanah=DETECTED, **bukan** susu |
| 5 | `susu kedelai` | kedelai=DETECTED, **bukan** susu |
| 6 | `mentega kakao` | tidak ada alergen (pengecualian) |
| 7 | `tepung beras, tepung tapioka` | tidak ada alergen |
| 8 | `kacang` (sendirian) | kacang_tanah=REVIEW (ambigu) |
| 9 | `lesitin` | kedelai=REVIEW (ambigu) |
| 10 | `lesitin kedelai (ins 322)` | kedelai=DETECTED |
| 11 | `tidak mengandung susu` | susu **bukan** CONTAINS; informatif FREE_FROM |
| 12 | `dapat mengandung kacang tanah dan gandum` | kacang_tanah=MAY_CONTAIN, gluten=MAY_CONTAIN |
| 13 | `may contain traces of milk` | susu=MAY_CONTAIN |
| 14 | `t3pung terigu` | gluten=DETECTED (koreksi 3→e dalam kata) |
| 15 | `10 mg/kg`, `ins 223` | angka dilindungi; `ins 223` → sulfit=DETECTED |
| 16 | `terasi, bawang putih` | krustasea=DETECTED |
| 17 | `ikan` vs `kain` | `kain` tidak menandai ikan (istilah pendek ketat) |
| 18 | teks kosong | semua NOT_FOUND + peringatan "tidak ada teks terbaca" + disclaimer |
| 19 | tanpa jangkar ROI | `roi.found=false`, seluruh teks diproses, peringatan tampil |
| 20 | `soy lecithin, wheat flour, skimmed milk powder` | kedelai, gluten, susu = DETECTED |

*(Agen menambahkan kasus: kolom ganda, hyphenation akhir baris, huruf besar semua, campur ID/EN, kode E-number, persen, tanda kurung bersarang, istilah turunan: kasein/whey/laktosa, mayones, kecap, tempe, udang, kenari/mete, dll.)*
