from datetime import datetime
from typing import Any, Dict, List, Optional

from src.database import DatabaseManager


def format_duration(seconds: float) -> str:
    """Mengubah durasi dalam detik menjadi format yang mudah dibaca."""
    total_sec = max(int(round(seconds)), 0)
    hours, rem = divmod(total_sec, 3600)
    minutes, secs = divmod(rem, 60)

    parts: List[str] = []
    if hours > 0:
        parts.append(f"{hours} jam")
    if minutes > 0:
        parts.append(f"{minutes} menit")
    if secs > 0 or not parts:
        parts.append(f"{secs} detik")
    return " ".join(parts)


def build_occupancy_sessions(
    events: List[Dict[str, Any]],
    now: Optional[datetime] = None,
) -> List[Dict[str, Any]]:
    """Memasangkan event 'occupied' dengan 'empty' berikutnya untuk menghitung durasi terisi."""
    current_time = now or datetime.now()
    active_occupied: Dict[str, datetime] = {}
    sessions: List[Dict[str, Any]] = []

    for event in events:
        seat_code = str(event["seat_code"])
        status = str(event["status"])
        event_dt = datetime.fromisoformat(str(event["event_time"]))

        if status == "occupied":
            if seat_code not in active_occupied:
                active_occupied[seat_code] = event_dt
        elif status == "empty":
            start_dt = active_occupied.pop(seat_code, None)
            if start_dt is not None:
                duration_sec = max((event_dt - start_dt).total_seconds(), 0.0)
                sessions.append(
                    {
                        "seat_code": seat_code,
                        "start_time": start_dt.strftime("%Y-%m-%d %H:%M:%S"),
                        "end_time": event_dt.strftime("%Y-%m-%d %H:%M:%S"),
                        "duration_seconds": duration_sec,
                        "duration_text": format_duration(duration_sec),
                        "is_ongoing": False,
                    }
                )

    for seat_code, start_dt in active_occupied.items():
        duration_sec = max((current_time - start_dt).total_seconds(), 0.0)
        sessions.append(
            {
                "seat_code": seat_code,
                "start_time": start_dt.strftime("%Y-%m-%d %H:%M:%S"),
                "end_time": "Sedang Terisi",
                "duration_seconds": duration_sec,
                "duration_text": format_duration(duration_sec),
                "is_ongoing": True,
            }
        )

    sessions.sort(key=lambda item: item["start_time"], reverse=True)
    return sessions


def get_current_seat_durations(
    events: List[Dict[str, Any]],
    seat_codes: List[str],
    now: Optional[datetime] = None,
) -> Dict[str, Dict[str, Any]]:
    """Menghitung status terakhir dan durasi berjalan masing-masing kursi."""
    current_time = now or datetime.now()
    latest_by_seat: Dict[str, Dict[str, Any]] = {}

    for event in events:
        seat_code = str(event["seat_code"])
        latest_by_seat[seat_code] = {
            "status": str(event["status"]),
            "since": datetime.fromisoformat(str(event["event_time"])),
        }

    result: Dict[str, Dict[str, Any]] = {}
    for code in seat_codes:
        info = latest_by_seat.get(code)
        if info is None:
            result[code] = {
                "status": "empty",
                "since": None,
                "duration_seconds": 0.0,
                "duration_text": "Belum ada riwayat",
            }
        else:
            dur = max((current_time - info["since"]).total_seconds(), 0.0)
            result[code] = {
                "status": info["status"],
                "since": info["since"].strftime("%Y-%m-%d %H:%M:%S"),
                "duration_seconds": dur,
                "duration_text": format_duration(dur),
            }

    return result


if __name__ == "__main__":
    db = DatabaseManager()
    all_events = db.fetch_events()
    sessions = build_occupancy_sessions(all_events)

    print("=== Riwayat Penggunaan Kursi (Smart Library) ===")
    if not sessions:
        print("Belum ada riwayat sesi penggunaan kursi di database.")
    else:
        for s in sessions:
            print(
                f"Kursi {s['seat_code']:>4} | Mulai: {s['start_time']} | "
                f"Selesai: {s['end_time']:<19} | Durasi: {s['duration_text']}"
            )
