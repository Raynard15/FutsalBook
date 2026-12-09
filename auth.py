"""Decorator autentikasi dan otorisasi berbasis session Flask."""

from functools import wraps

from flask import flash, redirect, request, session, url_for


def login_required(view):
    """Membatasi route untuk pengguna yang sudah login."""
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if session.get("user_id") is None:
            flash("Silakan login untuk melanjutkan.", "error")
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)

    return wrapped_view


def roles_required(*allowed_roles):
    """Membatasi route untuk role tertentu setelah memeriksa login."""
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped_view(*args, **kwargs):
            if session.get("role") not in allowed_roles:
                flash("Akun Anda tidak memiliki akses ke halaman tersebut.", "error")
                return redirect(url_for("bookings.index"))
            return view(*args, **kwargs)

        return wrapped_view

    return decorator
