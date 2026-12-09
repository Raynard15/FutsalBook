"""Login, logout, dan setup awal akun Owner/Kasir."""

import re
import sqlite3

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from database import get_connection

auth_bp = Blueprint("auth", __name__)
USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_.-]{3,30}$")


def _has_users(connection):
    return connection.execute("SELECT 1 FROM users LIMIT 1").fetchone() is not None


@auth_bp.route("/setup", methods=("GET", "POST"))
def setup():
    """Buat akun awal sekali saja sebelum aplikasi dipakai."""
    connection = get_connection()
    try:
        if _has_users(connection):
            return redirect(url_for("auth.login"))

        if request.method == "POST":
            owner_username = request.form.get("owner_username", "").strip()
            owner_password = request.form.get("owner_password", "")
            cashier_username = request.form.get("cashier_username", "").strip()
            cashier_password = request.form.get("cashier_password", "")

            usernames_valid = all(
                USERNAME_PATTERN.fullmatch(username)
                for username in (owner_username, cashier_username)
            )
            if not usernames_valid:
                flash("Username harus 3–30 karakter: huruf, angka, titik, garis, atau underscore.", "error")
            elif owner_username.casefold() == cashier_username.casefold():
                flash("Username Owner dan Kasir harus berbeda.", "error")
            elif len(owner_password) < 8 or len(cashier_password) < 8:
                flash("Kedua password harus memiliki minimal 8 karakter.", "error")
            else:
                try:
                    connection.execute("BEGIN IMMEDIATE")
                    if _has_users(connection):
                        connection.rollback()
                        return redirect(url_for("auth.login"))
                    connection.executemany(
                        "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
                        [
                            (owner_username, generate_password_hash(owner_password), "owner"),
                            (cashier_username, generate_password_hash(cashier_password), "kasir"),
                        ],
                    )
                    connection.commit()
                    flash("Akun Owner dan Kasir berhasil dibuat. Silakan login.", "success")
                    return redirect(url_for("auth.login"))
                except sqlite3.IntegrityError:
                    connection.rollback()
                    flash("Username sudah digunakan. Gunakan username lain.", "error")

        return render_template("setup.html", title="Setup Akun")
    finally:
        connection.close()


@auth_bp.route("/login", methods=("GET", "POST"))
def login():
    connection = get_connection()
    try:
        if not _has_users(connection):
            return redirect(url_for("auth.setup"))

        if request.method == "POST":
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            user = connection.execute(
                "SELECT id, username, password_hash, role FROM users WHERE username = ?",
                (username,),
            ).fetchone()

            if user is None or not check_password_hash(user["password_hash"], password):
                flash("Username atau password tidak sesuai.", "error")
            else:
                session.clear()
                session["user_id"] = user["id"]
                session["username"] = user["username"]
                session["role"] = user["role"]
                target = request.form.get("next", "")
                if target.startswith("/") and not target.startswith("//"):
                    return redirect(target)
                if user["role"] == "owner":
                    return redirect(url_for("main.index"))
                return redirect(url_for("bookings.index"))

        return render_template(
            "login.html",
            title="Login",
            next=request.form.get("next", request.args.get("next", "")),
        )
    finally:
        connection.close()


@auth_bp.post("/logout")
def logout():
    session.clear()
    flash("Anda berhasil logout.", "success")
    return redirect(url_for("auth.login"))
