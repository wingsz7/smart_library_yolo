from dataclasses import dataclass, field
import json
from pathlib import Path
import time
from typing import Dict, List, Literal, Optional, Tuple

from src.detector import PersonDetection

SeatStatus = Literal["empty", "occupied"]
MatchMethod = Literal["overlap", "center", "bottom_center"]


@dataclass
class SeatConfig:
    """Konfigurasi ROI satu kursi dalam koordinat piksel."""

    seat_id: str
    x1: int
    y1: int
    x2: int
    y2: int


@dataclass
class SeatState:
    """Status real-time dan state debounce untuk satu kursi."""

    config: SeatConfig
    status: SeatStatus = "empty"
    raw_occupied: bool = False
    pending_status: Optional[SeatStatus] = None
    pending_since: Optional[float] = None
    last_changed_at: float = field(default_factory=time.time)


def load_seats_config(
    config_path: str = "config/seats.json",
    target_size: Optional[Tuple[int, int]] = None,
) -> List[SeatConfig]:
    """Memuat daftar ROI kursi dari file JSON dan menyesuaikan skala jika resolusi berbeda."""
    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"File konfigurasi kursi tidak ditemukan: {config_path}")

    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    ref_w = data.get("frame_width")
    ref_h = data.get("frame_height")

    scale_x = 1.0
    scale_y = 1.0
    if target_size and ref_w and ref_h:
        target_w, target_h = target_size
        scale_x = target_w / float(ref_w)
        scale_y = target_h / float(ref_h)

    seats: List[SeatConfig] = []
    for item in data.get("seats", []):
        seats.append(
            SeatConfig(
                seat_id=str(item["seat_id"]),
                x1=int(round(item["x1"] * scale_x)),
                y1=int(round(item["y1"] * scale_y)),
                x2=int(round(item["x2"] * scale_x)),
                y2=int(round(item["y2"] * scale_y)),
            )
        )
    return seats


def save_seats_config(
    seats: List[SeatConfig],
    frame_width: int,
    frame_height: int,
    config_path: str = "config/seats.json",
) -> None:
    """Menyimpan daftar ROI kursi beserta resolusi frame ke file JSON."""
    path = Path(config_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    payload = {
        "frame_width": frame_width,
        "frame_height": frame_height,
        "seats": [
            {
                "seat_id": s.seat_id,
                "x1": s.x1,
                "y1": s.y1,
                "x2": s.x2,
                "y2": s.y2,
            }
            for s in seats
        ],
    }

    with path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)


class SeatManager:
    """Mengelola pengecekan ROI kursi dan mekanisme debounce perubahan status."""

    def __init__(
        self,
        seats: List[SeatConfig],
        method: MatchMethod = "overlap",
        overlap_threshold: float = 0.25,
        occupied_debounce_sec: float = 2.5,
        empty_debounce_sec: float = 3.0,
        single_seat_per_person: bool = True,
    ) -> None:
        self.method = method
        self.overlap_threshold = overlap_threshold
        self.occupied_debounce_sec = occupied_debounce_sec
        self.empty_debounce_sec = empty_debounce_sec
        self.single_seat_per_person = single_seat_per_person
        self.states: Dict[str, SeatState] = {
            seat.seat_id: SeatState(config=seat) for seat in seats
        }

    def _match_score(self, person: PersonDetection, seat: SeatConfig) -> float:
        """Menghitung skor kecocokan orang dengan ROI kursi (0.0 jika tidak cocok)."""
        if self.method == "center":
            cx = (person.x1 + person.x2) // 2
            cy = (person.y1 + person.y2) // 2
            if seat.x1 <= cx <= seat.x2 and seat.y1 <= cy <= seat.y2:
                seat_cx = (seat.x1 + seat.x2) / 2.0
                seat_cy = (seat.y1 + seat.y2) / 2.0
                dist = ((cx - seat_cx) ** 2 + (cy - seat_cy) ** 2) ** 0.5
                return 1.0 / (1.0 + dist)
            return 0.0

        if self.method == "bottom_center":
            bx = (person.x1 + person.x2) // 2
            by = person.y2
            if seat.x1 <= bx <= seat.x2 and seat.y1 <= by <= seat.y2:
                seat_cx = (seat.x1 + seat.x2) / 2.0
                seat_by = float(seat.y2)
                dist = ((bx - seat_cx) ** 2 + (by - seat_by) ** 2) ** 0.5
                return 1.0 / (1.0 + dist)
            return 0.0

        # Default: "overlap" (rasio area irisan terhadap luas ROI kursi)
        inter_x1 = max(person.x1, seat.x1)
        inter_y1 = max(person.y1, seat.y1)
        inter_x2 = min(person.x2, seat.x2)
        inter_y2 = min(person.y2, seat.y2)

        if inter_x2 <= inter_x1 or inter_y2 <= inter_y1:
            return 0.0

        inter_area = (inter_x2 - inter_x1) * (inter_y2 - inter_y1)
        seat_area = max((seat.x2 - seat.x1) * (seat.y2 - seat.y1), 1)
        ratio = inter_area / seat_area
        return ratio if ratio >= self.overlap_threshold else 0.0

    def _compute_raw_occupancy(self, detections: List[PersonDetection]) -> Dict[str, bool]:
        """Menentukan kursi mana saja yang terdeteksi terisi pada frame saat ini."""
        raw_map: Dict[str, bool] = {seat_id: False for seat_id in self.states}

        if not self.single_seat_per_person:
            for seat_id, state in self.states.items():
                raw_map[seat_id] = any(
                    self._match_score(det, state.config) > 0.0 for det in detections
                )
            return raw_map

        # Satu orang maksimal hanya mengisi satu kursi (dengan skor kecocokan tertinggi)
        for det in detections:
            best_seat_id: Optional[str] = None
            best_score = 0.0
            for seat_id, state in self.states.items():
                score = self._match_score(det, state.config)
                if score > best_score:
                    best_score = score
                    best_seat_id = seat_id
            if best_seat_id is not None:
                raw_map[best_seat_id] = True

        return raw_map

    def update(
        self, detections: List[PersonDetection], now: Optional[float] = None
    ) -> List[Tuple[SeatState, Optional[SeatStatus]]]:
        """Memperbarui status semua kursi berdasarkan deteksi terbaru dan debounce.

        Mengembalikan daftar (SeatState, new_status) di mana new_status bernilai
        'occupied'/'empty' jika status baru saja berubah pada frame ini, atau None.
        """
        current_time = now if now is not None else time.time()
        raw_occupancy = self._compute_raw_occupancy(detections)
        updates: List[Tuple[SeatState, Optional[SeatStatus]]] = []

        for seat_id, state in self.states.items():
            raw_occupied = raw_occupancy[seat_id]
            state.raw_occupied = raw_occupied
            target_status: SeatStatus = "occupied" if raw_occupied else "empty"

            changed_to: Optional[SeatStatus] = None

            if target_status == state.status:
                state.pending_status = None
                state.pending_since = None
            else:
                if state.pending_status != target_status:
                    state.pending_status = target_status
                    state.pending_since = current_time
                else:
                    required_delay = (
                        self.occupied_debounce_sec
                        if target_status == "occupied"
                        else self.empty_debounce_sec
                    )
                    if (
                        state.pending_since is not None
                        and (current_time - state.pending_since) >= required_delay
                    ):
                        state.status = target_status
                        state.last_changed_at = current_time
                        state.pending_status = None
                        state.pending_since = None
                        changed_to = target_status

            updates.append((state, changed_to))

        return updates

    def summary(self) -> Dict[str, int]:
        total = len(self.states)
        occupied = sum(1 for s in self.states.values() if s.status == "occupied")
        empty = total - occupied
        return {
            "total": total,
            "occupied": occupied,
            "empty": empty,
        }
