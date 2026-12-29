# Spesifikasi Desain & Konten Flyer — Smart Library

Dokumen ini berisi **Prompt AI siap pakai** serta **spesifikasi desain visual lengkap** (warna, tipografi, grid layout, ikon, dan konten) untuk membuat **Flyer / Poster Proyek Smart Library** yang modern, rapi, dan menarik di **Stitch, Figma, Canva, atau PowerPoint**.

---

## 1. Prompt Siap Pakai (Copy-Paste ke AI Desain / Stitch / Figma)

```text
Buatkan desain poster / flyer modern bergaya editorial-tech (ukuran A4 Portrait, rasio 1:1.414) untuk proyek Computer Vision berjudul "SMART LIBRARY".
Gunakan gaya visual bersih, rapi, dan terstruktur dengan Bento Card Grid, sudut membulat 12px, border tipis 1px, dan whitespace yang lega (tidak penuh sesak).

Palet Warna:
- Background utama: Warm Paper Cream (#FAF6EE)
- Surface / Card: Soft Sand (#F3EDE0) dengan border (#DDD3C0)
- Teks utama: Deep Charcoal (#1C1917), Teks sekunder: Warm Gray (#57534E)
- Aksen utama: Royal Blue (#1D4ED8)
- Status Kosong: Emerald Green (#16A34A) & Soft Green (#DCFCE7)
- Status Terisi: Crimson Red (#DC2626) & Soft Red (#FEE2E2)

Tipografi: Inter (Bold untuk judul, SemiBold untuk subjudul, Regular untuk isi) dan JetBrains Mono untuk badge teknologi & label angka.

Susunan Layout dari atas ke bawah:
1. HERO HEADER (Latar Royal Blue #1D4ED8 atau Gradient Biru Gelap #0F172A -> #1D4ED8 dengan teks putih):
   - Pill badge kecil di atas: "COMPUTER VISION PROJECT • YOLO + STREAMLIT"
   - Judul besar: "SMART LIBRARY"
   - Subjudul: "Sistem Monitoring Ketersediaan Tempat Duduk Perpustakaan Berbasis YOLO dengan Dashboard Streamlit"

2. MASALAH & SOLUSI (2 Kartu Sejajar / 2 Kolom):
   - Kartu Kiri (ikon warning): "Masalah" — Pengunjung kesulitan mencari kursi kosong tanpa berkeliling ruangan, dan belum ada pencatatan durasi penggunaan kursi otomatis.
   - Kartu Kanan (ikon lightbulb/check): "Solusi Kami" — Pemantauan kursi real-time berbasis kamera lokal menggunakan YOLO & ROI dengan dashboard web interaktif.

3. VISUAL SHOWCASE (Area Tengah Utama - Kartu Besar):
   - Mockup / frame untuk 2 screenshot berdampingan:
     (Kiri) "Deteksi Kamera Real-Time": menampilkan frame kamera dengan kotak biru deteksi person, kotak hijau "KOSONG", dan kotak merah "TERISI".
     (Kanan) "Dashboard & Denah Kursi": menampilkan 4 metrik KPI dan denah kursi 2D berwarna hijau/merah.

4. 4 FITUR UTAMA (Grid 2x2 Kartu Fitur dengan Ikon Material):
   - Kartu 1 (Ikon videocam): "Deteksi Manusia (YOLO)" — Mengenali keberadaan pengunjung pada area kursi secara real-time di CPU.
   - Kartu 2 (Ikon crop_free): "ROI Kursi + Debounce" — Klasifikasi Kosong/Terisi stabil tanpa mudah berkedip saat ada orang melintas.
   - Kartu 3 (Ikon database): "Riwayat & Durasi (SQLite)" — Mencatat waktu mulai terisi, selesai, dan durasi penggunaan tiap kursi.
   - Kartu 4 (Ikon dashboard): "Dashboard Streamlit" — Menyajikan metrik okupansi, denah posisi kursi, tabel riwayat, dan grafik statistik.

5. ALUR KERJA SISTEM (Stepper Horizontal 5 Langkah dengan Panah):
   [1. Kamera / Video] -> [2. Deteksi YOLO] -> [3. Cek ROI + Debounce] -> [4. Simpan SQLite] -> [5. Dashboard Streamlit]

6. BANNER PRIVASI (Callout Box ber-border hijau lembut #DCFCE7 / #16A34A):
   - Ikon shield_lock: "Privasi Pengunjung Terjaga — Sistem TIDAK menggunakan face recognition dan TIDAK menyimpan identitas pengunjung."

7. FOOTER (Bar Bawah Rapi):
   - Deretan pill badge Tech Stack: Python 3.11 • OpenCV • Ultralytics YOLO • Streamlit • SQLite • Pandas • Plotly
   - Identitas pembuat: "[Nama Anda] • [NIM] • Mata Kuliah Computer Vision • [Nama Kampus]"
```

---

## 2. Panduan Visual & Layout Wireframe (Untuk Desain Manual di Canva / Figma)

- **Ukuran Kanvas:** `A4 Portrait` (`210 × 297 mm` atau `1240 × 1754 px` / `2480 × 3508 px`)
- **Margin Luar:** `48 px` kiri-kanan-atas-bawah
- **Jarak Antar Blok (*Gap*):** `20–24 px`
- **Sudut Kartu (*Border Radius*):** `12 px` (`8 px` untuk badge & tombol kecil)

```text
+-------------------------------------------------------------------+
|  [HERO BANNER - #1D4ED8 / #0F172A, Teks Putih]                    |
|   (Pill: COMPUTER VISION • YOLO + STREAMLIT)                      |
|   SMART LIBRARY                                                   |
|   Sistem Monitoring Ketersediaan Tempat Duduk Perpustakaan...     |
+-------------------------------------------------------------------+
|  [CARD: MASALAH]               |  [CARD: SOLUSI]                  |
|  Ikon + Ringkasan 2 baris      |  Ikon + Ringkasan 2 baris        |
+-------------------------------------------------------------------+
|  [CARD SHOWCASE: TAMPILAN SISTEM]                                 |
|  +---------------------------+ +-------------------------------+  |
|  | Screenshot Kamera Live    | | Screenshot Dashboard + Denah  |  |
|  | (Kotak Biru/Hijau/Merah)  | | (KPI Cards + Denah + Grafik)  |  |
|  +---------------------------+ +-------------------------------+  |
+-------------------------------------------------------------------+
|  [FITUR 1: Deteksi YOLO]       |  [FITUR 2: ROI + Debounce]       |
|  [FITUR 3: Riwayat SQLite]     |  [FITUR 4: Dashboard Streamlit]  |
+-------------------------------------------------------------------+
|  [ALUR KERJA: 1. Input -> 2. YOLO -> 3. ROI -> 4. DB -> 5. UI]    |
+-------------------------------------------------------------------+
|  [BANNER PRIVASI (#DCFCE7, Border #16A34A)]                       |
|  Privasi Terjaga: Tanpa face recognition & tanpa data identitas   |
+-------------------------------------------------------------------+
|  TECH STACK: [Python 3.11] [OpenCV] [YOLO] [Streamlit] [SQLite]   |
|  Dibuat oleh: [Nama Anda - NIM] | [Kampus] | [Link GitHub]        |
+-------------------------------------------------------------------+
```

---

## 3. Palet Warna & Tipografi Flyer

| Elemen | Warna / Font | Kode / Ukuran |
|---|---|---|
| Latar Belakang Poster | Warm Paper Cream | `#FAF6EE` |
| Latar Belakang Kartu | Soft Sand | `#F3EDE0` (Border `#DDD3C0`) |
| Hero Header | Royal Blue / Navy Gradient | `#1D4ED8` $\rightarrow$ `#0F172A` |
| Aksen Status Kosong | Emerald Green | `#16A34A` (Fill `#DCFCE7`) |
| Aksen Status Terisi | Crimson Red | `#DC2626` (Fill `#FEE2E2`) |
| Judul Utama | `Inter ExtraBold / Bold` | `42–48 pt` |
| Judul Kartu | `Inter SemiBold` | `16–18 pt` |
| Teks Isi | `Inter Regular` | `12–13 pt` (`#1C1917` / `#57534E`) |
| Badge / Tech Stack | `JetBrains Mono Medium` | `10–11 pt` |
