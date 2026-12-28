import argparse
import os
import sys
import time

import cv2

from src.camera import open_video_source, resize_to_fit
from src.detector import PersonDetector


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Smart Library - Tahap 2: Pengujian Deteksi Manusia dengan YOLO (CPU)"
    )
    parser.add_argument(
        "--source",
        default="0",
        help="Index webcam (contoh: 0, 1) atau path ke file video. Default: 0",
    )
    parser.add_argument(
        "--model",
        default="models/yolo11n.pt",
        help="Path model YOLO pretrained. Default: models/yolo11n.pt",
    )
    parser.add_argument(
        "--conf",
        type=float,
        default=0.4,
        help="Batas minimum confidence deteksi (0.0 - 1.0). Default: 0.4",
    )
    return parser.parse_args()


def open_video_source(source: str) -> cv2.VideoCapture:
    if source.isdigit():
        return cv2.VideoCapture(int(source))

    if not os.path.exists(source):
        print(f"[ERROR] File video tidak ditemukan: {source}")
        sys.exit(1)

    return cv2.VideoCapture(source)


def main() -> None:
    args = parse_args()

    print(f"[INFO] Memuat model YOLO ({args.model}) di CPU...")
    detector = PersonDetector(
        model_path=args.model,
        conf_threshold=args.conf,
        device="cpu",
    )
    print("[OK] Model YOLO siap digunakan.")

    cap = open_video_source(args.source)
    if not cap.isOpened():
        if args.source.isdigit():
            print(
                f"[ERROR] Webcam (index {args.source}) tidak dapat dibuka! "
                "Pastikan webcam terhubung dan tidak dipakai aplikasi lain."
            )
        else:
            print(f"[ERROR] File video tidak dapat dibuka: {args.source}")
        sys.exit(1)

    source_label = (
        f"Webcam (index {args.source})" if args.source.isdigit() else f"Video ({args.source})"
    )
    print(f"[OK] {source_label} berhasil dibuka. Tekan tombol 'Q' untuk keluar.")

    window_name = "Smart Library - YOLO Person Detection (CPU)"
    prev_time = time.perf_counter()
    fps_avg = 0.0

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                if args.source.isdigit():
                    print("[ERROR] Gagal membaca frame dari webcam.")
                else:
                    print("[INFO] Pemutaran video selesai.")
                break

            frame = resize_to_fit(frame)
            detections = detector.detect(frame)

            for det in detections:
                cv2.rectangle(frame, (det.x1, det.y1), (det.x2, det.y2), (0, 255, 0), 2)
                label = f"person {det.confidence:.2f}"
                cv2.putText(
                    frame,
                    label,
                    (det.x1, max(det.y1 - 8, 20)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (0, 255, 0),
                    2,
                )

            now = time.perf_counter()
            dt = now - prev_time
            prev_time = now
            fps_current = 1.0 / dt if dt > 0 else 0.0
            fps_avg = fps_current if fps_avg == 0.0 else (0.9 * fps_avg + 0.1 * fps_current)

            info_text = f"FPS: {fps_avg:.1f} | Orang terdeteksi: {len(detections)}"
            cv2.rectangle(frame, (8, 8), (390, 42), (0, 0, 0), -1)
            cv2.putText(
                frame,
                info_text,
                (16, 32),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (255, 255, 255),
                2,
            )

            cv2.imshow(window_name, frame)

            key = cv2.waitKey(1) & 0xFF
            if key == ord("q") or key == ord("Q"):
                print(f"[INFO] Program dihentikan. Rata-rata FPS terakhir: {fps_avg:.1f}")
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()
        print("[INFO] Sumber video dilepaskan dan jendela ditutup.")


if __name__ == "__main__":
    main()
