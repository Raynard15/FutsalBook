"""Route booking, pencarian/pengurutan, dan monitoring antrian."""

import secrets
import sqlite3
from datetime import date, time

from flask import Blueprint, flash, redirect, render_template, request, url_for

from auth import roles_required
from algorithms.searching import linear_search_all
from algorithms.sorting import merge_sort
from data_structures.bst import BinarySearchTree
from data_structures.queue import Queue
from database import get_connection

bookings_bp = Blueprint("bookings", __name__)

BOOKING_SELECT = """
    SELECT b.id, b.booking_code, b.customer_name, b.court_id, c.name AS court_name,
           c.hourly_rate, b.booking_date, b.start_time, b.duration_hours,
           b.status, b.created_at,
           c.hourly_rate * b.duration_hours AS total_price
    FROM bookings AS b
    JOIN courts AS c ON c.id = b.court_id
"""


def _load_waiting_queue(connection):
    """Bangun ulang Queue FIFO dari booking menunggu di SQLite."""
    rows = connection.execute(
        BOOKING_SELECT + " WHERE b.status = 'menunggu' "
        "ORDER BY b.created_at ASC, b.id ASC"
    ).fetchall()
    queue = Queue()
    for row in rows:
        queue.enqueue(dict(row))
    return queue


def _has_overlap(connection, court_id, booking_date, start_time, duration_hours,
                 statuses=("dikonfirmasi", "menunggu"), exclude_id=None):
    """Periksa irisan rentang waktu pada lapangan dan tanggal yang sama."""
    placeholders = ", ".join("?" for _ in statuses)
    sql = (
        "SELECT id, start_time, duration_hours FROM bookings "
        f"WHERE court_id = ? AND booking_date = ? AND status IN ({placeholders})"
    )
    params = [court_id, booking_date, *statuses]
    if exclude_id is not None:
        sql += " AND id != ?"
        params.append(exclude_id)

    requested_start = time.fromisoformat(start_time)
    requested_start_minute = requested_start.hour * 60 + requested_start.minute
    requested_end_minute = requested_start_minute + duration_hours * 60
    for row in connection.execute(sql, params).fetchall():
        existing_start = time.fromisoformat(row["start_time"])
        existing_start_minute = existing_start.hour * 60 + existing_start.minute
        existing_end_minute = existing_start_minute + row["duration_hours"] * 60
        if requested_start_minute < existing_end_minute and existing_start_minute < requested_end_minute:
            return True
    return False


def _build_booking_index(connection):
    """Sinkronkan indeks BST dari tabel booking dan hitung biaya pembentukannya."""
    tree = BinarySearchTree()
    build_comparisons = 0
    rows = connection.execute(BOOKING_SELECT).fetchall()
    records = [dict(row) for row in rows]
    for record in records:
        build_comparisons += tree.insert(record["booking_code"], record)
    return tree, records, build_comparisons


@bookings_bp.get("/bookings")
@roles_required("owner", "kasir")
def index():
    connection = get_connection()
    try:
        tree, all_bookings, index_comparisons = _build_booking_index(connection)
        edit_id = request.args.get("edit", type=int)
        editing_booking = next(
            (item for item in all_bookings if item["id"] == edit_id), None
        ) if edit_id is not None else None
        if editing_booking and editing_booking["status"] not in {"menunggu", "dikonfirmasi"}:
            editing_booking = None
        editing_court_id = editing_booking["court_id"] if editing_booking else -1
        courts = connection.execute(
            "SELECT id, name, hourly_rate, status FROM courts "
            "WHERE status = 'tersedia' OR id = ?",
            (editing_court_id,),
        ).fetchall()
        query = request.args.get("q", "").strip()
        sort_by = request.args.get("sort", "schedule")
        direction = request.args.get("direction", "asc")
        search_comparisons = 0
        search_method = "Belum digunakan"

        if query:
            if query.upper().startswith("FB-"):
                match, search_comparisons = tree.search(query.upper())
                visible_bookings = [match] if match else []
                search_method = "BST"
            else:
                matched_indexes, search_comparisons = linear_search_all(
                    all_bookings,
                    query.casefold(),
                    key=lambda item: item["customer_name"].casefold(),
                    match=lambda name, needle: needle in name,
                )
                visible_bookings = [all_bookings[i] for i in matched_indexes]
                search_method = "Linear Search"
        else:
            visible_bookings = all_bookings

        sort_keys = {
            "schedule": lambda item: (item["booking_date"], item["start_time"]),
            "price": lambda item: item["total_price"],
            "name": lambda item: item["customer_name"].casefold(),
        }
        if sort_by not in sort_keys:
            sort_by = "schedule"
        if direction not in {"asc", "desc"}:
            direction = "asc"
        sort_stats = {"comparisons": 0, "steps": 0}
        visible_bookings = merge_sort(
            visible_bookings,
            key=sort_keys[sort_by],
            stats=sort_stats,
            reverse=direction == "desc",
        )

        waiting_queue = _load_waiting_queue(connection)
        return render_template(
            "bookings.html",
            title="Booking",
            courts=courts,
            editing_booking=editing_booking,
            today=date.today().isoformat(),
            bookings=visible_bookings,
            query=query,
            sort_by=sort_by,
            direction=direction,
            search_method=search_method,
            search_comparisons=search_comparisons,
            index_comparisons=index_comparisons,
            sort_stats=sort_stats,
            waiting_count=len(waiting_queue),
        )
    finally:
        connection.close()


@bookings_bp.post("/bookings")
@roles_required("owner", "kasir")
def create():
    customer_name = request.form.get("customer_name", "").strip()
    raw_court_id = request.form.get("court_id", "")
    booking_date = request.form.get("booking_date", "").strip()
    start_time = request.form.get("start_time", "").strip()

    try:
        court_id = int(raw_court_id)
        duration_hours = int(request.form.get("duration_hours", ""))
        parsed_date = date.fromisoformat(booking_date)
        parsed_start = time.fromisoformat(start_time)
    except (ValueError, TypeError):
        flash("Periksa kembali lapangan, tanggal, jam, dan durasi booking.", "error")
        return redirect(url_for("bookings.index"))

    start_minute = parsed_start.hour * 60 + parsed_start.minute
    if not customer_name or duration_hours < 1 or duration_hours > 12:
        flash("Nama wajib diisi dan durasi harus antara 1 sampai 12 jam.", "error")
        return redirect(url_for("bookings.index"))
    if parsed_date < date.today():
        flash("Tanggal booking tidak boleh berada di masa lalu.", "error")
        return redirect(url_for("bookings.index"))
    if parsed_start.minute % 30 != 0 or start_minute + duration_hours * 60 > 24 * 60:
        flash("Jam mulai harus berinterval 30 menit dan booking harus selesai hari itu.", "error")
        return redirect(url_for("bookings.index"))

    connection = get_connection()
    try:
        court = connection.execute(
            "SELECT id, name FROM courts WHERE id = ? AND status = 'tersedia'",
            (court_id,),
        ).fetchone()
        if court is None:
            flash("Lapangan tidak ditemukan atau sedang dalam perawatan.", "error")
            return redirect(url_for("bookings.index"))

        queue = _load_waiting_queue(connection)
        is_waiting = _has_overlap(
            connection, court_id, booking_date, start_time, duration_hours
        )
        status = "menunggu" if is_waiting else "dikonfirmasi"
        booking_code = f"FB-{booking_date.replace('-', '')}-{secrets.token_hex(3).upper()}"
        cursor = connection.execute(
            """
            INSERT INTO bookings (
                booking_code, customer_name, court_id, booking_date,
                start_time, duration_hours, status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, strftime('%Y-%m-%d %H:%M:%f', 'now'))
            """,
            (booking_code, customer_name, court_id, booking_date,
             start_time, duration_hours, status),
        )
        booking_id = cursor.lastrowid
        if is_waiting:
            queue.enqueue({"id": booking_id, "booking_code": booking_code})
            queue_position = len(queue)
        connection.commit()
        if is_waiting:
            flash(
                f"Slot bertabrakan; booking masuk antrian ke-{queue_position} "
                f"(kode {booking_code}).",
                "success",
            )
        else:
            flash(f"Booking dikonfirmasi. Kode booking: {booking_code}.", "success")
    except sqlite3.IntegrityError:
        connection.rollback()
        flash("Booking gagal disimpan. Silakan coba lagi.", "error")
    finally:
        connection.close()
    return redirect(url_for("bookings.index"))


@bookings_bp.post("/bookings/<int:booking_id>/update")
@roles_required("owner", "kasir")
def update(booking_id):
    customer_name = request.form.get("customer_name", "").strip()
    try:
        court_id = int(request.form.get("court_id", ""))
        duration_hours = int(request.form.get("duration_hours", ""))
        booking_date = date.fromisoformat(request.form.get("booking_date", "")).isoformat()
        parsed_start = time.fromisoformat(request.form.get("start_time", ""))
    except (ValueError, TypeError):
        flash("Periksa kembali lapangan, tanggal, jam, dan durasi booking.", "error")
        return redirect(url_for("bookings.index", edit=booking_id))

    start_time = parsed_start.strftime("%H:%M")
    start_minute = parsed_start.hour * 60 + parsed_start.minute
    if not customer_name or duration_hours < 1 or duration_hours > 12:
        flash("Nama wajib diisi dan durasi harus antara 1 sampai 12 jam.", "error")
        return redirect(url_for("bookings.index", edit=booking_id))
    if date.fromisoformat(booking_date) < date.today():
        flash("Tanggal booking tidak boleh berada di masa lalu.", "error")
        return redirect(url_for("bookings.index", edit=booking_id))
    if parsed_start.minute % 30 != 0 or start_minute + duration_hours * 60 > 24 * 60:
        flash("Jam mulai harus berinterval 30 menit dan booking harus selesai hari itu.", "error")
        return redirect(url_for("bookings.index", edit=booking_id))

    connection = get_connection()
    try:
        current = connection.execute(
            "SELECT id, status FROM bookings WHERE id = ?", (booking_id,)
        ).fetchone()
        court = connection.execute(
            "SELECT id FROM courts WHERE id = ? AND status = 'tersedia'", (court_id,)
        ).fetchone()
        if current is None or current["status"] not in {"menunggu", "dikonfirmasi"}:
            flash("Booking tidak ditemukan atau sudah tidak dapat diubah.", "error")
            return redirect(url_for("bookings.index"))
        if court is None:
            flash("Lapangan tidak ditemukan atau sedang dalam perawatan.", "error")
            return redirect(url_for("bookings.index", edit=booking_id))

        conflict = _has_overlap(
            connection,
            court_id,
            booking_date,
            start_time,
            duration_hours,
            exclude_id=booking_id,
        )
        if conflict:
            new_status = "menunggu"
        elif current["status"] == "menunggu":
            new_status = "dikonfirmasi"
        else:
            new_status = "dikonfirmasi"

        if current["status"] == "dikonfirmasi" and new_status == "menunggu":
            connection.execute(
                """UPDATE bookings SET customer_name = ?, court_id = ?, booking_date = ?,
                   start_time = ?, duration_hours = ?, status = ?,
                   created_at = strftime('%Y-%m-%d %H:%M:%f', 'now') WHERE id = ?""",
                (customer_name, court_id, booking_date, start_time, duration_hours,
                 new_status, booking_id),
            )
        else:
            connection.execute(
                """UPDATE bookings SET customer_name = ?, court_id = ?, booking_date = ?,
                   start_time = ?, duration_hours = ?, status = ? WHERE id = ?""",
                (customer_name, court_id, booking_date, start_time, duration_hours,
                 new_status, booking_id),
            )
        connection.commit()
        if new_status == "menunggu":
            flash("Perubahan disimpan. Slot bentrok, booking tetap dalam antrian.", "success")
        else:
            flash("Booking berhasil diperbarui.", "success")
    finally:
        connection.close()
    return redirect(url_for("bookings.index"))


@bookings_bp.post("/bookings/<int:booking_id>/cancel")
@roles_required("owner", "kasir")
def cancel(booking_id):
    connection = get_connection()
    try:
        cursor = connection.execute(
            "UPDATE bookings SET status = 'dibatalkan' "
            "WHERE id = ? AND status IN ('menunggu', 'dikonfirmasi')",
            (booking_id,),
        )
        if cursor.rowcount:
            connection.commit()
            flash("Booking dibatalkan.", "success")
        else:
            connection.rollback()
            flash("Booking tidak ditemukan atau tidak dapat dibatalkan.", "error")
    finally:
        connection.close()
    return redirect(url_for("bookings.index"))


@bookings_bp.post("/bookings/<int:booking_id>/complete")
@roles_required("owner", "kasir")
def complete(booking_id):
    connection = get_connection()
    try:
        cursor = connection.execute(
            "UPDATE bookings SET status = 'selesai' "
            "WHERE id = ? AND status = 'dikonfirmasi'",
            (booking_id,),
        )
        if cursor.rowcount:
            connection.commit()
            flash("Booking ditandai selesai.", "success")
        else:
            connection.rollback()
            flash("Hanya booking terkonfirmasi yang dapat ditandai selesai.", "error")
    finally:
        connection.close()
    return redirect(url_for("bookings.index"))


@bookings_bp.get("/monitoring")
@roles_required("owner", "kasir")
def monitoring():
    connection = get_connection()
    try:
        queue = _load_waiting_queue(connection)
        queue_items = queue.to_list()
        stats = connection.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM courts) AS court_count,
                (SELECT COUNT(*) FROM bookings) AS booking_count,
                (SELECT COALESCE(SUM(c.hourly_rate * b.duration_hours), 0)
                 FROM bookings b JOIN courts c ON c.id = b.court_id
                 WHERE b.status IN ('dikonfirmasi', 'selesai')) AS estimated_income
            """
        ).fetchone()
        return render_template(
            "monitoring.html",
            title="Monitoring Antrian",
            queue_items=queue_items,
            next_booking=queue.peek(),
            stats=stats,
        )
    finally:
        connection.close()


@bookings_bp.post("/monitoring/approve-next")
@roles_required("owner", "kasir")
def approve_next():
    connection = get_connection()
    try:
        queue = _load_waiting_queue(connection)
        booking = queue.peek()
        if booking is None:
            flash("Belum ada booking dalam antrian.", "error")
            return redirect(url_for("bookings.monitoring"))

        court = connection.execute(
            "SELECT status FROM courts WHERE id = ?", (booking["court_id"],)
        ).fetchone()
        if court is None or court["status"] != "tersedia":
            flash("Lapangan booking terdepan sedang tidak tersedia.", "error")
            return redirect(url_for("bookings.monitoring"))
        if _has_overlap(
            connection,
            booking["court_id"],
            booking["booking_date"],
            booking["start_time"],
            booking["duration_hours"],
            statuses=("dikonfirmasi",),
            exclude_id=booking["id"],
        ):
            flash(
                "Slot booking terdepan masih bentrok dengan booking aktif. "
                "Batalkan booking aktif atau tolak item antrian ini.",
                "error",
            )
            return redirect(url_for("bookings.monitoring"))

        queue.dequeue()
        connection.execute(
            "UPDATE bookings SET status = 'dikonfirmasi' WHERE id = ?",
            (booking["id"],),
        )
        connection.commit()
        flash(f"Booking {booking['booking_code']} disetujui dari antrian.", "success")
    finally:
        connection.close()
    return redirect(url_for("bookings.monitoring"))


@bookings_bp.post("/monitoring/reject-next")
@roles_required("owner", "kasir")
def reject_next():
    connection = get_connection()
    try:
        queue = _load_waiting_queue(connection)
        booking = queue.dequeue() if not queue.is_empty() else None
        if booking is None:
            flash("Belum ada booking dalam antrian.", "error")
        else:
            connection.execute(
                "UPDATE bookings SET status = 'dibatalkan' WHERE id = ?",
                (booking["id"],),
            )
            connection.commit()
            flash(f"Booking {booking['booking_code']} ditolak.", "success")
    finally:
        connection.close()
    return redirect(url_for("bookings.monitoring"))


@bookings_bp.get("/reports")
@roles_required("owner", "kasir")
def reports():
    today = date.today()
    first_day = today.replace(day=1)
    raw_start = request.args.get("date_from", first_day.isoformat())
    raw_end = request.args.get("date_to", today.isoformat())
    try:
        date_from = date.fromisoformat(raw_start)
        date_to = date.fromisoformat(raw_end)
        if date_to < date_from:
            raise ValueError("tanggal akhir sebelum tanggal mulai")
    except ValueError:
        flash("Rentang tanggal laporan tidak valid.", "error")
        date_from = first_day
        date_to = today

    connection = get_connection()
    try:
        rows = connection.execute(
            BOOKING_SELECT + " WHERE b.booking_date BETWEEN ? AND ?",
            (date_from.isoformat(), date_to.isoformat()),
        ).fetchall()
        sort_stats = {"comparisons": 0, "steps": 0}
        report_bookings = merge_sort(
            [dict(row) for row in rows],
            key=lambda item: (item["booking_date"], item["start_time"]),
            stats=sort_stats,
        )
        counts = {"menunggu": 0, "dikonfirmasi": 0, "selesai": 0, "dibatalkan": 0}
        realized_income = 0
        active_estimate = 0
        for booking in report_bookings:
            counts[booking["status"]] += 1
            if booking["status"] == "selesai":
                realized_income += booking["total_price"]
            elif booking["status"] == "dikonfirmasi":
                active_estimate += booking["total_price"]
        court_count = connection.execute("SELECT COUNT(*) FROM courts").fetchone()[0]
        return render_template(
            "reports.html",
            title="Laporan Booking",
            bookings=report_bookings,
            date_from=date_from.isoformat(),
            date_to=date_to.isoformat(),
            counts=counts,
            total_bookings=len(report_bookings),
            court_count=court_count,
            realized_income=realized_income,
            active_estimate=active_estimate,
            sort_stats=sort_stats,
        )
    finally:
        connection.close()
