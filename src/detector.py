from dataclasses import dataclass
from pathlib import Path
from typing import List

import numpy as np
from ultralytics import YOLO


PERSON_CLASS_ID = 0


@dataclass
class PersonDetection:
    """Representasi satu hasil deteksi manusia dari YOLO."""

    x1: int
    y1: int
    x2: int
    y2: int
    confidence: float


class PersonDetector:
    """Detektor objek manusia (kelas 'person') menggunakan model pretrained YOLO."""

    def __init__(
        self,
        model_path: str = "models/yolo11n.pt",
        conf_threshold: float = 0.4,
        device: str = "cpu",
        imgsz: int = 640,
    ) -> None:
        Path(model_path).parent.mkdir(parents=True, exist_ok=True)
        self.model = YOLO(model_path)
        self.conf_threshold = conf_threshold
        self.device = device
        self.imgsz = imgsz

    def detect(self, frame: np.ndarray) -> List[PersonDetection]:
        """Mendeteksi manusia pada satu frame BGR dan mengembalikan daftar bounding box."""
        results = self.model.predict(
            source=frame,
            classes=[PERSON_CLASS_ID],
            conf=self.conf_threshold,
            device=self.device,
            imgsz=self.imgsz,
            verbose=False,
        )

        detections: List[PersonDetection] = []
        if not results:
            return detections

        boxes = results[0].boxes
        if boxes is None:
            return detections

        for box in boxes:
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            conf = float(box.conf[0].item())
            detections.append(
                PersonDetection(
                    x1=int(x1),
                    y1=int(y1),
                    x2=int(x2),
                    y2=int(y2),
                    confidence=conf,
                )
            )

        return detections
