"""Halaman utama dan CRUD sederhana untuk data lapangan."""

import sqlite3

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from auth import login_required, roles_required
from database import get_connection

main_bp = Blueprint("main", __name__)


def _read_court_form():
    """Validasi data lapangan dari form dan kembalikan dict atau pesan error."""
    name = request.form.get("name", "").strip()
    surface_type = request.form.get("surface_type", "").strip()
    status = request.form.get("status", "tersedia").strip()

    try:
        hourly_rate = int(request.form.get("hourly_rate", ""))
    except ValueError:
        return None, "Tarif per jam harus berupa angka bulat."

    if not name or not surface_type:
        return None, "Nama lapangan dan jenis permukaan wajib diisi."
    if hourly_rate < 0:
        return None, "Tarif tidak boleh kurang dari nol."
    if status not in {"tersedia", "perawatan"}:
        return None, "Status lapangan tidak valid."

    return {
        "name": name,
        "surface_type": surface_type,
        "hourly_rate": hourly_rate,
        "status": status,
    }, None


@main_bp.get("/")
@login_required
def index():
    if session.get("role") != "owner":
        return redirect(url_for("bookings.index"))
    connection = get_connection()
    try:
        courts = connection.execute(
            "SELECT id, name, surface_type, hourly_rate, status FROM courts"
        ).fetchall()
        editing_court = None
        edit_id = request.args.get("edit", type=int)
        if edit_id is not None:
            editing_court = connection.execute(
                "SELECT id, name, surface_type, hourly_rate, status "
                "FROM courts WHERE id = ?",
                (edit_id,),
            ).fetchone()
            if editing_court is None:
                flash("Lapangan yang akan diedit tidak ditemukan.", "error")
        return render_template(
            "index.html",
            title="Manajemen Lapangan",
            courts=courts,
            editing_court=editing_court,
        )
    finally:
        connection.close()


@main_bp.post("/courts")
@roles_required("owner")
def create_court():
    court, error = _read_court_form()
    if error:
        flash(error, "error")
        return redirect(url_for("main.index"))

    connection = get_connection()
    try:
        connection.execute(
            "INSERT INTO courts (name, surface_type, hourly_rate, status) "
            "VALUES (?, ?, ?, ?)",
            (court["name"], court["surface_type"], court["hourly_rate"], court["status"]),
        )
        connection.commit()
        flash("Lapangan berhasil ditambahkan.", "success")
    except sqlite3.IntegrityError:
        connection.rollback()
        flash("Nama lapangan sudah digunakan.", "error")
    finally:
        connection.close()
    return redirect(url_for("main.index"))


@main_bp.post("/courts/<int:court_id>/update")
@roles_required("owner")
def update_court(court_id):
    court, error = _read_court_form()
    if error:
        flash(error, "error")
        return redirect(url_for("main.index", edit=court_id))

    connection = get_connection()
    try:
        cursor = connection.execute(
            "UPDATE courts SET name = ?, surface_type = ?, hourly_rate = ?, status = ? "
            "WHERE id = ?",
            (court["name"], court["surface_type"], court["hourly_rate"], court["status"], court_id),
        )
        if cursor.rowcount == 0:
            connection.rollback()
            flash("Lapangan tidak ditemukan.", "error")
        else:
            connection.commit()
            flash("Data lapangan berhasil diperbarui.", "success")
    except sqlite3.IntegrityError:
        connection.rollback()
        flash("Nama lapangan sudah digunakan.", "error")
    finally:
        connection.close()
    return redirect(url_for("main.index"))


@main_bp.post("/courts/<int:court_id>/delete")
@roles_required("owner")
def delete_court(court_id):
    connection = get_connection()
    try:
        cursor = connection.execute("DELETE FROM courts WHERE id = ?", (court_id,))
        if cursor.rowcount == 0:
            connection.rollback()
            flash("Lapangan tidak ditemukan.", "error")
        else:
            connection.commit()
            flash("Lapangan berhasil dihapus.", "success")
    except sqlite3.IntegrityError:
        connection.rollback()
        flash("Lapangan tidak bisa dihapus karena sudah memiliki booking.", "error")
    finally:
        connection.close()
    return redirect(url_for("main.index"))
