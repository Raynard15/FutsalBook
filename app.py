"""Entry point aplikasi FutsalBook."""

from flask import Flask

from database import init_db
from routes.main import main_bp


def create_app():
    """Membuat dan mengonfigurasi aplikasi Flask."""
    app = Flask(__name__)
    app.config["SECRET_KEY"] = "ganti-dengan-secret-key-untuk-produksi"

    init_db()
    app.register_blueprint(main_bp)
    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
