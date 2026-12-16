"""Historial local de colores mediante SQLite."""
import sqlite3
from pathlib import Path
from datetime import datetime


class HistoryStore:
    def __init__(self, database=None):
        self.database = Path(database) if database else Path(__file__).resolve().parents[1] / "data" / "historial.db"
        self.database.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self):
        return sqlite3.connect(self.database)

    def _init_db(self):
        with self._connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS colors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                source TEXT NOT NULL,
                name TEXT NOT NULL,
                hex TEXT NOT NULL,
                rgb TEXT NOT NULL,
                favorite INTEGER NOT NULL DEFAULT 0
            )""")

    def add(self, source, name, hex_value, rgb):
        with self._connect() as db:
            cursor = db.execute(
                "INSERT INTO colors(created_at, source, name, hex, rgb) VALUES (?, ?, ?, ?, ?)",
                (datetime.now().strftime("%d/%m/%Y %H:%M:%S"), str(source), str(name), str(hex_value), str(tuple(rgb))),
            )
            return cursor.lastrowid

    def list(self, favorites_only=False, limit=500):
        query = "SELECT id, created_at, source, name, hex, rgb, favorite FROM colors"
        if favorites_only:
            query += " WHERE favorite = 1"
        query += " ORDER BY id DESC LIMIT ?"
        with self._connect() as db:
            return db.execute(query, (int(limit),)).fetchall()

    def toggle_favorite(self, color_id):
        with self._connect() as db:
            db.execute("UPDATE colors SET favorite = CASE favorite WHEN 1 THEN 0 ELSE 1 END WHERE id = ?", (int(color_id),))

    def delete(self, color_id):
        with self._connect() as db:
            db.execute("DELETE FROM colors WHERE id = ?", (int(color_id),))

    def clear(self):
        with self._connect() as db:
            db.execute("DELETE FROM colors")
