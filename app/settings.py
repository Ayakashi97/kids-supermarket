"""All settings in one place: default, allowed values and access.

A new setting needs an entry in DEFAULTS, a rule in CHOICES or TEXTS and a field in admin/settings.html (stickers: admin/labels.html).
tests/test_settings.py checks that, and that docs/handbuch.md explains it.
"""
import json
import logging
import re

from app.config import Config

logger = logging.getLogger(__name__)

# Offered as shelf and shop colors in the admin; any other color can be picked, too
PALETTE = ["#e2574c", "#e8a33d", "#4a9fd0", "#4fae6a", "#d873a0", "#8f7cc3", "#3aa6a0", "#8a6f5a"]
SHOP_COLOR = "#d8322f"

DEFAULT_RECEIPT_LAYOUT = [
    {"id": "shop_name", "type": "shop_name", "enabled": True, "align": "center", "symbol": "🛒"},
    {"id": "header_text", "type": "text", "enabled": True, "align": "center", "content": "Vielen Dank für deinen Einkauf!"},
    {"id": "sep_1", "type": "separator", "enabled": True, "style": "dashed"},
    {"id": "meta_info", "type": "meta", "enabled": True, "show_tx_id": True, "show_datetime": True},
    {"id": "card_info", "type": "customer", "enabled": True},
    {"id": "sep_2", "type": "separator", "enabled": True, "style": "dashed"},
    {"id": "items_table", "type": "items", "enabled": True, "label": "SUMME"},
    {"id": "sep_3", "type": "separator", "enabled": True, "style": "solid"},
    {"id": "signature", "type": "signature", "enabled": True, "title": "UNTERSCHRIFT KUNDE"},
    {"id": "footer_text", "type": "text", "enabled": True, "align": "center", "content": "Bis zum nächsten Mal!"},
    {"id": "qr_code", "type": "qrcode", "enabled": True, "caption": "Scannen für digitalen Bon"},
]

DEFAULTS = {
    # Shop
    "shop_name": Config.SHOP_NAME,
    "shop_color": SHOP_COLOR,
    "currency": "€",
    "show_prices": "true",
    "show_names": "false",
    "products_per_page": "12",
    "sound": "normal",
    "awake_minutes": "10",
    # Payment
    "nfc_mode": "direct",
    "pin_mode": "disabled",
    "success_seconds": "6",
    # Parents
    "admin_pin": Config.ADMIN_PIN,
    # Scanner. The cashier sees no difference between cable and Bluetooth, the choice picks the right instructions
    "barcode_scanner": "off",
    "scan_pause": "1",
    "unknown_code": "sound",
    "scanner_mode": "disabled",  # NFC tags at the terminal phone
    # Stickers
    "label_code": "qr",
    "label_size": "medium",
    "label_text": "name",
    # Terminal
    "screen_timeout": "30",
    # Printer and receipt
    "printer_enabled": "false",
    "print_mode": "ask_cashier",
    "paper_width": "58mm",
    "max_prints_per_hour": "20",
    "printer_device": Config.PRINTER_DEVICE,
    "receipt_layout_json": json.dumps(DEFAULT_RECEIPT_LAYOUT),
    # HTTPS
    "ssl_enabled": "false",
    "base_url": "",
    # Developer
    "dev_mode": "true" if Config.DEV_MODE else "false",
}

# Written by the app itself, not by the parents
INTERNAL_DEFAULTS = {"ssl_cert_path": "", "ssl_key_path": "", "print_history_json": "[]", "last_backup": ""}

ON_OFF = ("true", "false")
CHOICES = {
    "show_names": ON_OFF,
    "show_prices": ON_OFF,
    "products_per_page": ("4", "6", "8", "10", "12", "14", "16", "18", "20"),
    "sound": ("off", "quiet", "normal"),
    "awake_minutes": ("10", "30", "60", "0"),
    "nfc_mode": ("web_nfc", "touchscreen_simulation", "direct"),
    "pin_mode": ("disabled", "any_4_digits", "exact_match", "signature"),
    "success_seconds": ("3", "6", "10", "20"),
    "barcode_scanner": ("off", "cable", "dongle", "bluetooth"),
    "scan_pause": ("0", "1", "2"),
    "unknown_code": ("sound", "nothing"),
    "scanner_mode": ("enabled", "disabled"),
    "label_code": ("qr", "barcode"),
    "label_size": ("small", "medium", "large"),
    "label_text": ("none", "name", "price"),
    "screen_timeout": ("15", "30", "60", "120", "300", "0"),
    "printer_enabled": ON_OFF,
    "print_mode": ("ask_cashier", "always", "never"),
    "paper_width": ("58mm", "80mm"),
    "dev_mode": ON_OFF,
}


def is_color(text: str) -> bool:
    """Colors end up in style attributes, so nothing but #rrggbb is accepted."""
    return re.fullmatch(r"#[0-9a-fA-F]{6}", text or "") is not None


def is_layout(text: str) -> bool:
    try:
        layout = json.loads(text)
    except ValueError:
        return False
    return isinstance(layout, list) and all(isinstance(block, dict) for block in layout)


# key: (is valid?, message if not)
TEXTS = {
    "shop_name": (lambda v: 0 < len(v) <= 60, "Bitte einen Namen für den Laden eingeben."),
    "shop_color": (is_color, "Bitte eine Farbe auswählen."),
    "currency": (lambda v: len(v) <= 8, "Die Währung darf höchstens 8 Zeichen haben."),
    # The login pad only has digits and takes up to 8
    "admin_pin": (lambda v: re.fullmatch(r"\d{4,8}", v), "Die Eltern-PIN braucht 4 bis 8 Ziffern."),
    "max_prints_per_hour": (lambda v: v.isdecimal() and 1 <= int(v) <= 500, "Bitte 1 bis 500 Bons pro Stunde angeben."),
    "printer_device": (lambda v: v.startswith("/"), "Der Drucker-Pfad muss mit / beginnen."),
    "receipt_layout_json": (is_layout, "Das Bon-Layout ist ungültig."),
    "base_url": (lambda v: v == "" or re.match(r"https?://[^/\s]+", v), "Die Adresse muss mit http:// oder https:// beginnen."),
}


def get_setting(key: str) -> str:
    """Value from the database, otherwise the default. Unknown keys are a programming error."""
    default = DEFAULTS[key] if key in DEFAULTS else INTERNAL_DEFAULTS[key]
    try:
        from app.db import db
        from app.models import Setting
        setting = db.session.get(Setting, key)
        # Version 1 stored some values unchecked
        if setting and setting.value is not None and setting.value in CHOICES.get(key, (setting.value,)):
            return setting.value
    except Exception as e:
        logger.debug("Could not read setting %s from DB: %s", key, e)
    return default


def set_setting(key: str, value: str):
    from app.db import db
    from app.models import Setting
    db.session.merge(Setting(key=key, value=value))
    db.session.commit()


def get_receipt_layout() -> list:
    text = get_setting("receipt_layout_json")
    return json.loads(text) if is_layout(text) else DEFAULT_RECEIPT_LAYOUT
