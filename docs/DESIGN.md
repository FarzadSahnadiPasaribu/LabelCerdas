# Sistem Desain LabelCerdas (`docs/DESIGN.md`)

## 1. Tujuan, Pengguna, dan Nada Produk
LabelCerdas adalah **instrumen bantu penapis awal keselamatan pangan**, bukan halaman pemasaran, bukan produk medis, dan bukan aplikasi hiburan.
- **Pengguna utama:** (1) orang tua anak alergi yang memeriksa kemasan di lorong toko dengan satu tangan, (2) lansia dengan penurunan tajam penglihatan yang membutuhkan huruf jelas serta pembeda bentuk non-warna, dan (3) mahasiswa/dosen penguji yang menilai ketelitian ilmiah bukti pencocokan OCR.
- **Nada & Arah Desain Tunggal — *"Editorial Label Instrument"*:** Mengambil inspirasi dari tipografi label nutrisi dan brosur farmasi cetak yang dirancang dengan baik: latar kertas hangat tak-terkelantang (*unbleached paper*), tinta arang pekat, garis pemisah setipis rambut (*hairline rules*), ruang kosong yang tenang, dan satu aksen merek biru tinta yang netral secara semantik. Setiap elemen hadir karena fungsi keterbacaan keselamatan pangan, tanpa dekorasi *AI slop* (tanpa kartu di dalam kartu, tanpa garis samping tebal 6 px, tanpa gradasi, tanpa *glow*, tanpa metrik raksasa).

## 2. Prinsip Desain (Alasan Keselamatan Pangan)
1. **Netralitas pada ketiadaan temuan (Prinsip S1):** Status *Tidak ditemukan* tidak pernah memakai warna hijau, ikon centang, atau perisai agar orang tua yang terburu-buru tidak menyalahartikan kegagalan baca OCR sebagai jaminan produk.
2. **Peringatan kualitas mendahului kesimpulan (Prinsip S4):** Jika citra buram, gelap, silau (*glare*), atau bagian komposisi tidak terdeteksi, peringatan memotret ulang ditampilkan **paling atas sebelum pita status**, sehingga pengguna tidak memercayai hasil dari foto yang cacat.
3. **Redundansi tiga lapis tanpa bergantung warna (FR-APP-06):** Setiap tingkat status dibedakan sekaligus oleh (a) bentuk geometris ikon SVG (oktagon isi `!` vs belah ketupat garis `?` vs lingkaran garis `i`), (b) urutan tampil vertikal tetap, dan (c) label teks + kalimat alasan lugas.
4. **Kepadatan hanya pada bukti nyata:** Daftar alergen menggunakan pita baris berpemisah garis tipis (`1px`), bukan tumpukan 9 kotak membulat; bukti pencocokan disajikan sebagai daftar baris terstruktur yang nyaman dibaca di ponsel 390 px, bukan tabel *spreadsheet* berkolom sempit.

## 3. Token Desain

### 3.1 Warna (Tinted Neutrals — Tanpa `#000000` atau `#FFFFFF` Murni)
| Token | Hex (Terang — Default) | Hex (`prefers-color-scheme: dark` opsional) | Peran & Alasan Keselamatan Pangan |
|---|---|---|---|
| `bg-paper` | `#F7F4EE` | `#1C2026` | Latar utama hangat yang mengurangi silau layar di bawah lampu toko |
| `bg-surface` | `#FBF9F5` | `#242932` | Permukaan kontrol dan panel bukti tanpa kontras menyilaukan |
| `ink-primary` | `#1F2430` (14,14:1) | `#EAE5DC` (13,04:1) | Teks utama kontras sangat tinggi untuk lansia |
| `ink-secondary` | `#4A5160` (7,25:1) | `#B4B9C4` (8,32:1) | Teks penjelas dan label sekunder (jauh di atas 4,5:1) |
| `rule-hairline` | `#E2DDD3` | `#343B47` | Garis pemisah struktural antarseksi dan antarbaris status |
| `border-control` | `#888276` (3,48:1) | `#7D8594` (3,86:1) | Batas komponen interaktif memenuhi WCAG 1.4.11 (≥ 3,0:1) |
| `accent-brand` | `#2B3A67` (10,05:1) | `#9BB1EE` | Biru tinta non-semantik untuk aksi utama & cincin fokus keyboard |
| `status-detected-fg` | `#B3361E` (5,52:1) | `#F0826C` (5,64:1) | Vermilion tegas untuk teks & ikon oktagon isi **Terdeteksi** |
| `status-detected-wash`| `#F9EAE6` (teks `#9E2B16` 6,38:1) | `#3A2320` | Latar lembut lencana status Terdeteksi |
| `status-review-fg` | `#7D5006` (6,33:1) | `#ECC05F` (8,53:1) | Oker tua untuk garis ikon belah ketupat & teks **Perlu dicek** |
| `status-review-pill` | `#E9B949` (teks `#1F2430` 8,50:1) | `#433619` | Alas dekoratif lencana Perlu dicek (tidak pernah dipakai sendirian untuk ikon) |
| `status-neutral-fg` | `#545B68` (6,22:1) | `#ABB2BF` (6,85:1) | Abu-batu netral untuk ikon lingkaran `i` & teks **Tidak ditemukan** |

*Catatan konsistensi tema Streamlit:* `.streamlit/config.toml` mengunci `base = "light"` dengan palet kertas hangat `#F7F4EE` agar widget bawaan Streamlit tidak pernah berbenturan dengan sistem operasi gelap pengguna; variabel CSS tetap menyediakan padanan `@media (prefers-color-scheme: dark)` bila mode gelap diaktifkan secara eksplisit.

### 3.2 Tipografi (Self-Hosted SIL OFL 1.1 di `app/static/fonts/`)
- **Judul (`headingFont`):** `'Fraunces'`, fallback `'Georgia', 'Cambria', serif`. Bobot 600–700, `letter-spacing: -0.02em`, `line-height: 1.18`. Memberi otoritas tenang khas tajuk editorial/label cetak.
- **Isi & Kontrol (`font`):** `'Instrument Sans'`, fallback `'Segoe UI', system-ui, sans-serif`. Ukuran dasar `16px` (`1rem`), `line-height: 1.55`. Angka skor menggunakan `font-variant-numeric: tabular-nums`.
- **Data Literal OCR (`codeFont`):** `'JetBrains Mono'`, fallback `'Cascadia Mono', 'Consolas', monospace`. Ukuran `0.9rem`, dipakai **hanya** untuk potongan teks mentah OCR dan istilah kamus yang cocok.
- **Skala Modular:** Judul aplikasi `2.0rem` (mobile `1.75rem`), Judul bagian `1.25rem`, Nama kategori `1.05rem` (600), Isi `1.0rem` (`16px`), Keterangan kecil/lencana `0.875rem` (`14px`).

### 3.3 Spasi, Radius, Bayangan, dan Gerak
- **Ritme spasi tak-seragam:** Jarak dalam baris rapat (`6px`–`10px`), jarak antarbaris daftar `14px`, jeda antarbagian besar (`32px`–`44px`) untuk memisahkan fase kerja (masukan vs hasil vs catatan kaki).
- **Radius:** `6px` pada tombol dan bidang masukan; `4px` pada lencana status; `0px` pada baris pita hasil (hanya garis atas/bawah `1px`).
- **Bayangan:** Tanpa `box-shadow` mengambang pada kartu daftar; pemisahan murni memakai latar kertas vs permukaan dan garis `1px solid #E2DDD3`.
- **Gerak:** Satu animasi pemindaian berupa garis pindai tipis (`transform: translateY(...)` + `opacity`) saat OCR bekerja, serta transisi masuk baris hasil `180ms cubic-bezier(0.16, 1, 0.3, 1)` (`opacity` + `translateY(6px)`). Seluruh animasi dimatikan penuh melalui `@media (prefers-reduced-motion: reduce)`.

## 4. Pola Komponen & Aturan Status
1. **Pita Disclaimer Atas:** Satu baris tipis permanen di bagian paling atas layar (tak dapat ditutup) agar tombol pindai tetap terlihat di atas lipatan ponsel `390×844`. Disclaimer baku lengkap (FR-OUT-03) tercetak utuh secara permanen di bagian kaki halaman.
2. **Area Masukan & Petunjuk Foto:** Pilihan sumber menggunakan `st.segmented_control` bawaan (`Unggah Foto`, `Kamera`, `Contoh Label`), dilengkapi 3 petunjuk konkret singkat (*cahaya merata*, *tegak lurus 10–15 cm*, *hindari pantulan plastik*) dan pilihan `st.pills` untuk **Profil Alergen**.
3. ** Tata Letak Hasil Responsif:**
   - **Ponsel (`< 900px`):** Satu kolom berurutan (Peringatan Kualitas bila buruk → Pita Status → Citra Tersorot + tombol Perbesar → Daftar Bukti Baris → Teks OCR & Detail Teknis dalam `expander` → Unduh JSON).
   - **Desktop (`≥ 900px`):** Dua kolom asimetris (`44%` kiri: Citra Tersorot + legenda ikon + tombol dialog Perbesar; `56%` kanan: Pita Status 9 Kategori + Daftar Bukti Baris + Teks OCR).
4. **Aturan Copywriting & Microcopy:**
   - **Terdeteksi:** *"Tertulis di label"* (atau *"Tertulis pada keterangan jejak/fasilitas"* untuk `MAY_CONTAIN`).
   - **Perlu dicek:** *"Mirip, mohon cek sendiri pada label asli"* (tidak pernah disembunyikan di dalam `expander`).
   - **Tidak ditemukan:** *"Tidak ada istilah ini pada teks yang terbaca. Ini bukan jaminan."*
   - **Kosong:** *"Foto bagian komposisi dan keterangan alergen, usahakan tanpa pantulan cahaya."*
   - **Kata terlarang mutlak di string UI:** `"aman"`, `"keamanan"`, `"bebas alergen"`, `"tidak mengandung alergen"` (kecuali di dalam kutipan resmi FR-OUT-03 / S1 dan kutipan label `FREE_FROM`).

## 5. Daftar Selektor CSS & Kompromi Streamlit (`streamlit==1.67.0`)
Seluruh tema dasar diatur secara resmi lewat `.streamlit/config.toml` (`[theme]`, `[[theme.fontFaces]]`, `server.enableStaticServing = true`, `server.maxUploadSize = 15`, `client.toolbarMode = "minimal"`). Selektor CSS tambahan dibatasi seminimal mungkin:
1. `.st-key-<nama>` (`st-key-lc_results_split`, dll.): **Stabil/resmi** (dihasilkan dari parameter `key=` pada `st.container` di Streamlit 1.67). Dipakai untuk membalik urutan kolom flexbox pada layar `< 900px` agar di ponsel Pita Status tampil sebelum Citra Tersorot sementara di desktop Citra Tersorot berada di kolom kiri.
2. `.stButton > button`, `.stDownloadButton > button`: **Semi-internal Streamlit** (stabil lintas 1.x). Dipakai hanya untuk menjamin tinggi sentuh minimum `min-height: 48px` dan cincin `:focus-visible` `2px solid #2B3A67`.
3. `[data-testid="stHeader"]`: **Atribut testid internal Streamlit** (dicatat sebagai kompromi). Dipakai hanya untuk menyamakan warna latar bilah atas dengan kertas `#F7F4EE` agar tidak memunculkan pita putih murni. Jika atribut ini berubah di versi mayor mendatang, aplikasi hanya kembali ke warna header standar tanpa merusak fungsi atau keterbacaan.
