"""Koneksi SQLite dan inisialisasi tabel awal."""

import sqlite3
from pathlib import Path

DATABASE_PATH = Path(__file__).resolve().parent / "instance" / "futsalbook.db"


def get_connection():
    """Membuka koneksi SQLite; pemanggil bertanggung jawab menutupnya."""
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    """Membuat tabel booking jika belum tersedia."""
    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                booking_code TEXT NOT NULL UNIQUE,
                customer_name TEXT NOT NULL,
                field_name TEXT NOT NULL,
                booking_date TEXT NOT NULL,
                start_time TEXT NOT NULL,
                duration_hours INTEGER NOT NULL DEFAULT 1,
                status TEXT NOT NULL DEFAULT 'menunggu',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
