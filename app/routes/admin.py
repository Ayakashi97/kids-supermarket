import json
import logging
import os
import re
import tempfile
import time
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation

from flask import Blueprint, render_template, request, redirect, url_for, flash, send_file, session, current_app
from sqlalchemy import func
from werkzeug.exceptions import RequestEntityTooLarge

from app.config import Config
from app.db import db
from app.models import Product, Card, Transaction, TransactionItem, Category
from app.services.backup import MAX_UPLOAD, BackupError, before_restore_file, left_out, restore_backup, write_backup
from app.services.images import delete_image, save_image
from app.services.qr_generator import barcode_svg, generate_qr_code_base64, qr_svg
from app.services.socket_events import MAX_CODE_LENGTH, broadcast_state, find_card_by_uid, find_product_by_nfc_uid, set_state, socketio
from app.settings import CHOICES, DEFAULT_RECEIPT_LAYOUT, DEFAULTS, PALETTE, SHOP_COLOR, TEXTS, get_setting, is_color, set_setting
from app.utils import format_cents, product_code, server_url

logger = logging.getLogger(__name__)
admin_bp = Blueprint("admin", __name__, url_prefix="/admin")
admin_bp.add_app_template_filter(format_cents)

EMOJIS = (
    "🍎 🍏 🍐 🍊 🍋 🍌 🍉 🍇 🍓 🫐 🍒 🍑 🥭 🍍 🥥 🥝 🍅 🥑 🍆 🥔 🥕 🌽 🥒 🥬 🥦 🧅 🧄 🍄 🥜 "
    "🍞 🥐 🥖 🥨 🥯 🥞 🧇 🧀 🥚 🍳 🥓 🥩 🍗 🌭 🍔 🍟 🍕 🥪 🌮 🥗 🍝 🍜 🍲 🍣 🍤 🐟 "
    "🥛 🧈 🍼 🧃 🥤 💧 🍵 ☕ 🍦 🍨 🍩 🍪 🎂 🍰 🧁 🥧 🍫 🍬 🍭 🍯 🧂 🥫 "
    "🧻 🧼 🪥 🧽 💐 🌷 🧸 🎈 📚 ✏️ 📦 🛒"
).split()

RECENT_PURCHASES = 50
REMIND_BACKUP_DAYS = 30

MAX_WRONG_PINS = 5
LOCK_SECONDS = 60
# Counted for all devices together: behind Docker they can share one address
wrong_pins = {"count": 0, "locked_until": 0.0}


@admin_bp.before_request
def require_login():
    if not session.get("admin_logged_in") and request.endpoint != "admin.login":
        return redirect(url_for("admin.login"))


@admin_bp.context_processor
def shop_look():
    return {key: get_setting(key) for key in ("shop_name", "shop_color", "currency")}


@admin_bp.after_request
def notify_screens(response):
    """Cashier and terminal pick up every change right away."""
    if request.method == "POST" and response.status_code < 400 and request.endpoint != "admin.login":
        socketio.emit("catalog_changed")
        broadcast_state()
    return response


def parse_price(text: str):
    """'1,50' or '1.5' -> 150 cents. None if it is not a usable price."""
    try:
        cents = Decimal(text.strip().replace(",", ".")) * 100
    except InvalidOperation:
        return None
    return int(cents.to_integral_value()) if cents.is_finite() and 0 <= cents <= 99999 else None


def apply_photo(row, kind: str):
    """Take over the photo field of a form. Returns the old path, to be deleted after the commit."""
    old_path = row.image_path
    upload = request.files.get("photo")
    if upload and upload.filename:
        row.image_path = save_image(upload, kind)
    elif request.form.get("remove_photo") == "1":
        row.image_path = None
    return old_path if old_path != row.image_path else None


def check_nfc_uid(uid: str, row):
    """Error message if the tag already belongs to something else."""
    for other in (find_product_by_nfc_uid(uid, include_hidden=True), find_card_by_uid(uid)):
        if other is not None and other is not row:
            return f"Dieser Tag oder Code gehört schon zu „{other.name}“."
    return None


def move(rows: list, row, direction: str):
    """Swap a row with its neighbour and number all of them anew."""
    i = rows.index(row)
    j = i - 1 if direction == "up" else i + 1
    if 0 <= j < len(rows):
        rows[i], rows[j] = rows[j], rows[i]
    for position, item in enumerate(rows):
        item.sort_order = position
    db.session.commit()


@admin_bp.route("/login", methods=["GET", "POST"])
def login():
    current_pin = get_setting("admin_pin")
    if request.method == "POST":
        if time.monotonic() < wrong_pins["locked_until"]:
            flash("Zu oft falsch. Bitte eine Minute warten.", "danger")
        elif request.form.get("pin", "") == current_pin:
            wrong_pins["count"] = 0
            session["admin_logged_in"] = True
            return redirect(url_for("admin.products"))
        else:
            wrong_pins["count"] += 1
            if wrong_pins["count"] >= MAX_WRONG_PINS:
                wrong_pins.update(count=0, locked_until=time.monotonic() + LOCK_SECONDS)
                flash("Zu oft falsch. Bitte eine Minute warten.", "danger")
            else:
                flash("Falsche PIN", "danger")
    return render_template("admin/login.html", show_default_pin=current_pin == "1234")


@admin_bp.route("/logout", methods=["POST"])
def logout():
    session.pop("admin_logged_in", None)
    return redirect(url_for("admin.login"))


@admin_bp.route("/")
def dashboard():
    return redirect(url_for("admin.products"))


# --- Shelves and products ---
def ordered_categories() -> list:
    return Category.query.order_by(Category.sort_order, Category.id).all()


def products_of(category: Category) -> list:
    return Product.query.filter_by(category=category.name).order_by(Product.sort_order, Product.id).all()


def last_backup():
    return date.fromisoformat(get_setting("last_backup")) if get_setting("last_backup") else None


def backup_reminder() -> str:
    """Empty unless the last backup is too old. A shop without one counts from its first purchase."""
    first_purchase = db.session.query(func.min(Transaction.created_at)).scalar()
    since = last_backup() or (first_purchase and first_purchase.date())
    if not since or (date.today() - since).days < REMIND_BACKUP_DAYS:
        return ""
    return f"Letzte Sicherung vor {(date.today() - since).days} Tagen." if last_backup() else "Der Laden wurde noch nie gesichert."


@admin_bp.route("/products")
def products():
    shelves = [(category, products_of(category)) for category in ordered_categories()]
    return render_template("admin/products.html", shelves=shelves, sorting=request.args.get("sort") == "1", backup_reminder=backup_reminder())


@admin_bp.route("/labels")
def labels():
    """Stickers to print and scan. ?product= shows only this one, even if it is hidden."""
    if only := request.args.get("product", type=int):
        rows = [db.get_or_404(Product, only)]
    else:
        rows = [p for category in ordered_categories() if category.is_active for p in products_of(category) if p.is_active]
    return render_template(
        "admin/labels.html",
        products=[(p, qr_svg(product_code(p.id)), barcode_svg(product_code(p.id))) for p in rows],
        settings={key: get_setting(key) for key in ("label_code", "label_size", "label_text")},
    )


@admin_bp.route("/products/new", methods=["GET", "POST"])
@admin_bp.route("/products/edit/<int:product_id>", methods=["GET", "POST"])
def edit_product(product_id=None):
    categories = ordered_categories()
    if not categories:
        flash("Bitte zuerst ein Fach anlegen.", "danger")
        return redirect(url_for("admin.edit_category"))

    product = db.get_or_404(Product, product_id) if product_id else Product(is_active=True, emoji="🛒")
    form = {
        "name": product.name or "",
        "price": f"{product.price_cents / 100:.2f}".replace(".", ",") if product_id else "",
        "category_id": product.category_id or request.args.get("category", type=int) or categories[0].id,
        "emoji": product.emoji or "🛒",
        "nfc_uid": product.nfc_uid or "",
        "is_active": product.is_active,
    }
    if request.method == "GET":
        return render_template("admin/edit_product.html", product=product, form=form, categories=categories, emojis=EMOJIS)

    form = {
        "name": request.form.get("name", "").strip()[:100],
        "price": request.form.get("price", ""),
        "category_id": request.form.get("category_id", type=int),
        "emoji": request.form.get("emoji", "").strip() or "🛒",
        "nfc_uid": request.form.get("nfc_uid", "").strip()[:MAX_CODE_LENGTH],
        "is_active": request.form.get("is_active") == "1",
    }
    price_cents = parse_price(form["price"])
    category = next((c for c in categories if c.id == form["category_id"]), None)
    error = None
    if not form["name"]:
        error = "Bitte einen Namen eingeben."
    elif price_cents is None:
        error = "Bitte einen Preis eingeben, zum Beispiel 1,50."
    elif not category:
        error = "Bitte ein Fach auswählen."
    elif form["nfc_uid"]:
        error = check_nfc_uid(form["nfc_uid"], product)
    old_photo = None
    if not error:
        try:
            old_photo = apply_photo(product, "products")
        except ValueError as e:
            error = str(e)
    if error:
        db.session.rollback()
        flash(error, "danger")
        return render_template("admin/edit_product.html", product=product, form=form, categories=categories, emojis=EMOJIS)

    if product.category != category.name:
        product.sort_order = max((p.sort_order for p in products_of(category)), default=-1) + 1
    product.name = form["name"]
    product.price_cents = price_cents
    product.category = category.name
    product.category_id = category.id
    product.emoji = form["emoji"]
    product.nfc_uid = form["nfc_uid"] or None
    product.is_active = form["is_active"]
    db.session.add(product)
    db.session.commit()
    delete_image(old_photo)
    flash(f"„{product.name}“ gespeichert", "success")
    return redirect(url_for("admin.products", _anchor=f"p{product.id}"))


@admin_bp.route("/products/move/<int:product_id>/<any(up, down):direction>", methods=["POST"])
def move_product(product_id, direction):
    product = db.get_or_404(Product, product_id)
    siblings = Product.query.filter_by(category=product.category).order_by(Product.sort_order, Product.id).all()
    move(siblings, product, direction)
    return redirect(url_for("admin.products", sort=1, _anchor=f"p{product.id}"))


@admin_bp.route("/products/delete/<int:product_id>", methods=["POST"])
def delete_product(product_id):
    product = db.get_or_404(Product, product_id)
    photo = product.image_path
    db.session.delete(product)
    db.session.commit()
    delete_image(photo)
    flash(f"„{product.name}“ gelöscht", "success")
    return redirect(url_for("admin.products"))


@admin_bp.route("/categories")
def categories():
    return redirect(url_for("admin.products"))


@admin_bp.route("/categories/new", methods=["GET", "POST"])
@admin_bp.route("/categories/edit/<int:cat_id>", methods=["GET", "POST"])
def edit_category(cat_id=None):
    if cat_id:
        category = db.get_or_404(Category, cat_id)
    else:
        count = Category.query.count()
        category = Category(name="", emoji="📦", is_active=True, sort_order=count, color=PALETTE[count % len(PALETTE)])
    form = {"name": category.name, "emoji": category.emoji or "📦", "color": category.color or PALETTE[0], "is_active": category.is_active}
    error = old_photo = None

    if request.method == "POST":
        form = {
            "name": request.form.get("name", "").strip()[:50],
            "emoji": request.form.get("emoji", "").strip() or "📦",
            "color": request.form.get("color", ""),
            "is_active": request.form.get("is_active") == "1",
        }
        same_name = Category.query.filter_by(name=form["name"]).first()
        if not form["name"]:
            error = "Bitte einen Namen eingeben."
        elif same_name and same_name is not category:
            error = f"Das Fach „{form['name']}“ gibt es schon."
        elif not is_color(form["color"]):
            error = "Bitte eine Farbe auswählen."
        else:
            try:
                old_photo = apply_photo(category, "categories")
            except ValueError as e:
                error = str(e)
        if not error:
            if cat_id and form["name"] != category.name:
                Product.query.filter_by(category=category.name).update({"category": form["name"]})
            for key, value in form.items():
                setattr(category, key, value)
            db.session.add(category)
            db.session.commit()
            delete_image(old_photo)
            flash(f"Fach „{category.name}“ gespeichert", "success")
            return redirect(url_for("admin.products", _anchor=f"c{category.id}"))
        flash(error, "danger")

    product_count = len(products_of(category)) if cat_id else 0
    return render_template("admin/edit_category.html", category=category, form=form, palette=PALETTE, emojis=EMOJIS, product_count=product_count)


@admin_bp.route("/categories/move/<int:cat_id>/<any(up, down):direction>", methods=["POST"])
def move_category(cat_id, direction):
    move(ordered_categories(), db.get_or_404(Category, cat_id), direction)
    return redirect(url_for("admin.products", sort=1, _anchor=f"c{cat_id}"))


@admin_bp.route("/categories/delete/<int:cat_id>", methods=["POST"])
def delete_category(cat_id):
    category = db.get_or_404(Category, cat_id)
    if products_of(category):
        flash(f"In „{category.name}“ liegen noch Produkte. Bitte zuerst verschieben oder löschen.", "danger")
        return redirect(url_for("admin.edit_category", cat_id=cat_id))
    photo = category.image_path
    db.session.delete(category)
    db.session.commit()
    delete_image(photo)
    flash(f"Fach „{category.name}“ gelöscht", "success")
    return redirect(url_for("admin.products"))


# --- Customer cards ---
@admin_bp.route("/cards")
def cards():
    return render_template("admin/cards.html", cards=Card.query.order_by(Card.name).all(), without_card=get_setting("nfc_mode") == "direct")


@admin_bp.route("/cards/new", methods=["GET", "POST"])
@admin_bp.route("/cards/edit/<int:card_id>", methods=["GET", "POST"])
def edit_card(card_id=None):
    card = db.get_or_404(Card, card_id) if card_id else Card(is_active=True)
    form = {"name": card.name or "", "nfc_uid": card.nfc_uid or "", "pin": card.pin or "", "is_active": card.is_active}

    if request.method == "POST":
        form = {
            "name": request.form.get("name", "").strip()[:100],
            "nfc_uid": request.form.get("nfc_uid", "").strip(),
            "pin": request.form.get("pin", "").strip(),
            "is_active": request.form.get("is_active") == "1",
        }
        # Without a real card, the customer can still be chosen on the touchscreen
        uid = form["nfc_uid"] or card.nfc_uid or f"TOUCH-{os.urandom(4).hex()}"
        error = None
        if not form["name"]:
            error = "Bitte einen Namen eingeben."
        elif form["pin"] and not re.fullmatch(r"\d{4}", form["pin"]):
            error = "Die Geheimzahl braucht genau 4 Ziffern."
        else:
            error = check_nfc_uid(uid, card)
        old_photo = None
        if not error:
            try:
                old_photo = apply_photo(card, "cards")
            except ValueError as e:
                error = str(e)
        if not error:
            card.name = form["name"]
            card.nfc_uid = uid
            card.pin = form["pin"] or None
            card.is_active = form["is_active"]
            db.session.add(card)
            db.session.commit()
            delete_image(old_photo)
            flash(f"Karte von {card.name} gespeichert", "success")
            return redirect(url_for("admin.cards"))
        db.session.rollback()
        flash(error, "danger")

    return render_template("admin/edit_card.html", card=card, form=form, pin_mode=get_setting("pin_mode"))


@admin_bp.route("/cards/delete/<int:card_id>", methods=["POST"])
def delete_card(card_id):
    card = db.get_or_404(Card, card_id)
    photo = card.image_path
    db.session.delete(card)
    db.session.commit()
    delete_image(photo)
    flash(f"Karte von {card.name} gelöscht", "success")
    return redirect(url_for("admin.cards"))


# --- Purchases and statistics ---
@admin_bp.route("/transactions")
def transactions():
    day = func.date(Transaction.created_at, "localtime")
    daily = db.session.query(day, func.sum(Transaction.total_cents)).group_by(day).order_by(day.desc()).limit(7).all()
    quantity = func.sum(TransactionItem.quantity)
    return render_template(
        "admin/transactions.html",
        count=Transaction.query.count(),
        revenue=db.session.query(func.sum(Transaction.total_cents)).scalar() or 0,
        daily=[(date.fromisoformat(d), cents) for d, cents in reversed(daily) if d],
        top_products=db.session.query(TransactionItem.product_name, quantity).group_by(TransactionItem.product_name)
            .order_by(quantity.desc()).limit(5).all(),
        top_cards=db.session.query(Card.name, func.count(Transaction.id), func.sum(Transaction.total_cents))
            .join(Transaction, Transaction.card_id == Card.id).group_by(Card.id)
            .order_by(func.count(Transaction.id).desc()).limit(5).all(),
        recent=Transaction.query.order_by(Transaction.created_at.desc()).limit(RECENT_PURCHASES).all(),
        recent_limit=RECENT_PURCHASES,
    )


@admin_bp.route("/transactions/delete/<int:tx_id>", methods=["POST"])
def delete_transaction(tx_id):
    db.session.delete(db.get_or_404(Transaction, tx_id))
    db.session.commit()
    flash(f"Einkauf {tx_id} gelöscht", "success")
    return redirect(url_for("admin.transactions"))


@admin_bp.route("/transactions/clear", methods=["POST"])
def clear_transactions():
    # Bulk deletes skip the ORM cascade, so the items need their own delete
    TransactionItem.query.delete()
    Transaction.query.delete()
    db.session.commit()
    flash("Alle Einkäufe gelöscht", "success")
    return redirect(url_for("admin.transactions"))


# --- Settings ---
def get_cert_details(cert_path):
    """Retrieve Subject CN, SANs, Issuer, and Expiry from a PEM certificate."""
    if not cert_path or not os.path.exists(cert_path):
        return None
    try:
        from cryptography import x509
        from cryptography.hazmat.backends import default_backend
        with open(cert_path, "rb") as f:
            cert_data = f.read()
        cert = x509.load_pem_x509_certificate(cert_data, default_backend())
        
        # Subject CN
        subject = cert.subject
        cn = next((attr.value for attr in subject if attr.oid == x509.NameOID.COMMON_NAME), "Unbekannt")
        
        # SANs (Subject Alternative Names)
        sans = []
        try:
            ext = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName)
            dns_names = ext.value.get_values_for_type(x509.DNSName)
            ip_names = ext.value.get_values_for_type(x509.IPAddress)
            sans = [str(s) for s in dns_names + ip_names]
        except Exception:
            pass
            
        # Issuer
        issuer = cert.issuer
        issuer_cn = next((attr.value for attr in issuer if attr.oid == x509.NameOID.COMMON_NAME), "Unbekannt")
        
        # Validity dates
        not_before = cert.not_valid_before_utc
        not_after = cert.not_valid_after_utc
        
        # Expiry status
        is_expired = datetime.now(timezone.utc) > not_after
        
        return {
            "common_name": cn,
            "sans": sans,
            "issuer": issuer_cn,
            "valid_from": not_before.strftime("%d.%m.%Y %H:%M:%S"),
            "valid_to": not_after.strftime("%d.%m.%Y %H:%M:%S"),
            "is_expired": is_expired
        }
    except Exception as e:
        logger.error("Failed to parse SSL certificate: %s", e)
        return {"error": str(e)}


@admin_bp.route("/settings", methods=["GET", "POST"])
def settings():
    if request.method == "POST":
        # Every section of the page is its own form, so only the submitted keys are saved
        for key, allowed in CHOICES.items():
            if request.form.get(key) in allowed:
                set_setting(key, request.form[key])
        errors = []
        for key, (is_valid, message) in TEXTS.items():
            if key in request.form:
                value = request.form[key].strip()
                if is_valid(value):
                    set_setting(key, value)
                else:
                    errors.append(message)
        current_app.config["DEV_MODE"] = get_setting("dev_mode") == "true"
        # Fields that save themselves (data-autosave) stay on the page and only need the answer
        if "section" not in request.form:
            return (errors[0], 400) if errors else ("", 204)
        for message in errors:
            flash(message, "danger")
        https_page = url_for("admin.settings", open="https", _anchor="https")

        cert_file = request.files.get("ssl_cert_file")
        key_file = request.files.get("ssl_key_file")
        ca_file = request.files.get("ssl_ca_file")

        cert_uploaded = cert_file and cert_file.filename != ""
        key_uploaded = key_file and key_file.filename != ""

        if cert_uploaded or key_uploaded:
            if not (cert_uploaded and key_uploaded):
                flash("Bitte Zertifikat und privaten Schlüssel zusammen hochladen.", "danger")
                return redirect(https_page)

            cert_data = cert_file.read()
            key_data = key_file.read()
            ca_data = ca_file.read() if (ca_file and ca_file.filename != "") else None

            # Validate format and matching public keys
            try:
                from cryptography import x509
                from cryptography.hazmat.backends import default_backend
                from cryptography.hazmat.primitives import serialization

                cert_obj = x509.load_pem_x509_certificate(cert_data, default_backend())
                if ca_data:
                    x509.load_pem_x509_certificates(ca_data)
                key_obj = serialization.load_pem_private_key(key_data, password=None, backend=default_backend())

                cert_pub = cert_obj.public_key().public_bytes(
                    encoding=serialization.Encoding.PEM,
                    format=serialization.PublicFormat.SubjectPublicKeyInfo
                )
                key_pub = key_obj.public_key().public_bytes(
                    encoding=serialization.Encoding.PEM,
                    format=serialization.PublicFormat.SubjectPublicKeyInfo
                )
                if cert_pub != key_pub:
                    flash("Der private Schlüssel gehört nicht zu diesem Zertifikat.", "danger")
                    return redirect(https_page)
            except Exception as e:
                logger.warning("Uploaded certificate refused: %s", e)
                flash("Das ist kein gültiges Zertifikat mit Schlüssel. Der Schlüssel darf kein Passwort haben.", "danger")
                return redirect(https_page)

            # Save
            ssl_dir = os.path.join(current_app.root_path, "data", "ssl")
            os.makedirs(ssl_dir, exist_ok=True)
            cert_path = os.path.join(ssl_dir, "cert.pem")
            key_path = os.path.join(ssl_dir, "key.pem")

            with open(cert_path, "wb") as f:
                f.write(cert_data + (b"\n" + ca_data if ca_data else b""))  # the server sends the whole chain
            with open(key_path, "wb") as f:
                f.write(key_data)

            set_setting("ssl_cert_path", cert_path)
            set_setting("ssl_key_path", key_path)

            flash("Zertifikat gespeichert", "success")

        if cert_uploaded or "ssl_enabled" in request.form:
            # Uploading a certificate means wanting HTTPS, even if the switch still says HTTP
            ssl_enabled = "true" if cert_uploaded else request.form["ssl_enabled"]
            if ssl_enabled == "true":
                cert_path_setting = get_setting("ssl_cert_path")
                key_path_setting = get_setting("ssl_key_path")
                if not cert_path_setting or not key_path_setting or not os.path.exists(cert_path_setting) or not os.path.exists(key_path_setting):
                    flash("Für HTTPS bitte zuerst Zertifikat und Schlüssel hochladen.", "danger")
                    ssl_enabled = "false"
                else:
                    try:
                        import ssl
                        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
                        ctx.load_cert_chain(certfile=cert_path_setting, keyfile=key_path_setting)
                        flash("HTTPS ist eingeschaltet. Es gilt, sobald der Server mit diesem Befehl neu gestartet ist:", "popup")
                    except Exception as ssl_err:
                        logger.warning("Certificate can't be loaded: %s", ssl_err)
                        flash("Zertifikat und Schlüssel passen nicht zusammen. HTTPS bleibt aus.", "danger")
                        ssl_enabled = "false"

            set_setting("ssl_enabled", ssl_enabled)

        # Auto-fill base_url if empty and cert exists
        ssl_cert_path = get_setting("ssl_cert_path")
        cert_info = get_cert_details(ssl_cert_path) if ssl_cert_path else None
        current_base_url = get_setting("base_url")

        if cert_info and ("base_url" in request.form or "ssl_enabled" in request.form or cert_uploaded):
            if not current_base_url and cert_info.get("common_name"):
                scheme = "https" if get_setting("ssl_enabled") == "true" else "http"
                auto_url = f"{scheme}://{cert_info['common_name']}"
                set_setting("base_url", auto_url)

        if not session.get("_flashes"):  # nothing else was reported
            flash("Gespeichert", "success")

        section = request.form["section"]
        return redirect(url_for("admin.settings", open=section, _anchor=section))

    ssl_cert_path = get_setting("ssl_cert_path")
    before_restore = before_restore_file()
    terminal_url = f"{server_url()}/terminal"
    test_product = Product.query.filter_by(is_active=True).order_by(Product.id).first()
    return render_template(
        "admin/settings.html",
        settings={key: get_setting(key) for key in DEFAULTS},
        colors=[SHOP_COLOR, *PALETTE],
        cert_info=get_cert_details(ssl_cert_path) if ssl_cert_path else None,
        default_layout=DEFAULT_RECEIPT_LAYOUT,
        sample_qr=generate_qr_code_base64(f"{server_url()}/receipt/preview"),
        open_section=request.args.get("open", ""),
        test_product=test_product,
        test_code=qr_svg(product_code(test_product.id)) if test_product else "",
        terminal_url=terminal_url,
        # Useless on another device
        terminal_qr="" if re.match(r"https?://(localhost|127\.0\.0\.1)\b", terminal_url) else qr_svg(terminal_url),
        left_out=left_out(),
        last_backup=last_backup(),
        before_restore=datetime.fromtimestamp(before_restore.stat().st_mtime) if before_restore.exists() else None,
    )


@admin_bp.route("/backup")
def backup():
    file = tempfile.TemporaryFile()
    write_backup(file)
    set_setting("last_backup", date.today().isoformat())
    file.seek(0)
    return send_file(file, "application/zip", as_attachment=True, download_name=f"kinder-supermarkt-{date.today()}.zip")


@admin_bp.route("/backup/before_restore")
def backup_before_restore():
    return send_file(before_restore_file(), "application/zip", as_attachment=True, download_name="kinder-supermarkt-vorher.zip")


@admin_bp.route("/restore", methods=["POST"])
def restore():
    request.max_content_length = MAX_UPLOAD
    try:
        file = request.files.get("backup")
        if not file or not file.filename:
            raise BackupError("Bitte zuerst die Sicherung auswählen.")
        restore_backup(file.stream)
        set_state()  # a running payment belongs to the old products
        flash("Alles wiederhergestellt. Die Eltern-PIN ist gleich geblieben.", "success")
    except RequestEntityTooLarge:
        flash("Die Sicherung ist zu groß.", "danger")
    except BackupError as e:
        flash(str(e), "danger")
    return redirect(url_for("admin.settings", open="backup", _anchor="backup"))


@admin_bp.route("/settings/delete_cert", methods=["POST"])
def delete_cert():
    try:
        ssl_dir = os.path.join(current_app.root_path, "data", "ssl")
        for filename in ["cert.pem", "key.pem", "ca.pem"]:
            filepath = os.path.join(ssl_dir, filename)
            if os.path.exists(filepath):
                os.remove(filepath)
        set_setting("ssl_enabled", "false")
        set_setting("ssl_cert_path", "")
        set_setting("ssl_key_path", "")

        # Revert base_url from https:// to http://
        base_url = get_setting("base_url")
        if base_url:
            if base_url.startswith("https://"):
                base_url = "http://" + base_url[8:]
            elif not base_url.startswith("http://"):
                base_url = "http://" + base_url
            set_setting("base_url", base_url)

        flash("Zertifikat gelöscht", "success")
        flash("Ohne HTTPS geht es weiter, sobald der Server mit diesem Befehl neu gestartet ist:", "popup")
    except Exception as e:
        logger.error("Could not delete the certificate: %s", e)
        flash("Das Zertifikat ließ sich nicht löschen.", "danger")

    # Redirect explicitly to http:// scheme so browser leaves https://
    host = request.host.split(":")[0]
    http_port = Config.HTTP_PORT
    if http_port and str(http_port) != "80":
        redirect_url = f"http://{host}:{http_port}{url_for('admin.settings')}"
    else:
        redirect_url = f"http://{host}{url_for('admin.settings')}"
    return redirect(redirect_url)
