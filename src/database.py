from contextlib import contextmanager
from datetime import datetime
import json
from pathlib import Path
import sqlite3
from typing import Any, Dict, Iterator, List, Optional

from src.seat_manager import SeatConfig, SeatStatus


class DatabaseManager:
    """Mengelola penyimpanan data kursi dan riwayat perubahan status di SQLite."""

    def __init__(self, db_path: str = "data/smart_library.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_tables()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_tables(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS seats (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    seat_code TEXT UNIQUE NOT NULL,
                    roi_coordinates TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS seat_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    seat_id INTEGER NOT NULL,
                    status TEXT NOT NULL CHECK(status IN ('occupied', 'empty')),
                    event_time TEXT NOT NULL,
                    FOREIGN KEY(seat_id) REFERENCES seats(id)
                );
                """
            )

    def sync_seats(self, seats: List[SeatConfig]) -> Dict[str, int]:
        """Menyimpan atau memperbarui daftar kursi ke tabel seats dan mengembalikan map seat_code -> id."""
        now_iso = datetime.now().isoformat(timespec="seconds")
        seat_ids: Dict[str, int] = {}

        with self._connect() as conn:
            for seat in seats:
                coords_json = json.dumps(
                    {"x1": seat.x1, "y1": seat.y1, "x2": seat.x2, "y2": seat.y2}
                )
                row = conn.execute(
                    "SELECT id FROM seats WHERE seat_code = ?;", (seat.seat_id,)
                ).fetchone()

                if row is None:
                    cursor = conn.execute(
                        """
                        INSERT INTO seats (seat_code, roi_coordinates, created_at)
                        VALUES (?, ?, ?);
                        """,
                        (seat.seat_id, coords_json, now_iso),
                    )
                    seat_ids[seat.seat_id] = int(cursor.lastrowid)
                else:
                    conn.execute(
                        "UPDATE seats SET roi_coordinates = ? WHERE id = ?;",
                        (coords_json, int(row["id"])),
                    )
                    seat_ids[seat.seat_id] = int(row["id"])

        return seat_ids

    def record_event(
        self,
        seat_code: str,
        status: SeatStatus,
        event_time: Optional[datetime] = None,
    ) -> bool:
        """Mencatat perubahan status kursi ke seat_events.

        Mengembalikan True jika event disimpan, atau False jika status sama dengan event terakhir.
        """
        ts = (event_time or datetime.now()).isoformat(timespec="seconds")

        with self._connect() as conn:
            seat_row = conn.execute(
                "SELECT id FROM seats WHERE seat_code = ?;", (seat_code,)
            ).fetchone()
            if seat_row is None:
                raise ValueError(f"Kursi '{seat_code}' belum terdaftar di tabel seats.")

            seat_id = int(seat_row["id"])
            last_row = conn.execute(
                """
                SELECT status FROM seat_events
                WHERE seat_id = ?
                ORDER BY event_time DESC, id DESC
                LIMIT 1;
                """,
                (seat_id,),
            ).fetchone()

            if last_row is not None and last_row["status"] == status:
                return False

            conn.execute(
                """
                INSERT INTO seat_events (seat_id, status, event_time)
                VALUES (?, ?, ?);
                """,
                (seat_id, status, ts),
            )
            return True

    def fetch_events(self, seat_code: Optional[str] = None) -> List[Dict[str, Any]]:
        """Mengambil daftar event perubahan status yang diurutkan kronologis."""
        query = """
            SELECT
                e.id,
                s.seat_code,
                e.status,
                e.event_time
            FROM seat_events e
            JOIN seats s ON s.id = e.seat_id
        """
        params: List[Any] = []
        if seat_code is not None:
            query += " WHERE s.seat_code = ?"
            params.append(seat_code)

        query += " ORDER BY e.event_time ASC, e.id ASC;"

        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()

        return [dict(row) for row in rows]

    def fetch_seats(self) -> List[Dict[str, Any]]:
        """Mengambil semua data kursi yang tersimpan di database."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id, seat_code, roi_coordinates, created_at FROM seats ORDER BY seat_code ASC;"
            ).fetchall()
        return [dict(row) for row in rows]
