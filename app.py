"""Entry point aplikasi FutsalBook."""

import os
import secrets

from flask import Flask

from database import init_db
from routes.auth import auth_bp
from routes.bookings import bookings_bp
from routes.main import main_bp


def create_app():
    """Membuat dan mengonfigurasi aplikasi Flask."""
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("FUTSALBOOK_SECRET_KEY") or secrets.token_hex(32)
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

    init_db()
    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(bookings_bp)
    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
