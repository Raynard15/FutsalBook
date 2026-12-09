"""Koneksi SQLite dan skema awal FutsalBook."""

import sqlite3
from pathlib import Path

DATABASE_PATH = Path(__file__).resolve().parent / "instance" / "futsalbook.db"


def get_connection():
    """Membuka koneksi SQLite dengan row berbentuk seperti dictionary."""
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def _table_exists(connection, table_name):
    row = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
        (table_name,),
    ).fetchone()
    return row is not None


def _booking_columns(connection):
    return {
        row["name"]
        for row in connection.execute("PRAGMA table_info(bookings)").fetchall()
    }


def _create_bookings_table(connection, table_name="bookings"):
    connection.execute(
        f"""
        CREATE TABLE {table_name} (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            booking_code TEXT NOT NULL UNIQUE,
            customer_name TEXT NOT NULL,
            court_id INTEGER NOT NULL,
            booking_date TEXT NOT NULL,
            start_time TEXT NOT NULL,
            duration_hours INTEGER NOT NULL DEFAULT 1 CHECK (duration_hours > 0),
            status TEXT NOT NULL DEFAULT 'menunggu'
                CHECK (status IN ('menunggu', 'dikonfirmasi', 'selesai', 'dibatalkan')),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (court_id) REFERENCES courts(id)
                ON UPDATE CASCADE ON DELETE RESTRICT
        )
        """
    )


def _migrate_legacy_bookings(connection):
    """Pindahkan field_name lama menjadi relasi ke tabel courts."""
    connection.execute(
        """
        INSERT INTO courts (name)
        SELECT DISTINCT field_name FROM bookings
        WHERE field_name IS NOT NULL AND TRIM(field_name) != ''
        AND field_name NOT IN (SELECT name FROM courts)
        """
    )
    connection.execute("DROP TABLE IF EXISTS bookings_new")
    _create_bookings_table(connection, "bookings_new")
    connection.execute(
        """
        INSERT INTO bookings_new (
            id, booking_code, customer_name, court_id, booking_date,
            start_time, duration_hours, status, created_at
        )
        SELECT b.id, b.booking_code, b.customer_name, c.id, b.booking_date,
               b.start_time, b.duration_hours, b.status, b.created_at
        FROM bookings AS b
        JOIN courts AS c ON c.name = b.field_name
        """
    )
    connection.execute("DROP TABLE bookings")
    connection.execute("ALTER TABLE bookings_new RENAME TO bookings")


def init_db():
    """Membuat tabel courts dan bookings; migrasikan skema starter lama jika perlu."""
    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS courts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                surface_type TEXT NOT NULL DEFAULT 'Vinyl',
                hourly_rate INTEGER NOT NULL DEFAULT 100000 CHECK (hourly_rate >= 0),
                status TEXT NOT NULL DEFAULT 'tersedia'
                    CHECK (status IN ('tersedia', 'perawatan')),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('owner', 'kasir')),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        if not _table_exists(connection, "bookings"):
            _create_bookings_table(connection)
        elif "court_id" not in _booking_columns(connection):
            _migrate_legacy_bookings(connection)

        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_bookings_schedule "
            "ON bookings (booking_date, start_time)"
        )
