# Materi Presentasi (PPT) — Smart Library

**Judul:**  
Sistem Monitoring Ketersediaan Tempat Duduk Perpustakaan Berbasis YOLO dengan Dashboard Streamlit

---

## Slide 1 — Judul & Identitas
- **Judul Proyek:** Sistem Monitoring Ketersediaan Tempat Duduk Perpustakaan Berbasis YOLO dengan Dashboard Streamlit
- **Nama / NPM:** `Ma'ruf Budi Santoso / 24312031`
- **Mata Kuliah:** Computer Vision
- **Dosen Pengampu:** `Jaka Persada Sembiring, S.Kom., M.Cs.`
- **Program Studi / Kampus:** `Informatika / Universitas Teknokrat Indonesia`

---

## Slide 2 — Latar Belakang Masalah
- Pengunjung perpustakaan sering kesulitan mengetahui ketersediaan kursi kosong secara cepat tanpa berkeliling ruangan.
- Pengecekan manual oleh petugas tidak efisien untuk memantau okupansi dan durasi penggunaan kursi.
- Dibutuhkan sistem pemantauan otomatis berbasis kamera (*Computer Vision*) yang:
  - Berjalan secara *real-time* di perangkat lokal (CPU).
  - Menjaga privasi pengunjung (**tanpa *face recognition*** dan tanpa menyimpan identitas).

---

## Slide 3 — Tujuan & Batasan Proyek
### Tujuan
1. Mendeteksi keberadaan pengunjung menggunakan model **YOLO** (*Ultralytics*).
2. Mengklasifikasikan status setiap kursi (**Kosong** atau **Terisi**) berdasarkan *Region of Interest* (ROI).
3. Mengurangi kesalahan perubahan status sesaat dengan mekanisme *debounce*.
4. Mencatat riwayat dan durasi penggunaan kursi ke database **SQLite**.
5. Menyajikan informasi melalui dashboard web **Streamlit**.

### Batasan Sistem
- Tidak melakukan pengenalan wajah (*face recognition*) atau identifikasi pengunjung.
- Menggunakan sudut kamera tetap dan ROI kursi yang dikonfigurasi manual.
- Status **Kosong** berarti tidak ada orang terdeteksi di area ROI sesuai aturan sistem.

---

## Slide 4 — Teknologi yang Digunakan
| Komponen | Teknologi | Fungsi |
|---|---|---|
| Bahasa | Python 3.11 | Bahasa pemrograman utama |
| Visi Komputer | OpenCV | Akuisisi frame webcam/video & visualisasi |
| Deteksi Objek | Ultralytics YOLO (`yolo11n.pt`) | Deteksi kelas `person` di CPU |
| Database | SQLite (`sqlite3`) | Penyimpanan daftar kursi & riwayat event |
| Pengolahan Data | Pandas | Agregasi sesi & perhitungan durasi |
| Dashboard & Grafik | Streamlit + Plotly | Antarmuka monitoring, denah, & statistik |

---

## Slide 5 — Arsitektur & Alur Sistem
```text
[Webcam / File Video]
        ↓
[OpenCV: Baca & Resize Frame]
        ↓
[YOLO: Deteksi Objek 'person']
        ↓
[SeatManager: Pencocokan ROI Kursi + Aturan 1 Orang = 1 Kursi]
        ↓
[Debounce: Konfirmasi Perubahan Status (TERISI / KOSONG)]
        ↓
[SQLite: Simpan Event Perubahan Status] ──→ [Dashboard Streamlit: Metrik, Denah, Riwayat, Grafik]
```

---

## Slide 6 — Konsep Utama: ROI, Pencocokan Spasial & Debounce
1. **ROI Kursi (`roi_setup.py` $\rightarrow$ `config/seats.json`):**
   - Menandai koordinat area setiap kursi secara interaktif.
2. **Metode Pencocokan (`src/seat_manager.py`):**
   - `overlap` (rasio irisan bounding box orang terhadap ROI kursi), `center`, dan `bottom_center`.
   - Aturan **1 orang maksimal mengisi 1 kursi** (skor kecocokan tertinggi) agar kursi di belakang/sebelah tidak ikut terhitung.
3. **Debounce / Persistence:**
   - Mencegah status berkedip (*flicker*) akibat orang sekadar melintas, tangan menyentuh pinggir ROI, atau deteksi sesaat.

---

## Slide 7 — Rancangan Database SQLite
File database: `data/smart_library.db`

- **Tabel `seats`:** Menyimpan `id`, `seat_code`, `roi_coordinates`, dan `created_at`.
- **Tabel `seat_events`:** Menyimpan `id`, `seat_id`, `status` (`occupied` / `empty`), dan `event_time`.
- **Efisiensi Penyimpanan:** Hanya mencatat saat status kursi **benar-benar berubah** setelah *debounce* (bukan setiap frame).
- **Perhitungan Durasi (`src/history.py`):** Memasangkan event `occupied` dengan `empty` berikutnya untuk mendapatkan durasi terisi dan durasi berjalan.

---

## Slide 8 — Tampilan Dashboard Streamlit (`app.py`)
*(Sisipkan screenshot dashboard Anda di sini)*
- **Ringkasan Metrik:** Total kursi, Kursi kosong, Kursi terisi, dan Persentase okupansi.
- **Tampilan Kamera Live:** Bounding box `person` + kotak ROI Hijau (`KOSONG`) / Merah (`TERISI`).
- **Denah Posisi Kursi:** Visualisasi tata letak kursi berwarna hijau/merah tanpa menampilkan wajah pengunjung.
- **Tab Riwayat & Statistik:** Tabel sesi penggunaan kursi, durasi berjalan, serta grafik proporsi & total durasi per kursi.

---

## Slide 9 — Hasil Uji Coba & Keterbatasan
*(Lengkapi dengan screenshot & hasil pengamatan video uji Anda)*
- **Performa CPU:** Mampu berjalan *real-time* di laptop CPU Intel Core i5 (`~18–20 FPS` pada pengujian `seat_test.py` dan lancar di dashboard dengan optimasi *frame skip* & kompresi JPEG).
- **Temuan & Keterbatasan:**
  - *Occlusion* (bagian tubuh tertutup meja/orang lain) dapat menurunkan *confidence* deteksi saat duduk.
  - Kualitas video dengan garis layar (*scanline*) atau pencahayaan redup memengaruhi stabilitas deteksi.
  - Gerakan tangan/melintas di dekat ROI perlu ditangani dengan penyesuaian *overlap threshold* dan *debounce*.

---

## Slide 10 — Kesimpulan & Pengembangan Selanjutnya
### Kesimpulan
- Sistem berhasil memantau ketersediaan kursi perpustakaan secara *real-time* menggunakan YOLO, ROI, *debounce*, SQLite, dan Streamlit tanpa melanggar privasi pengunjung.

### Saran Pengembangan
- Integrasi deteksi kursi otomatis (`chair`) + *object tracking* untuk posisi kursi yang sering berpindah.
- Dukungan multi-kamera untuk mencakup area perpustakaan yang lebih luas.
- Evaluasi kuantitatif lanjutan (*precision*, *recall*, *confusion matrix*) dengan dataset ruangan perpustakaan yang lebih bervariasi.
