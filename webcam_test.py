import argparse
import os
import sys
import cv2


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Smart Library - Tahap 1: Pengujian Webcam / Video dengan OpenCV"
    )
    parser.add_argument(
        "--source",
        default="0",
        help="Index webcam (contoh: 0, 1) atau path ke file video (contoh: sample_videos/test.mp4). Default: 0",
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
    source = args.source
    cap = open_video_source(source)

    if not cap.isOpened():
        if source.isdigit():
            print(
                f"[ERROR] Webcam (index {source}) tidak dapat dibuka! "
                "Pastikan webcam terhubung, tidak sedang dipakai aplikasi lain, "
                "atau coba index lain seperti --source 1."
            )
        else:
            print(
                f"[ERROR] File video tidak dapat dibuka: {source}. "
                "Pastikan format file video didukung oleh OpenCV."
            )
        sys.exit(1)

    source_label = f"Webcam (index {source})" if source.isdigit() else f"Video ({source})"
    print(f"[OK] {source_label} berhasil dibuka. Tekan tombol 'Q' pada jendela video untuk keluar.")

    window_name = "Smart Library - Webcam/Video Test"

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                if source.isdigit():
                    print("[ERROR] Gagal membaca frame dari webcam.")
                else:
                    print("[INFO] Pemutaran video selesai.")
                break

            cv2.imshow(window_name, frame)

            key = cv2.waitKey(1) & 0xFF
            if key == ord("q") or key == ord("Q"):
                print("[INFO] Program dihentikan oleh pengguna (tombol Q).")
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()
        print("[INFO] Sumber video dilepaskan dan jendela ditutup.")


if __name__ == "__main__":
    main()
