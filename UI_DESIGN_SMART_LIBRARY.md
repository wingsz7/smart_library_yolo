# Panduan Desain UI — Smart Library

Dokumen ini berisi spesifikasi desain antarmuka (*UI Design System*) untuk **Smart Library** agar tampilan dashboard, presentasi, maupun *mockup* di Figma/Canva terlihat **modern, bersih, rapi, dan terstruktur**.

---

## 1. Prinsip & Arah Desain
- **Clean & Data-First:** Fokus pada informasi ketersediaan kursi tanpa dekorasi berlebihan.
- **Bento / Card Grid:** Setiap blok informasi (Metrik, Kamera, Denah, Riwayat) dipisahkan dalam kartu ber-border rapi dengan sudut membulat (`8px`) dan jarak antar-elemen yang konsisten (kelipatan `8px`).
- **Dual-Mode Ready:** Mendukung tampilan **Light Mode** (bersih & profesional) dan **Dark Mode** (nyaman untuk pemantauan jangka panjang).
- **Semantic Clarity:** Warna status hanya dipakai untuk makna yang jelas (**Hijau = Kosong**, **Merah = Terisi**).

---

## 2. Palet Warna (Color Tokens)

### Warna Utama & Status
| Token | Hex | Kegunaan |
|---|---|---|
| `Primary` | `#1D4ED8` (Light) / `#3B82F6` (Dark) | Tombol utama (`Mulai`), grafik batang, elemen aktif |
| `Empty / Available` | `#16A34A` (Border) / `#DCFCE7` (Fill) | Status kursi **KOSONG**, badge aktif |
| `Occupied` | `#DC2626` (Border) / `#FEE2E2` (Fill) | Status kursi **TERISI** |
| `Detection Box` | `#00B4FF` / `#2563EB` | Bounding box deteksi `person` pada frame video |

### Permukaan & Teks
| Token | Light Mode | Dark Mode | Kegunaan |
|---|---|---|---|
| `Background` | `#FFFFFF` | `#0B1120` | Latar belakang halaman utama |
| `Surface / Card` | `#F8FAFC` | `#111827` | Latar sidebar, header tabel, area kartu |
| `Text Primary` | `#0F172A` | `#F1F5F9` | Judul, angka KPI, teks utama |
| `Text Muted` | `#64748B` | `#94A3B8` | Subjudul, caption, label sekunder |
| `Border` | `#E2E8F0` | `#1E293B` | Garis tepi kartu, tabel, dan pemisah sidebar |

---

## 3. Tipografi (Typography Scale)
- **Font Utama (UI & Heading):** `Inter` (400, 500, 600, 700)
- **Font Angka / Kode / Timestamp:** `JetBrains Mono` (400, 500)

| Elemen | Ukuran | Berat | Catatan |
|---|---|---|---|
| Judul Aplikasi | `28px–32px` | `700 (Bold)` | Sentence case (`Smart Library`) |
| Subjudul / Section | `18px–20px` | `600 (SemiBold)` | `Tampilan kamera`, `Denah posisi kursi` |
| Nilai KPI / Metrik | `32px (2rem)` | `700 (Bold)` | Angka besar mudah dibaca sekilas |
| Body / Tabel | `14px` | `400 (Regular)` | Data riwayat & kontrol input |
| Caption / Label | `12px` | `500 (Medium)` | Keterangan ringkas & label status |

---

## 4. Struktur Tata Letak (Layout & Grid)

```text
+--------------------+-------------------------------------------------------+
| SIDEBAR (280px)    | HEADER: [Smart Library]            [● Monitoring]   |
|                    +-------------------------------------------------------+
| Kontrol Kamera     | KPI ROW (4 Kolom Sejajar):                            |
| [Webcam | Video]   | [Total: 4]  [Kosong: 3]  [Terisi: 1]  [Okupansi: 25%] |
| Index / File       +---------------------------+---------------------------+
| [▶ Mulai] [■ Stop] | CARD KIRI (1.35fr)        | CARD KANAN (1fr)          |
|                    | Tampilan Kamera           | Denah Posisi Kursi        |
| ▾ Pengaturan       | (Video + ROI + FPS)       | (Blok Hijau / Merah)      |
|   - Model YOLO     +---------------------------+---------------------------+
|   - Confidence     | TABS BAWAH:                                           |
|   - Resolusi       | [Riwayat penggunaan]  [Statistik okupansi]            |
|   - Frame skip     | - Tabel sesi terisi & durasi berjalan                 |
|   - Metode ROI     | - Pie chart proporsi + Bar chart durasi per kursi     |
|   - Debounce       |                                                       |
+--------------------+-------------------------------------------------------+
```

---

## 5. Spesifikasi Komponen UI

1. **Header & Status Badge:**
   - Judul di kiri dengan subjudul 1 baris (*caption*).
   - Lencana status di kanan (`Standby` abu-abu saat berhenti, `Monitoring aktif` hijau saat berjalan).
2. **KPI Metric Cards (4 Kolom):**
   - Masing-masing dibungkus *border* tipis (`1px solid`), *padding* seragam, dan tinggi sejajar.
   - Urutan dari kiri ke kanan: **Total kursi** $\rightarrow$ **Kursi kosong** $\rightarrow$ **Kursi terisi** $\rightarrow$ **Okupansi (%)**.
3. **Panel Kamera & Denah (Split View):**
   - **Panel Kiri (`1.35fr`):** Menampilkan video langsung, kotak `person` (biru tipis), kotak ROI kursi (hijau/merah), dan teks `FPS` di pojok kiri atas.
   - **Panel Kanan (`1fr`):** Denah 2D proporsional berdasarkan koordinat `config/seats.json` dengan warna lembut (`#DCFCE7` / `#FEE2E2`) dan border tegas agar cepat dibaca tanpa menampilkan wajah pengunjung.
4. **Sidebar Terstruktur:**
   - Kontrol utama (*Sumber video* & tombol *Mulai/Stop*) selalu terlihat di atas.
   - Parameter teknis (*Confidence*, *Resolusi*, *Overlap*, *Debounce*) disembunyikan dalam panel lipat (`Expander`) agar antarmuka tetap ringkas untuk pengguna umum.
5. **Tab Riwayat & Statistik:**
   - Menggunakan **2 Tab** terpisah agar halaman tidak terlalu panjang ke bawah dan tetap nyaman dipindai.
   - Menggunakan ikon **Material Symbols** (`:material/icon_name:`) yang konsisten, bukan emoji acak.

---

## 6. Checklist Kerapian Desain (Untuk Figma / Canva / Implementasi)
- [ ] Sudut kartu, tombol, dan input konsisten di `8px`.
- [ ] Jarak antar elemen memakai skala `8px`, `16px`, `24px`.
- [ ] Kontras teks dan latar belakang jelas di Light maupun Dark mode.
- [ ] Tidak ada garis pemisah (`divider`) berlebihan — gunakan *card* dan *whitespace*.
- [ ] Label menggunakan *sentence casing* (huruf kapital hanya di awal kalimat) agar terasa modern dan tidak kaku.
