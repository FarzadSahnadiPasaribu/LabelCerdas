# Laporan Verifikasi Kontras WCAG 2.1 (docs/ui/contrast.md)

Dihasilkan secara otomatis menggunakan rumus luminansi relatif WCAG 2.1 (pp/ui/theme.py).
Ambang minimum: **>= 4,5:1** untuk teks normal (WCAG 1.4.3 AA) dan **>= 3,0:1** untuk batas/ikon/fokus komponen UI (WCAG 1.4.11).

## 1. Halaman Pembuka / Landing Page (/, termasuk keadaan hover, fokus, pilih, & redup)

| Pasangan Elemen | Depan | Latar | Rasio Terukur | Syarat | Status |
|---|---|---|---:|---:|---|
| Tinta utama pada kertas (#F1F3EE) | #13201B | #F1F3EE | **15.03:1** | >= 4.5:1 | LULUS |
| Tinta utama pada kertas-2 (#E6EAE2) | #13201B | #E6EAE2 | **13.78:1** | >= 4.5:1 | LULUS |
| Tinta utama pada lembar label (#FCFCF9) | #13201B | #FCFCF9 | **16.34:1** | >= 4.5:1 | LULUS |
| Tinta sekunder pada kertas (#F1F3EE) | #44514B | #F1F3EE | **7.45:1** | >= 4.5:1 | LULUS |
| Tinta sekunder pada kertas-2 (#E6EAE2) | #44514B | #E6EAE2 | **6.83:1** | >= 4.5:1 | LULUS |
| Tinta sekunder pada lembar label (#FCFCF9) | #44514B | #FCFCF9 | **8.09:1** | >= 4.5:1 | LULUS |
| Teks redup Alergen saya (tidak terpilih) pada kertas | #4E5B55 | #F1F3EE | **6.37:1** | >= 4.5:1 | LULUS |
| Teks redup Alergen saya (tidak terpilih) pada kertas-2 | #4E5B55 | #E6EAE2 | **5.84:1** | >= 4.5:1 | LULUS |
| Tinta utama pada latar hover/pilih kobalt muda (#E4E9FB) | #13201B | #E4E9FB | **13.88:1** | >= 4.5:1 | LULUS |
| Aksen kobalt pada latar hover/pilih (#E4E9FB) | #2340C7 | #E4E9FB | **6.60:1** | >= 4.5:1 | LULUS |
| Aksen kobalt pada kertas (#F1F3EE) | #2340C7 | #F1F3EE | **7.15:1** | >= 4.5:1 | LULUS |
| Aksen kobalt pada kertas-2 (#E6EAE2) | #2340C7 | #E6EAE2 | **6.55:1** | >= 4.5:1 | LULUS |
| Teks lembar pada tombol kobalt (#2340C7) | #FCFCF9 | #2340C7 | **7.77:1** | >= 4.5:1 | LULUS |
| Teks lembar pada tombol kobalt hover (#1A319E) | #FCFCF9 | #1A319E | **10.33:1** | >= 4.5:1 | LULUS |
| Cincin fokus kobalt pada kertas (WCAG 1.4.11) | #2340C7 | #F1F3EE | **7.15:1** | >= 3.0:1 | LULUS |
| Teks kertas pada pita gelap Batasan (#0E1B4D) | #F1F3EE | #0E1B4D | **14.65:1** | >= 4.5:1 | LULUS |
| Teks butir daftar pada pita gelap (#0E1B4D) | #C9D2EA | #0E1B4D | **10.83:1** | >= 4.5:1 | LULUS |
| Teks kertas pada footer tinta (#13201B) | #F1F3EE | #13201B | **15.03:1** | >= 4.5:1 | LULUS |
| Teks rujukan pada footer tinta (#13201B) | #C4CEC8 | #13201B | **10.41:1** | >= 4.5:1 | LULUS |
| Status Terdeteksi pada kertas | #B3261A | #F1F3EE | **5.86:1** | >= 4.5:1 | LULUS |
| Tinta pada penanda stabilo Terdeteksi (#FFD3C8) | #13201B | #FFD3C8 | **12.32:1** | >= 4.5:1 | LULUS |
| Status Perlu dicek pada kertas | #7A4F00 | #F1F3EE | **6.38:1** | >= 4.5:1 | LULUS |
| Tinta pada penanda stabilo Perlu dicek (#FFE27A) | #13201B | #FFE27A | **13.13:1** | >= 4.5:1 | LULUS |
| Status Tidak ditemukan pada kertas | #55605A | #F1F3EE | **5.86:1** | >= 4.5:1 | LULUS |
| Status Tidak ditemukan pada kertas-2 | #55605A | #E6EAE2 | **5.37:1** | >= 4.5:1 | LULUS |
| Batas kontrol UI pada kertas (WCAG 1.4.11) | #6E7A73 | #F1F3EE | **4.00:1** | >= 3.0:1 | LULUS |
| Batas kontrol UI pada kertas-2 (WCAG 1.4.11) | #6E7A73 | #E6EAE2 | **3.67:1** | >= 3.0:1 | LULUS |

## 2. Halaman Pemindai (/pindai, LIGHT_TOKENS & DARK_TOKENS, selaras token landing)

| Pasangan Elemen | Depan | Latar | Rasio Terukur | Syarat | Status |
|---|---|---|---:|---:|---|
| Tinta utama pada kertas (#F1F3EE) | #13201B | #F1F3EE | **15.03:1** | >= 4.5:1 | LULUS |
| Tinta utama pada kertas sekunder (#E6EAE2) | #13201B | #E6EAE2 | **13.78:1** | >= 4.5:1 | LULUS |
| Tinta utama pada lembaran label (#FCFCF9) | #13201B | #FCFCF9 | **16.34:1** | >= 4.5:1 | LULUS |
| Teks sekunder pada kertas | #44514B | #F1F3EE | **7.45:1** | >= 4.5:1 | LULUS |
| Teks sekunder pada kertas sekunder | #44514B | #E6EAE2 | **6.83:1** | >= 4.5:1 | LULUS |
| Teks sekunder pada lembaran label | #44514B | #FCFCF9 | **8.09:1** | >= 4.5:1 | LULUS |
| Teks redup ('Alergen saya' tidak terpilih) pada kertas | #4E5B55 | #F1F3EE | **6.37:1** | >= 4.5:1 | LULUS |
| Teks redup ('Alergen saya' tidak terpilih) pada kertas sekunder | #4E5B55 | #E6EAE2 | **5.84:1** | >= 4.5:1 | LULUS |
| Aksen kobalt pada kertas | #2340C7 | #F1F3EE | **7.15:1** | >= 4.5:1 | LULUS |
| Aksen kobalt pada latar sorot (#E4E9FB) | #2340C7 | #E4E9FB | **6.60:1** | >= 4.5:1 | LULUS |
| Tinta utama pada latar sorot (#E4E9FB) | #13201B | #E4E9FB | **13.88:1** | >= 4.5:1 | LULUS |
| Teks tombol utama pada aksen kobalt | #FCFCF9 | #2340C7 | **7.77:1** | >= 4.5:1 | LULUS |
| Teks tombol utama saat hover (#1A319E) | #FCFCF9 | #1A319E | **10.33:1** | >= 4.5:1 | LULUS |
| Ikon & label Terdeteksi pada kertas | #B3261A | #F1F3EE | **5.86:1** | >= 4.5:1 | LULUS |
| Ikon & label Terdeteksi pada lembaran | #B3261A | #FCFCF9 | **6.37:1** | >= 4.5:1 | LULUS |
| Teks lencana Terdeteksi pada latar lembut | #8F1D14 | #FFD3C8 | **6.54:1** | >= 4.5:1 | LULUS |
| Ikon & garis Perlu dicek pada kertas | #7A4F00 | #F1F3EE | **6.38:1** | >= 4.5:1 | LULUS |
| Ikon & garis Perlu dicek pada lembaran | #7A4F00 | #FCFCF9 | **6.94:1** | >= 4.5:1 | LULUS |
| Tinta utama pada lencana kuning (#FFE27A) | #13201B | #FFE27A | **13.13:1** | >= 4.5:1 | LULUS |
| Teks peringatan kualitas pada latar peringatan | #4F3300 | #FFF3C4 | **10.45:1** | >= 4.5:1 | LULUS |
| Ikon & teks Tidak ditemukan pada kertas | #55605A | #F1F3EE | **5.86:1** | >= 4.5:1 | LULUS |
| Ikon & teks Tidak ditemukan pada lembaran | #55605A | #FCFCF9 | **6.37:1** | >= 4.5:1 | LULUS |
| Batas kontrol UI pada kertas (WCAG 1.4.11) | #6E7A73 | #F1F3EE | **4.00:1** | >= 3.0:1 | LULUS |
| Batas kontrol UI pada kertas sekunder | #6E7A73 | #E6EAE2 | **3.67:1** | >= 3.0:1 | LULUS |
| Cincin fokus keyboard kobalt pada kertas | #2340C7 | #F1F3EE | **7.15:1** | >= 3.0:1 | LULUS |
| Mode gelap cadangan: teks utama pada latar | #EBF0EC | #161E1B | **14.74:1** | >= 4.5:1 | LULUS |
| Mode gelap cadangan: teks sekunder pada latar | #B6C2BA | #161E1B | **9.24:1** | >= 4.5:1 | LULUS |
| Mode gelap cadangan: Terdeteksi pada permukaan | #FF9385 | #1F2925 | **6.96:1** | >= 4.5:1 | LULUS |
| Mode gelap cadangan: Perlu dicek pada permukaan | #FFD466 | #1F2925 | **10.60:1** | >= 4.5:1 | LULUS |
| Mode gelap cadangan: Tidak ditemukan pada permukaan | #AEBBB4 | #1F2925 | **7.54:1** | >= 4.5:1 | LULUS |
