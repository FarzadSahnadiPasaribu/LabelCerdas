# Interaction Brief — LabelCerdas "Hidup"

Status: **draf untuk Gerbang 2**. Sumber: [peta_interaksi_i0.md](file:///C:/Users/USER/.gemini/antigravity/brain/ad974626-514e-4945-bcf4-f784f819997e/peta_interaksi_i0.md) (disetujui), spike teknis di Streamlit 1.67.0, dan kode `engine.py`/`analyze.py`. Identitas visual, struktur bagian, teks yang sudah disetujui, dan `src/labelcerdas/*` **tidak diubah**.

Prinsip: setiap interaksi harus **mengajar**, **menolong**, atau **membuktikan** (status/transparansi). Kolom "Fungsi" di bawah memuat jawabannya; yang tidak punya jawaban dibuang.

## 1. Hasil spike (kode sekali pakai, sudah dihapus)

| Uji | Hasil terukur di peramban | Konsekuensi |
|---|---|---|
| `st.html(unsafe_allow_javascript=True)` + `<script src="/app/static/…js">` | Berjalan; `runs=1` per muatan halaman, tidak berulang saat muat ulang | Jalur JS landing terkonfirmasi |
| Kontainer gulir | `stMain`: `overflow-y:auto`, `scrollable=true`; `window` **tidak** bergulir (`windowScrollable=false`, `scrollY=0`) | Semua pengamat memakai `stMain` sebagai `root` |
| `IntersectionObserver({root: stMain})` | Terpicu (`[true]`) setelah `scrollTop=1700` | Scroll-spy dan scrollytelling layak tanpa pendengar gulir |
| `position: sticky` dalam `st.html` | `stickyTop = 0` setelah gulir 1700 px | Header lengket dan panel lengket L4 layak (uji ulang di DOM nyata landing) |
| Piktogram via `mask-image` + `currentColor` dari `/app/static/*.svg` | Terkirim 200, `maskImage` terpasang, ikon 24×24 terlihat | Jalur K1 terkonfirmasi (juga berfungsi tanpa JS) |
| SVG lewat DOM API (`createElementNS`) | Berhasil | JS boleh membuat SVG; hanya penanda HTML yang dibuang sanitizer |
| `st.iframe(HTML-string)` | Menjadi `srcdoc`, sandbox `allow-scripts allow-same-origin`; JS jalan; `parentSameOrigin:true`; tinggi otomatis 339 px (terukur, bukan 150/400); klik tombol dalam iframe merespons | Jalur penampil A5 layak. **Belum terbukti:** Tab/Enter dalam iframe (alat uji tidak bisa masuk frame `origin="null"`) → uji Go/No-Go di I3 |
| Keamanan iframe | Same-origin dengan aplikasi → **bukan isolasi** | Data masuk lewat JSON ter-escape (`<`→`\u003c`), semua teks OCR dirender dengan `textContent` |

## 2. Token gerak dan anggaran

```css
--t-fast: 140ms;  --t-base: 240ms;  --t-slow: 480ms;
--ease-out: cubic-bezier(.2,.7,.2,1);  --ease-inout: cubic-bezier(.6,0,.2,1);
```
Hanya `transform` dan `opacity`. Jeda bertahap 120–150 ms, total ≤ 1,2 dtk. `prefers-reduced-motion: reduce` → keadaan akhir instan.

| Layar | Animasi otomatis (maks. 1) | Sisanya |
|---|---|---|
| Landing | Garis pindai hero, **sekali** saat pertama terlihat (2,6 dtk) | Semua membalas aksi: kontrol hero, ketik, chip, langkah scrollytelling, progres baca (digerakkan gulir) |
| Pemindai | Garis pindai di atas foto **selama OCR berlangsung**, berhenti saat selesai (terbatas oleh tugas, bukan berulang tanpa henti) | Hasil muncul bertahap sekali setelah selesai; zoom/pilih membalas aksi |

Anggaran JS landing (≤ 30 KB mentah; JSON data dihitung terpisah dan dilaporkan): kemiripan terbobot ≈ 3, hero ≈ 6, cek bahan ≈ 4, alergen saya ≈ 2, scrollytelling ≈ 3, nav ≈ 2, baris alergen ≈ 1,5, mikro ≈ 1 → **≈ 22,5 KB**.

## 3. Interaksi LANDING

| ID | Pri. | Fungsi | Pemicu → umpan balik | Papan ketik / sentuh | Cadangan tanpa JS / tanpa gerak | Jalur & risiko |
|---|---|---|---|---|---|---|
| **L1** Hero terkendali | Must | Mengajar mekanisme inti | Pilih contoh (4, fiktif) → label & hasil berganti 240 ms; sakelar pantulan; penggeser 0,70–0,95 → kata diklasifikasi ulang, angka kemiripan terlihat; hover/fokus/ketuk baris ↔ sorot kata. Pindai otomatis sekali; "Pindai ulang" tetap ada. Hasil di `aria-live="polite"`. Keadaan: awal=contoh (a), kosong=(d) "Bukan jaminan", galat: tidak ada | Kontrol segmen = `radiogroup` native (panah); sakelar `role="switch"`; penggeser `<input type=range>` dengan `aria-valuetext`; baris = tombol `aria-pressed` | Contoh (a) keadaan akhir statis; `reduce` → tanpa pindai, hasil langsung | **Kemiripan dihitung di Python** saat build (`landing-data`), JS hanya membandingkan dengan ambang → tak perlu porting untuk L1. Tier mengikuti `engine._tier`; tes paritas Python↔JS di seluruh grid penggeser. Penggeser menggeser `t` dan `t_short_weighted` bersama (selisih 0,05); tanda nilai LabelCerdas 0,80/0,85; label "Simulasi pada data contoh". Risiko: hero sudah punya animasi CSS → digabung, bukan dua |
| **L2** Cek nama bahan | Must | Menolong, memperlihatkan pencocokan mendekati | Ketik → saran (≤ 6) → kartu hasil 240 ms. `kasein`→kelompok Susu + nama lain; `kasen`→"Mirip “kasein” (0,83). Perlu dicek."; `lesitin`→ambigu, Perlu dicek; `gula`→"Tidak ditemukan di kamus LabelCerdas. Bukan berarti tidak ada." | `role="combobox"`, `aria-expanded/controls/activedescendant`; panah, Enter, Esc; chip contoh (kasein, terigu, lesitin, kecap, terasi, whey) | Daftar statis 6 contoh `<dl>` | `lexicon.json` dibuat dari YAML (`python tasks.py landing-data`; Windows tanpa `make`); tes sinkron. JS port `weighted_similarity` + tes paritas ≥ 30 pasangan (toleransi 0,005). **Angka koreksi:** `su5u`/`susu`=0,875; `su5u bubuk`/`susu bubuk`=0,95; `kasen`/`kasein`=0,833. Risiko: kamus ≈ 10 KB JSON |
| **L3** Alergen saya | Should | Menolong (personalisasi) | Chip multi-pilih → baris terpilih menonjol, sisanya redup (kontras tetap ≥ 4,5:1, bukan hanya opasitas); tombol "Buka aplikasi" → `/pindai?alergen=susu,telur` | Chip `aria-pressed` | Tanpa JS: tautan biasa | Kunci = kunci kategori leksikon; aplikasi memakai *whitelist*. Tanpa cookie/penyimpanan |
| **L4** Scrollytelling | Must | Mengajar alur 6 langkah | Langkah masuk zona tengah → visual lengket berganti (cross-fade `--t-slow`), titik progres aktif. Titik dapat diklik/difokus untuk melompat | Titik = tombol, `aria-current="step"`; gulir ke langkah memindahkan fokus ke judulnya | Ponsel, `reduce`, tanpa JS: tiap langkah membawa visual mini sendiri, tanpa lengket | `IntersectionObserver(root: stMain, rootMargin -45%)`; visual dari HTML/CSS (SVG inline dibuang sanitizer). **Risiko tertinggi:** lengket butuh leluhur tanpa `overflow` → uji di DOM nyata; jika gagal, otomatis pakai tata letak ponsel |
| **L5** Navigasi hidup | Must | Penanda posisi | Header lengket; garis bawah bagian aktif (`aria-current="location"`); bilah progres 2 px | Tautan jangkar standar; `scroll-margin-top` | Tanpa JS: header lengket CSS tetap jalan | Scroll-spy: IO. Progres: `animation-timeline: scroll()` bila didukung (`@supports`); **cadangan = progres bersegmen per bagian lewat IO** (bukan pendengar gulir mentah, sesuai §1.8) |
| **L6** Piktogram + baris reaktif | Must | Mengajar contoh penulisan | 10 piktogram (9 + moluska) 24 px, garis 2 px, sudut tegas. Klik/Enter/Spasi membuka contoh tertulis ("…susu bubuk, kasein…") dengan stabilo; hover hanya menonjolkan | Tombol `aria-expanded` di sel pertama; target ≥ 44 px | Tanpa JS: contoh selalu terlihat (CSS menyembunyikan hanya bila kelas `lc-js` ada) | `app/static/icons/allergen/*.svg` + `mask-image` (K1). Berlaku juga di hasil aplikasi (di dalam iframe A5 dipakai SVG inline) |
| **L8** Mikro-interaksi | Must | Umpan balik tekan/fokus | Tekan `scale(.98)` 140 ms; cincin fokus beranimasi halus; FAQ buka/tutup dengan `::details-content`+`interpolate-size` bila `@supports` | Native | Tanpa dukungan: perilaku saat ini | **Dipotong:** "salin tautan bagian" (nilai rendah) |
| **L9** Jalur cepat | Must | Menolong penilai | "Coba dengan contoh" di hero dan ajakan akhir → `/pindai?contoh=1` | Tautan | Tautan biasa | — |
| ~~L7~~ | Ditunda | Sisi manusia | — | — | — | Dikeluarkan dari lingkup (disetujui di Gerbang 1) |

## 4. Interaksi APLIKASI PEMINDAI

| ID | Pri. | Fungsi | Pemicu → umpan balik | Papan ketik / sentuh | Jalur & risiko |
|---|---|---|---|---|---|
| **A1** Galeri contoh | Must | Menolong penilai tanpa kemasan | 4 kartu (biasa, berpantulan, miring/melengkung, teks sangat kecil), tiap kartu menyebut yang didemonstrasikan; **klik = langsung memindai**. `?contoh=1` → memilih contoh 1 lalu berhenti di "Periksa". Panel "Panduan memotret" (lipat) berisi diagram Lakukan/Hindari | Kartu = `st.button` | 4 PNG dari generator FR-SYN (seed tetap) di `app/static/samples/`, berlabel "contoh fiktif". Diagram = berkas SVG statis lewat `<img>`. Risiko: pastikan keempat contoh benar-benar terbaca OCR dan menghasilkan temuan yang berarti (dicek di I3) |
| **A2** Alur 3 langkah | Must | Menunjukkan posisi | "Foto → Periksa → Hasil" (`<ol>`, `aria-current="step"`); setelah foto dipilih muncul "Periksa" **sebelum** OCR; langkah dapat dikembali | Fokus dipindahkan ke judul langkah | `st.session_state["step"]`; skrip kecil memindahkan fokus |
| **A3** Pra-periksa kualitas | Must | Menolong memperbaiki foto | Pengukur ketajaman/cahaya/pantulan + saran konkret; tombol "Foto ulang" dan "Pindai tetap" | Tombol native | `estimate_quality` yang ada; `@st.fragment` agar tidak merender ulang halaman |
| **A4** Proses terlihat | Must | Status sistem | `st.status` dengan tahap nyata dan durasi terukur; garis pindai di atas foto; kerangka hasil menjaga tata letak (CLS 0); galat dengan langkah berikutnya | `aria-live` di status | Analyzer tertutup, jadi **proxy pengukur waktu di sekitar `OcrEngine`** (di `app/`, tanpa mengubah `src/`) memberi 3 segmen nyata: "Merapikan citra" (sebelum mesin dipanggil), "Membaca teks" (mesin), "Mencari komposisi dan mencocokkan" (sesudah mesin). Tahap awal "Menyiapkan mesin OCR" bila pemuatan pertama |
| **A5** Penampil hasil | Must | Membuktikan: hasil dapat ditelusuri | Chip kelompok (dengan piktogram) ↔ kotak pada foto, saling menyorot dan memusatkan; panah kiri/kanan antar temuan; zoom (+/−, roda, cubit), geser, "Atur ulang"; lapisan "Hanya penanda alergen"/"Semua kotak OCR"; laci bukti (kata terbaca, istilah, kemiripan, jenis kecocokan, pernyataan, keyakinan OCR) | Chip dengan roving tabindex; foto fokusable (`+ − 0`, panah) | `st.iframe(HTML)`; daftar hasil juga **dirender statis di dalam HTML** (JS hanya menambah) sehingga "Perlu dicek" tak pernah tersembunyi. Urutan mengikuti FR-APP-03 dan profil. **Go/No-Go di I3:** uji Tab/Enter nyata dalam iframe; bila gagal pakai `st.html`+JS (tanpa iframe) |
| **A6** Profil alergen | Should | Personal | `st.pills` "Alergen saya"; awal dari `?alergen=` (whitelist); kelompok pengguna naik dengan label "Untuk Anda" | Native | Hanya sesi |
| **A7** Kehati-hatian | Should | Menolong tanpa menurunkan kewaspadaan | Segmen "Standar" / "Lebih hati-hati" → cocokkan ulang **dari teks OCR di sesi** dalam `@st.fragment`, keterangan "2 butir tambahan perlu dicek". "Mode peneliti" (expander + spanduk) memuat kontrol penuh (mesin, pra-olah, `t`, jarak) | Native | **Cache OCR dalam memori** (subkelas `OcrCache` di `app/`, tanpa disk). Standar = `default.yaml` (t 0,80 / t_high 0,90 / t_short_weighted 0,85); Hati-hati = turun 0,05 (batas 0,70). **Sidebar dihapus** (K5): kontrol `t` yang bisa dinaikkan pindah ke Mode peneliti |
| **A8** Ringkasan & tindakan | Should | Menolong | "Salin ringkasan" (selalu berakhir "Ini penapis awal, baca label asli."), "Unduh JSON", "Pindai label lain" (menghapus foto, hasil, cache sesi) | Tombol native | Salin = JS `navigator.clipboard`; konfirmasi **inline** `aria-live` (st.toast tidak bisa terpicu dari sisi klien); cadangan: `st.code` yang punya tombol salin. **Dipotong:** "Laporkan hasil keliru" (menulis ke disk, nilai kecil) |
| **A10** Keadaan | Must | Status & langkah berikutnya | Hasil muncul bertahap (pola yang sama dengan hero); keadaan kosong/galat/kualitas buruk/tanpa teks/ROI tidak ditemukan masing-masing dengan langkah berikutnya | `aria-live` | Memakai konstanta peringatan yang ada |
| **A11** Kohesi | Must | Kepercayaan | Header bersama (merek, Beranda, Cara kerja), ikon status dan piktogram yang sama, token gerak yang sama, "Mengapa hasilnya begini?" → `/#cara-kerja` | Tautan | Tautan "Mengapa…" dibuka di **tab baru**: navigasi biasa membuat sesi Streamlit baru dan menghapus hasil. Lihat Keputusan D2 |
| ~~A9~~ | Ditunda | — | — | — | Dikeluarkan dari lingkup |

## 5. Keputusan yang saya butuhkan di Gerbang 2

| # | Keputusan | Rekomendasi |
|---|---|---|
| **D1** | A1 bilang "satu klik menjalankan pemindaian" sedangkan A2 bilang "Periksa" muncul sebelum OCR | Klik galeri = langsung memindai; `?contoh=1` = memilih lalu berhenti di Periksa |
| **D2** | A11 minta token yang sama dengan landing, sedangkan `/pindai` sekarang memakai token lain (Fraunces/Instrument Sans, kertas hangat) dan Anda melarang mengubah palet | Selaraskan `/pindai` ke token landing (Archivo, kobalt, kertas `#F1F3EE`); ikon status dan bentuk tidak berubah. Alternatif: hanya bagikan struktur header, gerak, dan piktogram |
| **D3** | Penampil A5 | `st.iframe` + uji Go/No-Go di I3; cadangan `st.html`+JS |
| **D4** | A4: durasi tahap | 3 segmen terukur lewat proxy (bukan 4 tahap) |
| **D5** | Potongan | L7, A9, "Laporkan hasil keliru", "salin tautan bagian"; konfirmasi salin inline; progres bersegmen sebagai cadangan; `python tasks.py landing-data` menggantikan `make` |

## 6. Risiko lintas-interaksi

| Risiko | Mitigasi |
|---|---|
| Sanitizer membuang `<svg>` / seluruh `<style>` yang berisi `<` di komentar | Piktogram via `mask-image`; tes penjaga komentar CSS dan tes baru untuk JS |
| Skrip dieksekusi ulang | Pengaman idempoten (`window.__lc*`) dan satu titik masuk |
| Selektor `stMain` rapuh | Satu konstanta, dicatat di `docs/DECISIONS.md`; Streamlit dipin 1.67.0; tes `AppTest` + uji peramban |
| Iframe same-origin bukan isolasi | JSON ter-escape, `textContent`, tanpa `innerHTML` dari data OCR |
| Kata terlarang pada string yang dibuat JS | Tes menyapu `static/landing/*.js` dan `demo.json`/`lexicon.json` dengan regex batas kata |
| Kontras keadaan baru | Hitung ulang hover/fokus/redup ke `docs/ui/contrast.md` |

## 7. Urutan kerja setelah Gerbang 2

I2 landing: L5 → L6 → L1 → L2 → L4 → L3 → L8/L9, Gerbang 3. I3 aplikasi: A1/A2/A3 → A4 → A5 (Go/No-Go) → A6/A7 → A8/A10/A11, Gerbang 4. I4: verifikasi §8 prompt dan Walkthrough.
