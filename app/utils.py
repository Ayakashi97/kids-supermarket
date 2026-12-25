"""Shared utility functions for Kinder-Supermarkt."""
import logging
import re
from datetime import datetime, timezone

from flask import has_request_context, request

from app.settings import get_setting

logger = logging.getLogger(__name__)


def format_cents(cents: int) -> str:
    """Integer cents as German price with the currency from the settings, e.g. 150 -> '1,50 €'."""
    return f"{cents / 100:.2f} {get_setting('currency')}".replace(".", ",", 1).strip()


def server_url() -> str:
    """Address for links and QR codes: from the settings, otherwise the one this request came in on."""
    base_url = get_setting("base_url").rstrip("/")
    if base_url:
        return base_url
    return request.host_url.rstrip("/") if has_request_context() else "http://supermarket.local"


def image_url(image_path: str):
    """Public URL of an uploaded photo, or None."""
    return f"/static/{image_path}" if image_path else None


def avatar(name: str) -> str:
    """What a customer without a photo looks like: the emoji of the name, otherwise the initial. Same as in terminal.js."""
    picture = "[\u2600-\u27bf\U0001f300-\U0001faff]"
    emoji = re.search(f"{picture}(?:[\U0001f3fb-\U0001f3ff\ufe0f]|\u200d{picture})*", name or "")
    return emoji[0] if emoji else (name or "?")[0].upper()


def to_local(dt: datetime) -> datetime:
    """Convert a DB timestamp to local time. SQLite drops the timezone, so naive values are UTC."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone()


def get_ssl_context():
    """Return (cert_path, key_path) if SSL is configured, enabled, files exist AND key values match, else None."""
    import os
    import ssl
    from app.models import Setting

    try:
        ssl_enabled = Setting.query.get("ssl_enabled")
        if not ssl_enabled or ssl_enabled.value != "true":
            return None

        cert = Setting.query.get("ssl_cert_path")
        key = Setting.query.get("ssl_key_path")

        if cert and key and cert.value and key.value:
            cert_path, key_path = cert.value, key.value
            if os.path.exists(cert_path) and os.path.exists(key_path):
                try:
                    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
                    ctx.load_cert_chain(certfile=cert_path, keyfile=key_path)
                    return (cert_path, key_path)
                except Exception as ssl_err:
                    logger.error("SSL Certificate/Key error (key mismatch or invalid): %s", ssl_err)
                    return None
            else:
                logger.warning("SSL files not found on disk: %s or %s", cert_path, key_path)
    except Exception as e:
        logger.debug("Could not read SSL configuration from DB: %s", e)
    return None


def _check_digit(digits: str) -> str:
    return str(-sum(int(d) * (3 if i % 2 else 1) for i, d in enumerate(digits)) % 10)


def product_code(product_id: int) -> str:
    """Number on the sticker of a product.

    A valid EAN-13 from the range that shops may use themselves (2...), so it never collides with real
    goods. Only digits, because scanners type them the same on every keyboard layout.
    """
    digits = f"2{product_id:011d}"
    return digits + _check_digit(digits)


def product_id_from_code(code: str):
    """The way back. None if it is not one of our stickers."""
    if len(code) == 13 and code.isascii() and code.isdigit() and code[0] == "2" and code[-1] == _check_digit(code[:-1]):
        return int(code[1:-1])
    return None
