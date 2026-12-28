import json
import logging
import os
import re
import time
from datetime import datetime, timedelta, timezone

import gevent

from app.settings import get_receipt_layout, get_setting
from app.utils import format_cents, server_url, to_local

logger = logging.getLogger(__name__)

# Characters per line (font A) and the space the item price needs at least
COLUMNS = {"58mm": 32, "80mm": 48}
PRINTER_TIMEOUT = 5  # seconds


def _load_print_history() -> list:
    """Load print timestamps from the DB setting 'print_history_json'."""
    try:
        raw = get_setting("print_history_json")
        return json.loads(raw)
    except Exception:
        return []


def _save_print_history(timestamps: list):
    """Persist print timestamps to DB setting 'print_history_json'."""
    try:
        from app.db import db
        from app.models import Setting
        key = "print_history_json"
        setting = Setting.query.get(key)
        value = json.dumps(timestamps)
        if not setting:
            setting = Setting(key=key, value=value)
            db.session.add(setting)
        else:
            setting.value = value
        db.session.commit()
    except Exception as e:
        logger.warning("Could not save print history to DB: %s", e)


def check_rate_limit() -> tuple:
    """
    Ensures no more than configurable receipts are printed per 60 minutes.
    Returns (allowed: bool, reason: str).
    """
    cutoff_iso = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
    history = [t for t in _load_print_history() if t > cutoff_iso]
    limit = get_setting("max_prints_per_hour")
    max_limit = int(limit) if limit.isdecimal() else 20
    if len(history) >= max_limit:
        msg = f"Limit erreicht: Maximal {max_limit} Bons pro Stunde erlaubt! (Schutz vor Papier-Spam) ⏳"
        logger.warning(msg)
        return False, msg
    return True, ""


def printable(text: str) -> str:
    """Thermal printers have no emojis; they would come out as question marks."""
    return re.sub(r"[^\u0020-\u024F€–—…„“”‚‘’]", "", str(text)).strip()


def item_line(name: str, quantity: int, price: str, columns: int) -> str:
    right = f" {quantity:>2}x {price:>9}"
    space = columns - len(right)
    return f"{name[:space]:<{space}}{right}"


def send_to_printer(device_path: str, data: bytes):
    """Write without blocking: a printer without paper takes nothing, and waiting for it would freeze the whole server."""
    deadline = time.monotonic() + PRINTER_TIMEOUT
    device = os.open(device_path, os.O_WRONLY | os.O_NONBLOCK)
    try:
        while data:
            try:
                data = data[os.write(device, data):]
            except BlockingIOError:
                if time.monotonic() > deadline:
                    raise TimeoutError("Der Drucker nimmt nichts an. Papier und Strom prüfen.")
                gevent.sleep(0.05)  # everybody else goes on
    finally:
        os.close(device)


def print_receipt(transaction_data: dict, check_enabled: bool = True) -> tuple:
    """
    Prints a thermal receipt via python-escpos USB/File device if enabled and connected.
    Enforces a strict rate limit (configurable, default 20/hour).
    Returns (success: bool, message: str).
    """
    allowed, limit_msg = check_rate_limit()
    if not allowed:
        return False, limit_msg

    if check_enabled and get_setting("printer_enabled") != "true":
        msg = "Drucker ist in den Admin-Einstellungen deaktiviert."
        logger.debug(msg)
        return False, msg

    device_path = get_setting("printer_device")
    if not os.path.exists(device_path):
        msg = f"Drucker-Gerät '{device_path}' nicht angeschlossen. PDF-Bon steht bereit."
        logger.info(msg)
        return False, msg

    tx_id = transaction_data.get("id", "0")
    created_at = transaction_data.get("created_at")
    printed_at = to_local(datetime.fromisoformat(created_at) if created_at else datetime.now(timezone.utc))
    columns = COLUMNS[get_setting("paper_width")]

    try:
        from escpos.printer import Dummy

        printer = Dummy()

        def write(text: str, align: str = "left", bold: bool = False, big: bool = False):
            # Big letters take twice the space; long texts stay small instead of breaking
            big = big and len(text) <= columns // 2
            printer.set(align=align, font="a", bold=bold, normal_textsize=not big, double_width=big, double_height=big)
            printer.text(f"{text}\n")

        for block in get_receipt_layout():
            if not block.get("enabled", True):
                continue

            b_type = block.get("type")
            if b_type == "shop_name":
                write(printable(get_setting("shop_name")), block.get("align", "center"), bold=True, big=True)
            elif b_type == "text":
                write(printable(block.get("content", "")), block.get("align", "center"))
            elif b_type == "separator":
                write({"solid": "=", "blank": ""}.get(block.get("style"), "-") * columns)
            elif b_type == "meta":
                if block.get("show_tx_id", True):
                    write(f"Bon-Nr: #{tx_id}")
                if block.get("show_datetime", True):
                    write(printed_at.strftime("Datum:  %d.%m.%Y"))
                    write(printed_at.strftime("Zeit:   %H:%M Uhr"))
            elif b_type == "customer":
                write(f"Kunde:  {printable(transaction_data.get('card_name') or 'Gast')}")
            elif b_type == "items":
                for item in transaction_data.get("items", []):
                    price = printable(format_cents(item["price_cents"] * item["quantity"]))
                    write(item_line(printable(item["product_name"]), item["quantity"], price, columns))
                write("-" * columns)
                total = printable(format_cents(transaction_data.get("total_cents", 0)))
                write(f"{printable(block.get('label') or 'SUMME')}: {total}", "right", bold=True, big=True)
            elif b_type == "signature":
                write(printable(block.get("title") or "UNTERSCHRIFT KUNDE"), "center", bold=True)
                write("\n\n" + "-" * columns)
            elif b_type == "qrcode":
                url = f"{server_url()}/receipt/{tx_id}"
                printer.set(align="center")
                try:
                    printer.qr(url, size=6)
                except Exception:
                    write(url, "center")
                if block.get("caption"):
                    write(printable(block["caption"]), "center")

        printer.text("\n\n\n")
        printer.cut()
        send_to_printer(device_path, printer.output)

        # Track timestamp in DB for rate limiting (survives restarts)
        now = datetime.now(timezone.utc)
        cutoff_iso = (now - timedelta(hours=1)).isoformat()
        history = [t for t in _load_print_history() if t > cutoff_iso] + [now.isoformat()]
        _save_print_history(history)

        success_msg = f"Bon #{tx_id} gedruckt! ({len(history)}/{get_setting('max_prints_per_hour')} in dieser Stunde)"
        logger.info(success_msg)
        return True, success_msg

    except Exception as e:
        err_msg = f"Fehler beim Drucken: {str(e)}"
        logger.error(err_msg)
        return False, err_msg
