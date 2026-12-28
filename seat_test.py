import argparse
import sys
import time

import cv2

from src.camera import fit_dimensions, open_video_source, resize_to_fit
from src.database import DatabaseManager
from src.detector import PersonDetector
from src.seat_manager import SeatManager, load_seats_config


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Smart Library - Tahap 3: Monitoring Status Kursi (ROI + Debounce)"
    )
    parser.add_argument(
        "--source",
        default="0",
        help="Index webcam (contoh: 0) atau path ke file video. Default: 0",
    )
    parser.add_argument(
        "--config",
        default="config/seats.json",
        help="Path file konfigurasi ROI kursi. Default: config/seats.json",
    )
    parser.add_argument(
        "--model",
        default="models/yolo11n.pt",
        help="Path model YOLO pretrained. Default: models/yolo11n.pt",
    )
    parser.add_argument(
        "--conf",
        type=float,
        default=0.3,
        help="Ambang confidence deteksi orang. Default: 0.3",
    )
    parser.add_argument(
        "--method",
        choices=["overlap", "center", "bottom_center"],
        default="overlap",
        help="Metode pencocokan orang dengan ROI kursi. Default: overlap",
    )
    parser.add_argument(
        "--overlap-threshold",
        type=float,
        default=0.25,
        help="Minimum rasio overlap area kursi (untuk metode overlap). Default: 0.25",
    )
    parser.add_argument(
        "--occupied-debounce",
        type=float,
        default=2.5,
        help="Durasi (detik) sebelum status berubah menjadi TERISI. Default: 2.5",
    )
    parser.add_argument(
        "--empty-debounce",
        type=float,
        default=3.0,
        help="Durasi (detik) sebelum status berubah menjadi KOSONG. Default: 3.0",
    )
    parser.add_argument(
        "--db",
        default="data/smart_library.db",
        help="Path file database SQLite. Default: data/smart_library.db",
    )
    parser.add_argument(
        "--no-db",
        action="store_true",
        help="Nonaktifkan pencatatan riwayat ke database SQLite.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    try:
        cap = open_video_source(args.source)
    except FileNotFoundError as err:
        print(f"[ERROR] {err}")
        sys.exit(1)

    if not cap.isOpened():
        print(f"[ERROR] Sumber video tidak dapat dibuka: {args.source}")
        sys.exit(1)

    raw_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    raw_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    frame_w, frame_h = fit_dimensions(raw_w, raw_h)

    try:
        seats = load_seats_config(args.config, target_size=(frame_w, frame_h))
    except FileNotFoundError:
        cap.release()
        print(f"[ERROR] Konfigurasi ROI '{args.config}' belum ada.")
        print(f"Jalankan terlebih dahulu: python roi_setup.py --source {args.source}")
        sys.exit(1)

    if not seats:
        cap.release()
        print(f"[ERROR] Daftar kursi di '{args.config}' kosong.")
        sys.exit(1)

    print(f"[INFO] Memuat model YOLO ({args.model}) di CPU...")
    detector = PersonDetector(model_path=args.model, conf_threshold=args.conf, device="cpu")
    seat_manager = SeatManager(
        seats=seats,
        method=args.method,
        overlap_threshold=args.overlap_threshold,
        occupied_debounce_sec=args.occupied_debounce,
        empty_debounce_sec=args.empty_debounce,
    )

    db = None
    if not args.no_db:
        db = DatabaseManager(args.db)
        db.sync_seats(seats)
        print(f"[OK] Database SQLite aktif: {args.db}")

    print(f"[OK] Memantau {len(seats)} kursi (metode: {args.method}). Tekan 'Q' untuk keluar.")

    is_webcam = args.source.isdigit()
    video_fps = cap.get(cv2.CAP_PROP_FPS)
    if not is_webcam and (video_fps <= 0 or video_fps > 120):
        video_fps = 30.0
    target_frame_time = (1.0 / video_fps) if not is_webcam else 0.0

    window_name = "Smart Library - Monitoring Ketersediaan Kursi"
    prev_time = time.perf_counter()
    fps_avg = 0.0

    try:
        while True:
            frame_start = time.perf_counter()
            ret, frame = cap.read()
            if not ret:
                if args.source.isdigit():
                    print("[ERROR] Gagal membaca frame dari webcam.")
                else:
                    print("[INFO] Pemutaran video selesai.")
                break

            frame = resize_to_fit(frame)
            detections = detector.detect(frame)
            updates = seat_manager.update(detections)

            for state, changed_to in updates:
                if changed_to is not None:
                    status_id = "TERISI" if changed_to == "occupied" else "KOSONG"
                    print(f"[STATUS] Kursi {state.config.seat_id} -> {status_id}")
                    if db is not None:
                        db.record_event(state.config.seat_id, changed_to)

            # Gambar bounding box orang (biru tipis agar tidak bertabrakan dengan warna kursi)
            for det in detections:
                cv2.rectangle(frame, (det.x1, det.y1), (det.x2, det.y2), (255, 180, 0), 1)
                cv2.putText(
                    frame,
                    f"person {det.confidence:.2f}",
                    (det.x1, max(det.y1 - 6, 18)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.45,
                    (255, 180, 0),
                    1,
                )

            # Gambar ROI setiap kursi: Hijau = kosong, Merah = terisi
            for state in seat_manager.states.values():
                seat = state.config
                if state.status == "occupied":
                    color = (0, 0, 255)  # Merah (BGR)
                    status_text = "TERISI"
                else:
                    color = (0, 200, 0)  # Hijau (BGR)
                    status_text = "KOSONG"

                cv2.rectangle(frame, (seat.x1, seat.y1), (seat.x2, seat.y2), color, 2)
                label = f"{seat.seat_id}: {status_text}"
                cv2.putText(
                    frame,
                    label,
                    (seat.x1, max(seat.y1 - 8, 20)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    color,
                    2,
                )

            now = time.perf_counter()
            dt = now - prev_time
            prev_time = now
            fps_current = 1.0 / dt if dt > 0 else 0.0
            fps_avg = fps_current if fps_avg == 0.0 else (0.9 * fps_avg + 0.1 * fps_current)

            summary = seat_manager.summary()
            header_text = (
                f"Total: {summary['total']} | Kosong: {summary['empty']} | "
                f"Terisi: {summary['occupied']} | FPS: {fps_avg:.1f}"
            )
            cv2.rectangle(frame, (8, 8), (540, 42), (0, 0, 0), -1)
            cv2.putText(
                frame,
                header_text,
                (16, 32),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 255, 255),
                2,
            )

            cv2.imshow(window_name, frame)

            wait_ms = 1
            if not is_webcam:
                elapsed = time.perf_counter() - frame_start
                remaining_ms = int((target_frame_time - elapsed) * 1000)
                wait_ms = max(remaining_ms, 1)

            key = cv2.waitKey(wait_ms) & 0xFF
            if key == ord("q") or key == ord("Q"):
                print("[INFO] Program dihentikan oleh pengguna.")
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
