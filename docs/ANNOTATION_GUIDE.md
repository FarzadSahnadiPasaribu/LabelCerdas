# Panduan Anotasi Dataset — LabelCerdas (PRD §8.4)

Dokumen ini menjadi acuan baku tim saat membuat anotasi *ground truth* (`data/annotations/*.json`) agar evaluasi CER/WER dan Precision/Recall/F1 sahih dan dapat direproduksi.

## 1. Skema Berkas JSON
Setiap citra memiliki satu berkas `<image_id>.json` dengan struktur (divalidasi lewat `labelcerdas data validate`):
```json
{
  "image_id": "loc_0001",
  "product_id": "prod_0001",
  "source": "local",
  "source_ref": null,
  "license": "own",
  "packaging": "flexible",
  "language": ["id"],
  "conditions": ["glare", "small_text"],
  "roi_text_gt": "Komposisi: tepung terigu, gula, susu bubuk. Dapat mengandung kacang tanah.",
  "allergens_gt": {
    "gluten": "contains",
    "susu": "contains",
    "kacang_tanah": "may_contain"
  },
  "split": "dev",
  "annotator": "INISIAL",
  "notes": ""
}
```
- **Aturan `product_id` (WAJIB, PRD A5):** beberapa foto dari produk/kemasan yang sama (mis. sudut atau pencahayaan berbeda) **harus** memakai `product_id` yang sama agar pembagian `val`/`test` tidak bocor.
- **Privasi & etika (§8.5):** foto lokal tidak boleh menampilkan wajah/orang.

## 2. Aturan Transkripsi ROI (`roi_text_gt`)
1. Transkripsikan **hanya bagian komposisi/daftar bahan dan pernyataan alergen** yang benar-benar terlihat di foto (jangan menambahkan bahan dari ingatan jika terpotong).
2. Tulis huruf dan angka **apa adanya** sesuai cetakan label (tanda baca, kode `INS 223` / `E223`, persen).
3. Gabungkan beberapa baris menjadi satu string dipisah satu spasi; kata terpotong tanda hubung di akhir baris (`ter-\nigu`) ditulis menyambung (`terigu`).
4. Jika label memiliki versi dua bahasa (ID & EN) yang terlihat, transkripsikan keduanya secara berurutan.
5. Jika teks terpotong atau tidak terbaca sama sekali karena *glare*, tandai kondisi `cropped` / `glare` pada `conditions`.

### Catatan Pra-Isi OCR (PRD A8)
Untuk menghemat waktu, anotator diperbolehkan melakukan pra-isi `roi_text_gt` dari keluaran OCR lalu mengoreksinya secara manual baris demi baris terhadap foto asli. **Wajib** dicatat di laporan penelitian bahwa metode pra-isi ini berpotensi menimbulkan *anchoring bias* (bias penjangkaran) terhadap keluaran OCR.

## 3. Aturan Pelabelan Alergen (`allergens_gt`)
Gunakan hanya 9 kunci kategori baku dari `data/lexicon/allergens.yaml`:
`susu`, `telur`, `ikan`, `krustasea`, `kacang_tanah`, `kacang_pohon`, `kedelai`, `gluten`, `sulfit`.

- **`contains`**: bahan atau turunannya tertulis eksplisit di komposisi atau pernyataan `"Mengandung ..."` / `"Contains ..."`.
- **`may_contain`**: tertulis pada pernyataan jejak atau fasilitas bersama (`"Dapat mengandung ..."`, `"Diproduksi di fasilitas yang juga mengolah ..."`, `"May contain traces of ..."`).
- **Negasi (`"Bebas gluten"`, `"Tidak mengandung susu"`):** **jangan** dimasukkan ke `allergens_gt` (kecuali bahan tersebut juga muncul di komposisi).
- **Istilah ambigu** (mis. `"lesitin"` tanpa `"kedelai"`, `"krimer nabati"`, `"tepung"` tanpa jenis):
  - Jika pada kemasan sama terdapat penjelasan eksplisit (mis. `"mengandung kedelai"`), beri label sesuai keterangan eksplisit tersebut.
  - Jika benar-benar tidak ada penjelas di label, **jangan** menebak di `allergens_gt`; catat di field `notes` (mis. `"istilah ambigu: lesitin tanpa sumber"`).
- **Data Open Food Facts (OFF):** label dari `allergens_tags`/`traces_tags` hanyalah *weak label*. Anotator **wajib** membaca foto label bahan asli dan memperbaiki `roi_text_gt` serta `allergens_gt` sebelum memindahkan berkas ke `data/annotations/`.

## 4. Uji Kesepakatan Dua Anotator (Cohen's Kappa)
1. Ambil sampel acak **20%** dari dataset nyata (dikelompokkan per `product_id`).
2. Dua anggota tim menganotasi sampel tersebut secara terpisah tanpa melihat hasil satu sama lain.
3. Hitung kesepakatan (Cohen's kappa) per keputusan biner `(citra × kategori)` dan selesaikan perbedaan lewat diskusi bersama untuk menghasilkan *gold label* final.
4. Laporkan nilai Cohen's kappa pada bagian metodologi laporan.
