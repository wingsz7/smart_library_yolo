import argparse
import sys
import time
from typing import List

import cv2

from src.camera import open_video_source, resize_to_fit
from src.seat_manager import SeatConfig, save_seats_config


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Smart Library - Pengaturan ROI Kursi Interaktif"
    )
    parser.add_argument(
        "--source",
        default="0",
        help="Index webcam (contoh: 0) atau path ke file video. Default: 0",
    )
    parser.add_argument(
        "--config",
        default="config/seats.json",
        help="Lokasi file output konfigurasi ROI kursi. Default: config/seats.json",
    )
    return parser.parse_args()


def capture_reference_frame(source: str):
    """Menampilkan preview live agar pengguna bisa memposisikan kamera sebelum mengambil 1 frame."""
    try:
        cap = open_video_source(source)
    except FileNotFoundError as err:
        print(f"[ERROR] {err}")
        sys.exit(1)

    if not cap.isOpened():
        print(f"[ERROR] Sumber video tidak dapat dibuka: {source}")
        sys.exit(1)

    is_webcam = source.isdigit()
    video_fps = cap.get(cv2.CAP_PROP_FPS)
    if not is_webcam and (video_fps <= 0 or video_fps > 120):
        video_fps = 30.0
    target_frame_time = (1.0 / video_fps) if not is_webcam else 0.0

    preview_win = "Smart Library - Posisikan Kamera (SPASI=Ambil Frame, Q=Batal)"
    print("[INFO] Preview kamera aktif. Posisikan kamera, lalu tekan SPASI untuk mulai menandai kursi.")

    base_frame = None
    try:
        while True:
            frame_start = time.perf_counter()
            ret, frame = cap.read()
            if not ret or frame is None:
                if not is_webcam:
                    # Ulangi dari awal jika video selesai sebelum pengguna menekan SPASI
                    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    continue
                print("[ERROR] Gagal membaca frame dari kamera/video.")
                break

            display = resize_to_fit(frame)
            cv2.rectangle(display, (8, 8), (620, 42), (0, 0, 0), -1)
            cv2.putText(
                display,
                "Posisikan kamera -> Tekan SPASI untuk ambil frame (Q=Batal)",
                (16, 31),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (255, 255, 255),
                2,
            )
            cv2.imshow(preview_win, display)

            wait_ms = 1
            if not is_webcam:
                elapsed = time.perf_counter() - frame_start
                remaining_ms = int((target_frame_time - elapsed) * 1000)
                wait_ms = max(remaining_ms, 1)

            key = cv2.waitKey(wait_ms) & 0xFF
            if key == ord(" "):
                base_frame = resize_to_fit(frame)
                break
            if key == ord("q") or key == ord("Q") or key == 27:
                break
    finally:
        cap.release()
        cv2.destroyWindow(preview_win)

    return base_frame


def main() -> None:
    args = parse_args()
    base_frame = capture_reference_frame(args.source)

    if base_frame is None:
        print("[INFO] Pengaturan ROI dibatalkan.")
        return

    frame_h, frame_w = base_frame.shape[:2]
    print(f"[OK] Frame diambil ({frame_w}x{frame_h}). Gambar sengaja dijeda agar mudah menggambar kotak.")
    print("Petunjuk:")
    print("  1. Klik dan tarik (drag) mouse pada area satu kursi.")
    print("  2. Tekan ENTER atau SPASI untuk mengonfirmasi kotak tersebut.")
    print("  3. Masukkan ID kursi di terminal (contoh: A1) atau tekan ENTER untuk ID otomatis.")
    print("  4. Ulangi untuk kursi lain, lalu tekan ESC di jendela gambar jika sudah selesai.")

    seats: List[SeatConfig] = []
    preview = base_frame.copy()
    window_name = "Smart Library - Pilih ROI Kursi (Drag=Kotak, ENTER=Simpan, ESC=Selesai)"

    while True:
        x, y, w, h = cv2.selectROI(window_name, preview, fromCenter=False, showCrosshair=True)
        if w == 0 or h == 0:
            break

        default_id = f"A{len(seats) + 1}"
        user_id = input(f"Masukkan ID kursi [{default_id}]: ").strip()
        seat_id = user_id if user_id else default_id

        seat = SeatConfig(
            seat_id=seat_id,
            x1=int(x),
            y1=int(y),
            x2=int(x + w),
            y2=int(y + h),
        )
        seats.append(seat)

        cv2.rectangle(preview, (seat.x1, seat.y1), (seat.x2, seat.y2), (0, 255, 0), 2)
        cv2.putText(
            preview,
            seat.seat_id,
            (seat.x1, max(seat.y1 - 8, 20)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2,
        )
        print(f"[OK] Kursi '{seat.seat_id}' ditambahkan: ({seat.x1}, {seat.y1}) -> ({seat.x2}, {seat.y2})")

    cv2.destroyAllWindows()

    if not seats:
        print("[INFO] Tidak ada kursi yang dipilih. Konfigurasi tidak disimpan.")
        return

    save_seats_config(seats, frame_w, frame_h, config_path=args.config)
    print(f"[OK] {len(seats)} ROI kursi berhasil disimpan ke '{args.config}'.")


if __name__ == "__main__":
    main()
