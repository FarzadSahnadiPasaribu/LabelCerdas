# Laporan Verifikasi Kontras WCAG 2.1 (`docs/ui/contrast.md`)

Dihasilkan secara otomatis menggunakan rumus luminansi relatif WCAG 2.1 (`app/ui/theme.py`).
Ambang minimum: **>= 4,5:1** untuk teks normal (WCAG 1.4.3 AA) dan **>= 3,0:1** untuk batas/ikon komponen UI (WCAG 1.4.11).

## 1. Halaman Pembuka / Landing Page (`/`, `LANDING_TOKENS`)

| Pasangan Elemen | Depan | Latar | Rasio Terukur | Syarat | Status |
|---|---|---|---:|---:|---|
| Tinta utama pada kertas (#F1F3EE) | `#13201B` | `#F1F3EE` | **15.03:1** | >= 4.5:1 | LULUS |
| Tinta utama pada kertas-2 (#E6EAE2) | `#13201B` | `#E6EAE2` | **13.78:1** | >= 4.5:1 | LULUS |
| Tinta utama pada lembar label (#FCFCF9) | `#13201B` | `#FCFCF9` | **16.34:1** | >= 4.5:1 | LULUS |
| Tinta sekunder pada kertas (#F1F3EE) | `#44514B` | `#F1F3EE` | **7.45:1** | >= 4.5:1 | LULUS |
| Tinta sekunder pada kertas-2 (#E6EAE2) | `#44514B` | `#E6EAE2` | **6.83:1** | >= 4.5:1 | LULUS |
| Tinta sekunder pada lembar label (#FCFCF9) | `#44514B` | `#FCFCF9` | **8.09:1** | >= 4.5:1 | LULUS |
| Aksen kobalt pada kertas (#F1F3EE) | `#2340C7` | `#F1F3EE` | **7.15:1** | >= 4.5:1 | LULUS |
| Aksen kobalt pada kertas-2 (#E6EAE2) | `#2340C7` | `#E6EAE2` | **6.55:1** | >= 4.5:1 | LULUS |
| Teks lembar pada tombol kobalt (#2340C7) | `#FCFCF9` | `#2340C7` | **7.77:1** | >= 4.5:1 | LULUS |
| Teks kertas pada pita gelap Batasan (#0E1B4D) | `#F1F3EE` | `#0E1B4D` | **14.65:1** | >= 4.5:1 | LULUS |
| Teks butir daftar pada pita gelap (#0E1B4D) | `#C9D2EA` | `#0E1B4D` | **10.83:1** | >= 4.5:1 | LULUS |
| Teks kertas pada footer tinta (#13201B) | `#F1F3EE` | `#13201B` | **15.03:1** | >= 4.5:1 | LULUS |
| Teks rujukan pada footer tinta (#13201B) | `#C4CEC8` | `#13201B` | **10.41:1** | >= 4.5:1 | LULUS |
| Status Terdeteksi pada kertas | `#B3261A` | `#F1F3EE` | **5.86:1** | >= 4.5:1 | LULUS |
| Tinta pada penanda stabilo Terdeteksi (#FFD3C8) | `#13201B` | `#FFD3C8` | **12.32:1** | >= 4.5:1 | LULUS |
| Status Perlu dicek pada kertas | `#7A4F00` | `#F1F3EE` | **6.38:1** | >= 4.5:1 | LULUS |
| Tinta pada penanda stabilo Perlu dicek (#FFE27A) | `#13201B` | `#FFE27A` | **13.13:1** | >= 4.5:1 | LULUS |
| Kontur ikon berlian Perlu dicek pada kertas (UI) | `#7A4F00` | `#F1F3EE` | **6.38:1** | >= 3.0:1 | LULUS |
| Status Tidak ditemukan pada kertas | `#55605A` | `#F1F3EE` | **5.86:1** | >= 4.5:1 | LULUS |
| Status Tidak ditemukan pada kertas-2 | `#55605A` | `#E6EAE2` | **5.37:1** | >= 4.5:1 | LULUS |
| Batas kontrol UI pada kertas (WCAG 1.4.11) | `#6E7A73` | `#F1F3EE` | **4.00:1** | >= 3.0:1 | LULUS |
| Batas kontrol UI pada kertas-2 (WCAG 1.4.11) | `#6E7A73` | `#E6EAE2` | **3.67:1** | >= 3.0:1 | LULUS |

## 2. Halaman Pemindai (`/pindai`, `LIGHT_TOKENS` & `DARK_TOKENS`)

| Pasangan Elemen | Depan | Latar | Rasio Terukur | Syarat | Status |
|---|---|---|---:|---:|---|
| Tinta utama pada kertas hangat | `#1F2430` | `#F7F4EE` | **14.14:1** | >= 4.5:1 | LULUS |
| Tinta utama pada permukaan panel | `#1F2430` | `#FBF9F5` | **14.76:1** | >= 4.5:1 | LULUS |
| Teks sekunder pada kertas hangat | `#4A5160` | `#F7F4EE` | **7.25:1** | >= 4.5:1 | LULUS |
| Teks sekunder pada permukaan panel | `#4A5160` | `#FBF9F5` | **7.57:1** | >= 4.5:1 | LULUS |
| Aksen biru tinta pada kertas | `#2B3A67` | `#F7F4EE` | **10.05:1** | >= 4.5:1 | LULUS |
| Teks tombol utama pada aksen biru tinta | `#FBF9F5` | `#2B3A67` | **10.49:1** | >= 4.5:1 | LULUS |
| Ikon & label Terdeteksi pada kertas | `#B3361E` | `#F7F4EE` | **5.52:1** | >= 4.5:1 | LULUS |
| Ikon & label Terdeteksi pada permukaan | `#B3361E` | `#FBF9F5` | **5.77:1** | >= 4.5:1 | LULUS |
| Teks lencana Terdeteksi pada latar lembut | `#9E2B16` | `#F9EAE6` | **6.38:1** | >= 4.5:1 | LULUS |
| Ikon & garis Perlu dicek pada kertas | `#7D5006` | `#F7F4EE` | **6.33:1** | >= 4.5:1 | LULUS |
| Ikon & garis Perlu dicek pada permukaan | `#7D5006` | `#FBF9F5` | **6.61:1** | >= 4.5:1 | LULUS |
| Tinta utama pada lencana oker (#E9B949) | `#1F2430` | `#E9B949` | **8.50:1** | >= 4.5:1 | LULUS |
| Teks peringatan kualitas pada latar peringatan | `#5E3B02` | `#FBF2DC` | **8.96:1** | >= 4.5:1 | LULUS |
| Ikon & teks Tidak ditemukan pada kertas | `#545B68` | `#F7F4EE` | **6.22:1** | >= 4.5:1 | LULUS |
| Ikon & teks Tidak ditemukan pada permukaan | `#545B68` | `#FBF9F5` | **6.50:1** | >= 4.5:1 | LULUS |
| Batas kontrol UI pada kertas (WCAG 1.4.11) | `#888276` | `#F7F4EE` | **3.48:1** | >= 3.0:1 | LULUS |
| Cincin fokus keyboard pada kertas | `#2B3A67` | `#F7F4EE` | **10.05:1** | >= 3.0:1 | LULUS |
| Mode gelap opsional: teks utama pada latar | `#EAE5DC` | `#1C2026` | **13.04:1** | >= 4.5:1 | LULUS |
| Mode gelap opsional: teks sekunder pada latar | `#B4B9C4` | `#1C2026` | **8.32:1** | >= 4.5:1 | LULUS |
| Mode gelap opsional: Terdeteksi pada permukaan | `#F0826C` | `#242932` | **5.64:1** | >= 4.5:1 | LULUS |
| Mode gelap opsional: Perlu dicek pada permukaan | `#ECC05F` | `#242932` | **8.53:1** | >= 4.5:1 | LULUS |
| Mode gelap opsional: Tidak ditemukan pada permukaan | `#ABB2BF` | `#242932` | **6.85:1** | >= 4.5:1 | LULUS |
