from datetime import datetime, timedelta
from pathlib import Path
import tempfile
import unittest

from src.database import DatabaseManager
from src.history import build_occupancy_sessions, format_duration, get_current_seat_durations
from src.seat_manager import SeatConfig


class TestDatabaseAndHistory(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.temp_dir.name) / "test_smart_library.db")
        self.db = DatabaseManager(self.db_path)
        self.seats = [
            SeatConfig("A1", 10, 10, 50, 50),
            SeatConfig("A2", 60, 10, 100, 50),
        ]
        self.db.sync_seats(self.seats)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_record_only_status_changes(self) -> None:
        t0 = datetime(2026, 12, 27, 10, 0, 0)
        self.assertTrue(self.db.record_event("A1", "occupied", t0))
        # Status sama tidak boleh disimpan ulang
        self.assertFalse(self.db.record_event("A1", "occupied", t0 + timedelta(seconds=5)))
        self.assertTrue(self.db.record_event("A1", "empty", t0 + timedelta(minutes=15)))

        events = self.db.fetch_events("A1")
        self.assertEqual(len(events), 2)
        self.assertEqual([e["status"] for e in events], ["occupied", "empty"])

    def test_build_occupancy_sessions_and_durations(self) -> None:
        t0 = datetime(2026, 12, 27, 10, 0, 0)
        self.db.record_event("A1", "occupied", t0)
        self.db.record_event("A1", "empty", t0 + timedelta(hours=1, minutes=15))
        self.db.record_event("A2", "occupied", t0 + timedelta(minutes=20))

        events = self.db.fetch_events()
        now = t0 + timedelta(hours=1, minutes=30)
        sessions = build_occupancy_sessions(events, now=now)

        self.assertEqual(len(sessions), 2)
        by_seat = {s["seat_code"]: s for s in sessions}

        self.assertFalse(by_seat["A1"]["is_ongoing"])
        self.assertEqual(by_seat["A1"]["duration_text"], "1 jam 15 menit")

        self.assertTrue(by_seat["A2"]["is_ongoing"])
        self.assertEqual(by_seat["A2"]["end_time"], "Sedang Terisi")
        self.assertEqual(by_seat["A2"]["duration_text"], "1 jam 10 menit")

        current = get_current_seat_durations(events, ["A1", "A2"], now=now)
        self.assertEqual(current["A1"]["status"], "empty")
        self.assertEqual(current["A1"]["duration_text"], "15 menit")
        self.assertEqual(current["A2"]["status"], "occupied")
        self.assertEqual(current["A2"]["duration_text"], "1 jam 10 menit")

    def test_format_duration(self) -> None:
        self.assertEqual(format_duration(45), "45 detik")
        self.assertEqual(format_duration(125), "2 menit 5 detik")
        self.assertEqual(format_duration(4500), "1 jam 15 menit")


if __name__ == "__main__":
    unittest.main()
