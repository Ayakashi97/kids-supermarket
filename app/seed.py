import json
import logging
from flask import current_app
from app.db import db
from app.models import Product, Card, Category, Setting
from app.settings import DEFAULT_RECEIPT_LAYOUT, DEFAULTS, PALETTE, get_setting

logger = logging.getLogger(__name__)

DEFAULT_CATEGORIES = [
    {"name": "Obst & Gemüse", "emoji": "🍎", "sort_order": 1},
    {"name": "Backwaren", "emoji": "🥨", "sort_order": 2},
    {"name": "Milchprodukte", "emoji": "🥛", "sort_order": 3},
    {"name": "Getränke", "emoji": "🧃", "sort_order": 4},
    {"name": "Süßes", "emoji": "🍫", "sort_order": 5},
    {"name": "Sonstiges", "emoji": "📦", "sort_order": 6},
]

DEFAULT_PRODUCTS = [
    {"name": "Brezel", "price_cents": 80, "emoji": "🥨", "category": "Backwaren"},
    {"name": "Apfel", "price_cents": 50, "emoji": "🍎", "category": "Obst & Gemüse"},
    {"name": "Banane", "price_cents": 40, "emoji": "🍌", "category": "Obst & Gemüse"},
    {"name": "Milch", "price_cents": 120, "emoji": "🥛", "category": "Milchprodukte"},
    {"name": "Käse", "price_cents": 150, "emoji": "🧀", "category": "Milchprodukte"},
    {"name": "Brot", "price_cents": 180, "emoji": "🍞", "category": "Backwaren"},
    {"name": "Saft", "price_cents": 100, "emoji": "🧃", "category": "Getränke"},
    {"name": "Karotte", "price_cents": 30, "emoji": "🥕", "category": "Obst & Gemüse"},
    {"name": "Schokolade", "price_cents": 90, "emoji": "🍫", "category": "Süßes"},
    {"name": "Eier", "price_cents": 200, "emoji": "🥚", "category": "Milchprodukte"},
    {"name": "Muffin", "price_cents": 110, "emoji": "🧁", "category": "Backwaren"},
    {"name": "Erdbeeren", "price_cents": 180, "emoji": "🍓", "category": "Obst & Gemüse"},
]

DEFAULT_TEST_CARDS = [
    {"nfc_uid": "TEST_LENA_123", "name": "Lena 👧"},
    {"nfc_uid": "TEST_PAPA_456", "name": "Papa 👨"},
]


def seed_default_products():
    """Seeds default German supermarket categories, products & settings if empty."""
    if Category.query.first() is None:
        logger.info("Seeding default categories...")
        for cat in DEFAULT_CATEGORIES:
            c = Category(name=cat["name"], emoji=cat["emoji"], sort_order=cat["sort_order"], is_active=True)
            db.session.add(c)
        db.session.commit()
        logger.info("Successfully seeded default categories.")

    if Product.query.first() is None:
        logger.info("Database empty. Seeding default German products...")
        for item in DEFAULT_PRODUCTS:
            product = Product(
                name=item["name"],
                price_cents=item["price_cents"],
                emoji=item["emoji"],
                category=item["category"],
                is_active=True,
            )
            db.session.add(product)
        db.session.commit()
        logger.info("Successfully seeded %d default products.", len(DEFAULT_PRODUCTS))

    if Card.query.first() is None:
        logger.info("Seeding default test customer cards for development...")
        for c_item in DEFAULT_TEST_CARDS:
            card = Card(
                nfc_uid=c_item["nfc_uid"],
                name=c_item["name"],
                is_active=True,
            )
            db.session.add(card)
        db.session.commit()
        logger.info("Successfully seeded test customer cards.")

    # Seed default receipt layout setting if not present
    if Setting.query.filter_by(key="receipt_layout_json").first() is None:
        logger.info("Seeding default receipt_layout_json setting...")
        s = Setting(key="receipt_layout_json", value=json.dumps(DEFAULT_RECEIPT_LAYOUT))
        db.session.add(s)
        db.session.commit()
        logger.info("Successfully seeded default receipt layout.")


def upgrade_data():
    """Bring existing rows up to date. Safe to run on every start."""
    db.session.execute(db.text("""
        UPDATE products SET category_id = (
            SELECT id FROM categories WHERE categories.name = products.category
        ) WHERE category_id IS NULL
    """))
    # Version 1 left the items behind when clearing all purchases; new receipts could pick them up
    db.session.execute(db.text(
        "DELETE FROM transaction_items WHERE transaction_id NOT IN (SELECT id FROM transactions)"
    ))
    # The "hardware" mode never had any code behind it. External readers use /api/nfc_tap
    db.session.execute(db.text("UPDATE settings SET value = 'web_nfc' WHERE key = 'nfc_mode' AND value = 'hardware'"))
    for i, category in enumerate(Category.query.order_by(Category.sort_order, Category.id)):
        if not category.color:
            category.color = PALETTE[i % len(PALETTE)]
    db.session.commit()


def seed_settings_from_env():
    """Take over .env values on the first start only; afterwards the admin area is in charge."""
    for key in ("shop_name", "admin_pin", "printer_device", "dev_mode"):
        if db.session.get(Setting, key) is None:
            logger.info("Seeding setting %s from bootstrap env", key)
            db.session.add(Setting(key=key, value=DEFAULTS[key]))
    db.session.commit()


def prepare_database():
    """Create or migrate the tables and fill in what is missing. Runs on every start and after a restore."""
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
    current_app.config["DEV_MODE"] = get_setting("dev_mode") == "true"
