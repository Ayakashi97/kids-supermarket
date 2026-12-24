import os
import logging
from pathlib import Path
from flask import Flask
from app.config import PUBLIC_SECRET_KEY, Config, load_secret_key
from app.db import db
from app.seed import seed_default_products, seed_settings_from_env, upgrade_data
from app.services.socket_events import socketio, register_socket_events
from app.routes.cashier import cashier_bp
from app.routes.admin import admin_bp
from app.routes.api import api_bp
from app.settings import get_setting
from app.utils import to_local

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger(__name__)


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Ensure required directories exist
    data_dir = os.path.join(app.root_path, "data")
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

    # Register blueprints
    app.register_blueprint(cashier_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(api_bp)

    # Register socket event handlers
    register_socket_events(socketio)

    # Create tables and seed data
    with app.app_context():
        db.create_all()

        # New columns need NULL or a default: version 1 keeps writing to the same database
        for table, column, ddl in (
            ("cards", "pin", "VARCHAR(10)"),
            ("transactions", "signature_data", "TEXT"),
            ("products", "nfc_uid", "VARCHAR(50)"),
            ("products", "category_id", "INTEGER REFERENCES categories(id)"),
            ("products", "sort_order", "INTEGER NOT NULL DEFAULT 0"),
            ("categories", "color", "VARCHAR(7)"),
            ("categories", "image_path", "VARCHAR(255)"),
        ):
            if column not in {c["name"] for c in db.inspect(db.engine).get_columns(table)}:
                db.session.execute(db.text(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}"))
                db.session.commit()
                logger.info("Migrated SQLite schema: added %s.%s column.", table, column)

        seed_default_products()
        seed_settings_from_env()
        upgrade_data()

        # Update app.config['DEV_MODE'] based on DB setting
        try:
            db_dev_mode = get_setting("dev_mode")
            app.config['DEV_MODE'] = db_dev_mode.lower() in ("true", "1", "yes")
            logger.info("Runtime DEV_MODE set to %s from database", app.config['DEV_MODE'])
        except Exception as e:
            logger.error("Failed to load dev_mode from DB: %s", e)

    logger.info("Kinder-Supermarkt app initialized successfully.")
    return app
