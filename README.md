# Smart Library

Sistem monitoring ketersediaan tempat duduk perpustakaan menggunakan Computer Vision berbasis YOLO.

## Status Pengembangan

- [x] **Tahap 0:** Persiapan lingkungan (Python 3.11.0, `venv`, `opencv-python`)
- [x] **Tahap 1:** Pengujian webcam dan video dengan OpenCV (`webcam_test.py`)
- [x] **Tahap 2:** Integrasi YOLO untuk deteksi manusia (`yolo_test.py`, `src/detector.py`)
- [x] **Tahap 3:** ROI kursi, status kosong/terisi, dan debounce (`roi_setup.py`, `seat_test.py`, `src/seat_manager.py`)
- [x] **Tahap 4:** SQLite dan riwayat (`src/database.py`, `src/history.py`)
- [ ] **Tahap 5:** Dashboard Streamlit (`app.py`)
- [ ] **Tahap 6:** Pengujian akhir

## Cara Menjalankan

Aktifkan virtual environment terlebih dahulu di PowerShell:
```powershell
.\venv\Scripts\Activate.ps1
```
*(Jika muncul error Execution Policy, jalankan terlebih dahulu untuk sesi ini saja: `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process`)*

### 1. Atur ROI Kursi (jika belum ada `config/seats.json`)
```powershell
python roi_setup.py
```
*(Atau tambahkan `--source sample_videos\nama_video.mp4` untuk file video)*

### 2. Jalankan Dashboard Streamlit (Tahap 5)
```powershell
streamlit run app.py
```
Dashboard akan terbuka di browser lokal. Pilih sumber video (**Webcam** atau **File Video**) di sidebar kiri, lalu klik **▶ Mulai**.

### Skrip CLI Pendukung (Tahap 1–4)
- `python webcam_test.py` — uji webcam/video dasar
- `python yolo_test.py` — uji deteksi manusia YOLO (CPU)
- `python seat_test.py` — monitoring kursi di jendela OpenCV + simpan ke SQLite
- `python -m src.history` — lihat ringkasan riwayat SQLite di terminal
- `python -m unittest tests\test_database_history.py -v` — uji komponen database & riwayat
