# Design Brief Landing Page — LabelCerdas (`docs/DESIGN_LANDING.md`)

## 1. Tujuan, Pengguna, dan Nada Komunikasi
Halaman pembuka (`/` — Beranda) menyambut tiga kelompok pembaca dengan kebutuhan berbeda sebelum mereka masuk ke alat pemindai (`/pindai`):
1. **Orang tua anak beralergi** yang butuh memahami dengan cepat apa yang dicari alat ini dan kapan hasil **tidak boleh** dipercaya begitu saja.
2. **Lansia** yang membutuhkan huruf besar (isi 17 px), kontras tinggi (≥ 5,3:1 pada semua teks), dan pembeda status berbasis bentuk geometris, bukan warna semata.
3. **Mahasiswa & dosen penilai** yang memeriksa kejujuran ilmiah (status prototipe penelitian UNIMED yang evaluasinya belum dipublikasikan, tahapan teknis OCR + *fuzzy matching*, serta acuan Peraturan BPOM No. 31/2018 jo. No. 20/2021).

**Satu Arah Desain — *"Precision Packaging Spec Sheet"*:**
Terasa seperti lembar spesifikasi label pangan olahan modern yang dicetak tajam di atas kertas teknis sejuk (`#F1F3EE`) menggunakan huruf judul dipadatkan (*condensed grotesk*, **Archivo** variabel `wdth 68%`, bobot `800`), tinta pekat `#13201B`, garis struktur atas `2px`, dan satu aksen kobalt `#2340C7`. Tidak ada kartu seragam, tidak ada *eyebrow* berhuruf kapital semua, tidak ada panah dekoratif di tombol, tidak ada *hero metric* palsu, dan tidak ada klaim akurasi karangan.

---

## 2. Token Desain & Alasan Keselamatan Pangan

### 2.1 Palet Warna (Terverifikasi WCAG 2.1 — lihat `docs/ui/contrast.md`)
| Token | Hex | Rasio Kontras Terukur | Peran & Alasan untuk Alat Pangan |
|---|---|---|---|
| `--lp-paper` | `#F1F3EE` | Latar utama | Kertas sejuk netral tanpa silau putih murni `#FFFFFF` saat dibaca lama |
| `--lp-paper-2` | `#E6EAE2` | Seksi bergantian | Memisahkan bagian *Alergen* & *Ajakan Akhir* tanpa membungkus konten dalam kotak kartu |
| `--lp-sheet` | `#FCFCF9` | Lembar label contoh | Membedakan tiruan fisik label kemasan dari latar penjelasan |
| `--lp-ink` | `#13201B` | **15,03:1** pada kertas | Tinta utama sangat tajam bagi pembaca berlansia |
| `--lp-ink-2` | `#44514B` | **7,45:1** pada kertas / **6,83:1** pada kertas-2 | Teks penjelas tetap jauh melampaui batas WCAG AA (4,5:1) |
| `--lp-rule` | `#C5CDC2` | Garis pemisah | Garis struktur tabel/baris tanpa membuat halaman gaduh |
| `--lp-border-ui` | `#6E7A73` | **4,00:1** pada kertas / **3,67:1** pada kertas-2 | Batas kontrol interaktif memenuhi WCAG 1.4.11 (≥ 3,0:1) |
| `--lp-cobalt` | `#2340C7` | **7,15:1** pada kertas; teks `#FCFCF9` **7,77:1** | Aksen merek kobalt non-semantik (tidak pernah bertabrakan dengan merah/kuning/hijau status) |
| `--lp-dark-band` | `#0E1B4D` | Teks `#F1F3EE` **14,65:1** | Pita kontras tinggi tunggal khusus seksi **Batasan** agar peringatan keterbatasan tidak terlewat |
| `--lp-det-fg` / `--lp-det-bg` | `#B3261A` / `#FFD3C8` | `#B3261A` pada kertas **5,86:1**; tinta pada `#FFD3C8` **12,32:1** | Penanda **Terdeteksi** (garis bawah solid `2px`, ikon kotak penuh) |
| `--lp-rev-fg` / `--lp-rev-bg` | `#7A4F00` / `#FFE27A` | `#7A4F00` pada kertas **6,38:1**; tinta pada `#FFE27A` **13,13:1** | Penanda **Perlu dicek** (garis bawah **putus-putus** `2px`, ikon berlian `#FFD23F` berkontur `#7A4F00` 6,38:1) |
| `--lp-nf-fg` | `#55605A` | **5,86:1** pada kertas / **5,37:1** pada kertas-2 | Penanda **Tidak ditemukan** netral abu-batu (bukan hijau, ikon lingkaran dengan `"i"`) |

### 2.2 Tipografi (Host-Sendiri SIL OFL 1.1 di `app/static/fonts/` & `static/fonts/`)
- **Judul & Isi — `Archivo` Variabel (`wdth` 62–125, `wght` 100–900):**
  - Judul (`h1`, `h2`, `h3`, nomor langkah, nama baris hero): `font-variation-settings: "wdth" 68, "wght" 800`, `font-stretch: 68%`, `font-weight: 800`, `letter-spacing: -0.02em`, `line-height: 0.94–1.0`. Memberi karakter cetakan kemasan pangan asli yang padat dan lugas tanpa perlu dekorasi tambahan.
  - Teks isi & navigasi: `font-variation-settings: "wdth" 100, "wght" 400`, ukuran dasar **`17px`**, `line-height: 1.55`.
- **Potongan Teks OCR — `IBM Plex Mono` (`400`, `500`):**
  - Dipakai **hanya** untuk cuplikan pembacaan OCR nyata/contoh (`su5u bubuk`, `komposisi: ...`) agar pembaca dapat melihat salah baca karakter (`5` vs `s`) dengan jelas. Tidak pernah dipakai sebagai label dekoratif.
- **Disiplin Anti-Slop Tipografi:** Tanpa *eyebrow* di atas judul, tanpa `text-transform: uppercase` pada label, tanpa satu kata diwarnai aksen di tengah judul, tanpa tanda panah `→` di dalam tombol.

### 2.3 Tata Letak, Spasi, Radius, dan Gerak
- **Wadah:** `max-width: 1280px`, `padding-inline: clamp(20px, 5vw, 64px)`, rata kiri.
- **Grid Asimetris:** Di desktop (`1440px`), seksi konten memakai proporsi kolom kiri judul `5fr` : kolom kanan isi `7fr` yang dipisahkan jarak dan garis atas `2px solid #13201B` pada daftar/tabel. Di ponsel (`390px`), seluruh kolom runtuh menjadi 1 kolom rata kiri yang lega.
- **Radius:** `6px` pada tombol utama (`min-height: 52px`), `4px` pada lembar label contoh (`#FCFCF9` berbingkai `1px solid #C5CDC2`), `0px` pada baris tabel dan akordeon.
- **Gerak Tunggal:** Hanya peragaan pemindaian di *Hero* (`transform: translateY`, `transform: scaleX`, dan `opacity`), aktif **hanya** di dalam `@media (prefers-reduced-motion: no-preference)`. Kondisi bawaan CSS tanpa kueri media tersebut menampilkan seluruh sorotan dan baris hasil secara penuh. Tombol utama naik `translateY(-1px)` saat *hover*.

---

## 3. Aturan Tiga Status & Kata Terlarang

### 3.1 Redundansi Tiga Status (Tanpa Bergantung Warna)
1. **Terdeteksi:** Ikon **kotak penuh** (`#B3261A`), penanda teks bergaris bawah **solid** `2px`, urutan tampil pertama.
2. **Perlu dicek:** Ikon **berlian** (`#FFD23F` dengan kontur tegas `#7A4F00`), penanda teks bergaris bawah **putus-putus** `2px`, urutan tampil kedua.
3. **Tidak ditemukan:** Ikon **lingkaran bergaris dengan huruf `"i"`** (`#55605A`), tanpa latar hijau/centang/perisai, urutan tampil terakhir dengan kalimat wajib *"Ini bukan jaminan."*

### 3.2 Daftar Kata & Frasa Terlarang (Pencocokan Batas Kata)
Di seluruh teks UI (`landing.html`, `pindai.py`, `components.py`):
- Kata utuh (regex batas kata, tidak peka huruf besar/kecil): `\b(aman|keamanan)\b`
- Frasa kesimpulan sistem: `\bbebas\s+alergen\b`, `\btidak\s+mengandung\s+alergen\b`
- **Pengecualian tunggal:** Teks disclaimer baku FR-OUT-03 (*"bukan jaminan produk bebas alergen"*) dan pesan baku S1, serta kutipan label berjenis `FREE_FROM`.

---

## 4. Wireframe ASCII Tiap Bagian (Lebar `1440px` vs `390px`)

### Bagian 0–2: Strip Atas, Header, dan Hero
```text
[Desktop 1440px]
+----------------------------------------------------------------------------------+
| Strip Atas: LabelCerdas adalah alat bantu penapis awal, bukan jaminan...         |
+----------------------------------------------------------------------------------+
| [Logo LabelCerdas]     Apa itu · Alergen · Cara kerja · Batasan · Tanya jawab [CTA]|
+----------------------------------------------------------------------------------+
| H1: Baca label.                     |  +--------------------------------------+  |
|     Kenali alergennya.              |  | Wafer krim vanila, 120 g (fiktif)    |  |
|                                     |  | Komposisi: [tepung terigu], gula,    |  |
| Paragraf penjelas singkat...        |  | [su5u bubuk //pantulan//], [lesitin  |  |
|                                     |  | kedelai]... memproses [telur].       |  |
| [ Coba pindai label ]  Apa itu...   |  +================ garis pindai ========+  |
| Prototipe penelitian mahasiswa...   |  | [■] Gluten — Terdeteksi              |  |
|                                     |  | [■] Kedelai — Terdeteksi             |  |
|                                     |  | [■] Telur — Terdeteksi               |  |
|                                     |  | [◆] Susu — Perlu dicek (0,88)        |  |
|                                     |  | [ⓘ] Lima kelompok lain — Tdk ditemuk.|  |
|                                     |  | Peragaan fiktif · [Ulangi pemindaian]|  |
+----------------------------------------------------------------------------------+

[Mobile 390px]
+----------------------------------+
| Strip Atas (2 baris ringkas)     |
+----------------------------------+
| [Logo LabelCerdas]  [Buka aplik.]|
| Apa itu · Alergen · Cara kerja...|
+----------------------------------+
| H1: Baca label.                  |
|     Kenali alergennya.           |
| Paragraf penjelas...             |
| [     Coba pindai label     ]    |
| Apa itu alergen pangan           |
| +------------------------------+ |
| | Lembar Wafer krim vanila...  | |
| +------------------------------+ |
| [■] Gluten · Terdeteksi          |
| [■] Kedelai · Terdeteksi         |
| [■] Telur · Terdeteksi           |
| [◆] Susu · Perlu dicek           |
| [ⓘ] Lima kelompok lain           |
| [Ulangi pemindaian]              |
+----------------------------------+
```

### Bagian 3–5: Apa itu LabelCerdas, Alergen (Kertas-2), dan Cara Kerja (6 Langkah)
```text
[Desktop 1440px]                                    [Mobile 390px]
+------------------------------------------------+  +------------------------+
| H2: LabelCerdas membaca.  | Paragraf pengantar |  | H2: LabelCerdas...     |
|     Anda yang memutuskan. | ================== |  | Paragraf pengantar     |
|                           | Tahan salah baca   |  | ====================== |
|                           | ------------------ |  | Tahan salah baca       |
|                           | Ragu = diperiksa   |  | Ragu = diperiksa       |
|                           | ------------------ |  | Mengikuti aturan ID    |
|                           | Mengikuti aturan ID|  +------------------------+
+------------------------------------------------+  | (Kertas-2) H2: Alergen |
| (Latar Kertas-2 #E6EAE2)                       |  | P1, P2, P3             |
| H2: Apa itu alergen?      | P1, P2, P3         |  | H3: 9 Kelompok BPOM    |
| H3: Kelompok alergen      | Tabel 2 kolom (9)  |  | Baris ditumpuk rapi    |
| H3: Cara label menyatakan | 4 lembar kecil 2x2 |  | 4 lembar kecil 1 kolom |
+------------------------------------------------+  +------------------------+
| H2: Dari foto ke penanda, enam langkah.        |  | H2: Enam langkah       |
| 1 | Foto label            | [Lembar pantulan]  |  | 1 Foto label + lembar  |
| 2 | Rapikan citra         | [4° -> 0°]         |  | 2 Rapikan + lembar     |
| 3 | Baca teks             | [`su5u bubuk` 0,71]|  | ... sampai 6           |
| 4..6 berurutan dengan garis atas tipis         |  +------------------------+
+------------------------------------------------+
```

### Bagian 6–9: Tiga Status, Batasan (Pita Gelap `#0E1B4D`), Tanya Jawab, CTA Akhir & Footer
```text
[Desktop 1440px]                                    [Mobile 390px]
+------------------------------------------------+  +------------------------+
| H2: Tiga status. Satu aturan...                |  | H2: Tiga status...     |
| ========solid========  ====dashed====  ==solid=|  | === [■] Terdeteksi     |
| [■ 40px] Terdeteksi    [◆ 40px] Cek    [ⓘ] Tdk |  | - - [◆] Perlu dicek    |
+------------------------------------------------+  | === [ⓘ] Tidak ditemukan|
| (Pita Gelap #0E1B4D — lebar penuh 100%)        |  +------------------------+
| H2 besar: Alat bantu, bukan jaminan.           |  | (Pita Gelap #0E1B4D)   |
| Kol 1: Yang tidak bisa  | Kol 2: Agar lebih baik| | H2: Alat bantu...      |
+------------------------------------------------+  | Daftar 1 lalu Daftar 2 |
| H2: Tanya jawab         | 6 <details> (+ -> x) |  +------------------------+
+------------------------------------------------+  | 6 <details> akordeon   |
| (Kertas-2) H2: Pindai label pertama · [CTA]    |  | CTA Akhir + Footer     |
+------------------------------------------------+  | Disclaimer FR-OUT-03   |
| (Footer #13201B) Identitas + FR-OUT-03 + BPOM  |  +------------------------+
+------------------------------------------------+
```

---

## 5. Selektor Streamlit yang Dipakai & Diisolasi pada Beranda

Versi `streamlit==1.67.0` dipin pada `pyproject.toml` dan `uv.lock`. Semua aturan pelebaran kontainer di `landing.css` dikunci dengan `:has(#lc-landing-root)` sehingga **tidak menyentuh** halaman `/pindai`:
1. `.stApp:has(#lc-landing-root)` — menyetel warna latar `#F1F3EE` dan menghapus *overflow* horizontal.
2. `.stApp:has(#lc-landing-root) [data-testid="stHeader"]`, `.stApp:has(#lc-landing-root) [data-testid="stToolbar"]` — menyembunyikan bilah atas kosong Streamlit di atas strip disclaimer beranda.
3. `.stApp:has(#lc-landing-root) [data-testid="stMainBlockContainer"]` — menolkan `padding` dan `max-width` bawaan Streamlit agar strip atas, seksi `paper-2`, pita gelap `#0E1B4D`, dan `footer` merentang penuh dari tepi ke tepi layar, sementara setiap seksi di dalam `#lc-landing-root` mengatur lebar maksimumnya sendiri (`1280px` dengan *gutter* `clamp(20px, 5vw, 64px)`).
4. `.stApp:has(#lc-landing-root) .stHtml` — menghapus celah vertikal ekstra di sekitar blok HTML beranda.
