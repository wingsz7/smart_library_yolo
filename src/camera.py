import os
import sys
from typing import Tuple

import cv2
import numpy as np


def open_video_source(source: str) -> cv2.VideoCapture:
    """Membuka webcam (berdasarkan index angka) atau file video."""
    if source.isdigit():
        idx = int(source)
        if sys.platform == "win32":
            cap = cv2.VideoCapture(idx, cv2.CAP_DSHOW)
            if cap.isOpened():
                return cap
        return cv2.VideoCapture(idx)

    if not os.path.exists(source):
        raise FileNotFoundError(f"File video tidak ditemukan: {source}")

    return cv2.VideoCapture(source)


def fit_dimensions(
    width: int, height: int, max_width: int = 1280, max_height: int = 720
) -> Tuple[int, int]:
    """Menghitung ukuran baru yang muat di layar dengan mempertahankan rasio aspek."""
    if width <= 0 or height <= 0:
        return width, height

    scale = min(max_width / width, max_height / height, 1.0)
    if scale >= 1.0:
        return width, height

    return int(round(width * scale)), int(round(height * scale))


def resize_to_fit(
    frame: np.ndarray, max_width: int = 1280, max_height: int = 720
) -> np.ndarray:
    """Mengecilkan frame secara proporsional jika melebihi batas layar."""
    h, w = frame.shape[:2]
    new_w, new_h = fit_dimensions(w, h, max_width=max_width, max_height=max_height)
    if new_w == w and new_h == h:
        return frame
    return cv2.resize(frame, (new_w, new_h), interpolation=cv2.INTER_AREA)
