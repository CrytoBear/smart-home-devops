"""SQLite storage for readings and alerts."""

import sqlite3
from contextlib import closing

KEEP_PER_ROOM = 500  # older readings are removed so the file stays small

SCHEMA = """
CREATE TABLE IF NOT EXISTS readings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    room_id TEXT NOT NULL,
    temperature REAL NOT NULL,
    humidity REAL NOT NULL,
    fan TEXT NOT NULL,
    source TEXT NOT NULL,
    created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_readings_room ON readings (room_id, id);
CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    room_id TEXT NOT NULL,
    temperature REAL NOT NULL,
    created_at REAL NOT NULL
);
"""


class Storage:
    def __init__(self, path):
        self.path = path
        with closing(self._connect()) as db, db:
            db.executescript(SCHEMA)

    def _connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        return db

    def _query(self, sql, args=()):
        with closing(self._connect()) as db:
            return [dict(row) for row in db.execute(sql, args)]

    def add_reading(self, room_id, reading, now):
        with closing(self._connect()) as db, db:
            db.execute(
                "INSERT INTO readings (room_id, temperature, humidity, fan, source, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (
                    room_id,
                    reading["temperature"],
                    reading["humidity"],
                    reading["fan"],
                    reading["source"],
                    now,
                ),
            )
            db.execute(
                "DELETE FROM readings WHERE room_id = ? AND id NOT IN "
                "(SELECT id FROM readings WHERE room_id = ? ORDER BY id DESC LIMIT ?)",
                (room_id, room_id, KEEP_PER_ROOM),
            )

    def latest(self, room_id):
        rows = self.history(room_id, 1)
        return rows[0] if rows else None

    def history(self, room_id, limit):
        """Newest `limit` readings, returned oldest first for the chart."""
        rows = self._query(
            "SELECT temperature, humidity, fan, source, created_at FROM readings "
            "WHERE room_id = ? ORDER BY id DESC LIMIT ?",
            (room_id, limit),
        )
        return rows[::-1]

    def add_alert(self, room_id, temperature, now):
        with closing(self._connect()) as db, db:
            db.execute(
                "INSERT INTO alerts (room_id, temperature, created_at) VALUES (?, ?, ?)",
                (room_id, temperature, now),
            )

    def alerts(self, limit):
        return self._query(
            "SELECT room_id, temperature, created_at FROM alerts ORDER BY id DESC LIMIT ?",
            (limit,),
        )
