import os
import logging
from pathlib import Path
from flask import Flask
from app.config import Config
from app.db import db
from app.seed import seed_default_products, seed_settings_from_env
from app.services.socket_events import socketio, register_socket_events
from app.routes.cashier import cashier_bp
from app.routes.admin import admin_bp
from app.routes.api import api_bp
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
    os.makedirs(os.path.join(app.root_path, "static", "images", "products"), exist_ok=True)
    os.makedirs(os.path.join(app.root_path, "static", "images", "cards"), exist_ok=True)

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
        
        # Check and add missing columns for lightweight SQLite schema updates
        try:
            db.session.execute(db.text("ALTER TABLE cards ADD COLUMN pin VARCHAR(10)"))
            db.session.commit()
            logger.info("Migrated SQLite schema: added cards.pin column.")
        except Exception:
            db.session.rollback()

        try:
            db.session.execute(db.text("ALTER TABLE transactions ADD COLUMN signature_data TEXT"))
            db.session.commit()
            logger.info("Migrated SQLite schema: added transactions.signature_data column.")
        except Exception:
            db.session.rollback()

        try:
            db.session.execute(db.text("ALTER TABLE products ADD COLUMN nfc_uid VARCHAR(50)"))
            db.session.commit()
            logger.info("Migrated SQLite schema: added products.nfc_uid column.")
        except Exception:
            db.session.rollback()

        try:
            db.session.execute(db.text("ALTER TABLE products ADD COLUMN category_id INTEGER REFERENCES categories(id)"))
            db.session.commit()
            logger.info("Migrated SQLite schema: added products.category_id FK column.")
        except Exception:
            db.session.rollback()

        # Populate category_id from existing category name strings (idempotent)
        try:
            db.session.execute(db.text("""
                UPDATE products SET category_id = (
                    SELECT id FROM categories WHERE categories.name = products.category
                ) WHERE category_id IS NULL
            """))
            db.session.commit()
            logger.info("Populated products.category_id from category names.")
        except Exception:
            db.session.rollback()


        seed_default_products()
        seed_settings_from_env()

        # Update app.config['DEV_MODE'] based on DB setting
        try:
            from app.utils import get_setting
            db_dev_mode = get_setting("dev_mode", "true" if Config.DEV_MODE else "false")
            app.config['DEV_MODE'] = db_dev_mode.lower() in ("true", "1", "yes")
            logger.info("Runtime DEV_MODE set to %s from database", app.config['DEV_MODE'])
        except Exception as e:
            logger.error("Failed to load dev_mode from DB: %s", e)

    logger.info("Kinder-Supermarkt app initialized successfully.")
    return app
