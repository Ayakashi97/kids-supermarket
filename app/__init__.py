import os
import logging
from pathlib import Path
from flask import Flask, render_template, request
from werkzeug.exceptions import HTTPException
from app.config import PUBLIC_SECRET_KEY, Config, load_secret_key
from app.db import db
from app.seed import prepare_database
from app.services.socket_events import socketio, register_socket_events
from app.routes.cashier import cashier_bp
from app.routes.admin import admin_bp
from app.routes.api import api_bp
from app.settings import get_setting
from app.utils import avatar, to_local

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger(__name__)


ERROR_TEXTS = {404: "Diese Seite gibt es nicht.", 413: "Die Datei ist zu groß."}


def show_error(error: HTTPException):
    """Friendly page instead of the browser-like default. Programs and missing files get the plain answer."""
    if error.code is None or error.code < 400 or request.path.startswith(("/api/", "/static/", "/socket.io/")):
        return error
    parents = request.path.startswith("/admin")
    return render_template(
        "error.html",
        text=ERROR_TEXTS.get(error.code, "Das hat nicht geklappt. Bitte nochmal versuchen."),
        shop_color=get_setting("shop_color"),
        back_url="/admin" if parents else "/terminal" if request.path.startswith("/terminal") else "/",
        back_text="Zum Eltern-Bereich" if parents else "Zurück",
    ), error.code


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Ensure required directories exist
    data_dir = app.config["DATA_FOLDER"]
    os.makedirs(data_dir, exist_ok=True)
    if app.config["SECRET_KEY"] in ("", PUBLIC_SECRET_KEY):
        app.config["SECRET_KEY"] = load_secret_key(Path(data_dir))
    for kind in ("products", "cards", "categories"):
        os.makedirs(os.path.join(app.config["UPLOAD_FOLDER"], kind), exist_ok=True)

    # Also parse database file path from URI if sqlite
    db_uri = app.config.get("SQLALCHEMY_DATABASE_URI", "")
    if db_uri.startswith("sqlite:///"):
        db_path_str = db_uri.replace("sqlite:///", "")
        db_file = Path(db_path_str)
        db_file.parent.mkdir(parents=True, exist_ok=True)

    # Initialize extensions
    db.init_app(app)
    socketio.init_app(app, cors_allowed_origins="*")

    app.add_template_filter(to_local)
    app.add_template_filter(avatar)
    app.register_error_handler(HTTPException, show_error)

    # Register blueprints
    app.register_blueprint(cashier_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(api_bp)

    # Register socket event handlers
    register_socket_events(socketio)

    # Create tables and seed data
    with app.app_context():
        prepare_database()

    logger.info("Kinder-Supermarkt app initialized successfully.")
    return app
